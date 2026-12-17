---
name: fusopar-seguranca-web
description: "Segurança web de site ou sistema Fusopar: cabeçalhos (HSTS, CSP, X-Frame-Options, nosniff), versão escondida, 404 real, sessão e CORS, robots/security.txt, acesso só rede interna. Aplica no projeto (DEV antes) e gera os comandos do nginx da VM para a pessoa rodar."
---

# Segurança web Fusopar

Padrão de segurança que a TI aplicou em dez/2026 no Help Desk, no BI (intelligence), no Consultor, nos subdomínios e no n8n, depois de duas análises externas. Use em projeto novo antes de publicar, em projeto existente quando chegar um parecer de auditoria, ou quando pedirem "deixa o site seguro".

Duas camadas, sempre:

- **No projeto** (código, `web.config`, `next.config`): a skill aplica, numa branch, DEV antes de produção.
- **No nginx da VM** (proxy de todos os domínios): a skill **não** entra nem roda `sudo`. Ela gera os comandos, a pessoa roda, e a skill confere de fora. O endereço da VM está no comentário do `ops/nginx` do projeto ou no mapa da `fusopar-mapa-projetos`; se não achar, pergunte.

## Roteiro

### 1. Diagnóstico (só leitura)

1. Descubra o caminho do pedido: nginx da VM → (IIS, systemd, Docker) → aplicação. Pilha da aplicação (Next.js, Express, FastAPI, IIS estático, outro). Endereço de produção e de DEV.
2. Rode `scripts/verificar-cabecalhos.ps1` contra produção e DEV (ver `references/verificacao.md`). Guarde a saída: é o "antes".
3. Leia o vhost do domínio no `ops/nginx` do projeto, se houver. Se não houver, peça à pessoa a saída do comando de levantamento de `references/nginx-vm.md`.
4. Monte a tabela com cada item de `references/checklist.md`: `OK`, `FALTA`, `PARCIAL` ou `NÃO SE APLICA`, com a evidência. Diga em qual camada cada `FALTA` se corrige.
5. Mostre o que vai fazer e o risco de quebrar de cada item **antes** de mudar qualquer coisa.

### 2. Aplicar no projeto (branch, DEV primeiro)

Siga `references/aplicacao.md` para a pilha. A ordem padrão é:

1. Cabeçalhos e sem `X-Powered-By` na aplicação (ou só no nginx, nunca nos dois com valores diferentes).
2. CSP: script sem `'unsafe-inline'` (nonce no Next.js, arquivo `.js` no estático), imagem só do próprio site. Onde há script inline demais, primeiro **CSP só relatório no DEV**.
3. 404 de verdade para caminho inexistente (`/.env`, `/wp-login.php`), em vez de 200 com a página do app.
4. Sessão: cookie `HttpOnly; Secure; SameSite`, CSRF por `Sec-Fetch-Site`/`Origin`, nada de token na URL, CORS fechado.
5. Restos de autenticação antiga (senha compartilhada, cabeçalho legado) saem, com falha fechada.
6. `robots.txt` e `/.well-known/security.txt`.

Prove cada item (teste, `curl`, Console do navegador) antes de passar ao próximo. Depois do deploy no DEV, rode o script de novo e compare.

### 3. Comandos do nginx da VM (a pessoa roda)

Gere os comandos a partir dos modelos de `assets/nginx/` e do roteiro de `references/nginx-vm.md`:

- sempre nesta ordem: **backup → mudança → `grep` que conta → `sudo nginx -t && sudo systemctl reload nginx` → como desfazer**;
- um domínio (ou uma location) por vez; o DEV antes da produção quando ficam no mesmo vhost;
- depois de cada reload, confira de fora com o script e diga o que viu.

### 4. Produção e resposta ao auditor

Produção só com pedido explícito. No fim, entregue a tabela antes/depois e, para cada item não feito, o motivo (risco aceito, depende de licença, decisão da TI).

## Regras

- O CLAUDE.md do projeto vence esta skill.
- Nunca leia, imprima nem copie `.env`, chave, senha ou token.
- Nunca rode comando na VM do nginx; nunca digite senha. Só gere os comandos e confira de fora.
- DEV antes de produção; produção só com pedido explícito.
- Aplicação que já manda cabeçalho **mais rígido** que o padrão fica com o dela: não inclua o snippet por cima.
- Antes de restringir por IP ou de redirecionar HTTP para HTTPS, leia o log de acesso: há serviço de fora chamando (webhook, integração)? Ver `references/nginx-vm.md`.
- Teste de bloqueio feito de dentro da rede **não vale**: o DNS interno devolve IP privado e a liberação da rede interna deixa passar. Teste de fora (4G, sem VPN).
- Mudou CSP: abra as telas com F12 → Console. "Refused to ..." é algo bloqueado; libere só aquele endereço.

## Referências

| Arquivo | Conteúdo |
|---|---|
| `references/checklist.md` | Cada medida: o que é, por que (o que o auditor aponta), onde se corrige, como provar |
| `references/aplicacao.md` | Como aplicar por pilha: Next.js, Express, IIS estático, FastAPI e outros atrás do IIS |
| `references/nginx-vm.md` | O nginx da VM: armadilhas, levantamento, modelos de comando, acesso só rede interna |
| `references/verificacao.md` | Script de verificação, teste de fora, Console do navegador, fase só relatório |
| `assets/nginx/*.conf` | Modelos: cabeçalhos, CSP padrão (map), robots/security.txt, rede interna, CSP só relatório |
| `scripts/verificar-cabecalhos.ps1` | Verificação de fora (PowerShell 5.1 + curl do Windows), com antes/depois |
