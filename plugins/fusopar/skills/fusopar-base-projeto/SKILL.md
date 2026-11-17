---
name: fusopar-base-projeto
description: "Base que deixa a IA provar o próprio trabalho em projeto Fusopar: montar em projeto novo ou conferir o que falta em projeto existente. Testes isolados, dublês do D365/Entra, modo local, travas do .claude, migrations, lockfile, versão no ar, CI e fluxo de branch."
---

# Base de projeto Fusopar

A IA rende quando consegue verificar sozinha o que fez: testes que rodam sem ERP nem banco real, um modo local para abrir a tela, a versão no ar conferível. Esta skill reúne os **13 pilares** dessa base. Cada um tem o motivo (um incidente da casa ou evidência externa), como provar que está pronto e qual projeto da casa é o melhor exemplo.

Copie o **padrão**, não o código: o exemplo mostra como um projeto resolveu; adapte ao stack e ao tamanho do seu.

## Dois modos

### Montar (projeto novo)

Chamado pela `fusopar-novo-projeto` logo depois do CLAUDE.md inicial.

1. Leia `references/pilares.md`.
2. Para cada pilar de **dia zero** (1 a 10), na ordem: veja o "Aplica quando". Não se aplica? Diga por quê em uma linha e siga.
3. Aplica? Explique em uma linha, monte seguindo o exemplo da casa adaptado ao stack, e **prove** com o "Como provar" (rode o comando, mostre a saída).
4. Os pilares **antes de produção** (11 a 13) ficam como pendência no CLAUDE.md; quem entrega é a `fusopar-deploy-setup`, quando a pessoa pedir deploy.
5. O fluxo de branch sai do critério de `references/fluxo.md` e vai para o CLAUDE.md com o motivo.

### Conferir (projeto existente)

Só leitura. Nada é alterado sem a pessoa pedir.

1. Para cada pilar, um destes: `OK`, `FALTA`, `PARCIAL` ou `NÃO SE APLICA`, sempre com a evidência (arquivo, comando, saída). `NÃO SE APLICA` só com o "Aplica quando" falso, dito no relatório.
2. Ordene pela **ordem de risco** de `references/pilares.md` (primeiro o que já tocou produção ou dado real).
3. Feche com as 3 a 5 lacunas de maior risco e pergunte qual corrigir.

Formato do relatório:

```
| # | Pilar | Situação | Evidência |
|---|---|---|---|
| 3 | Testes isolados | PARCIAL | conftest existe, mas usa setdefault e lê o .env da pasta |
...
Maiores lacunas: 3, 6, 2. Qual corrijo primeiro?
```

## Os pilares (detalhe em `references/pilares.md`)

**Dia zero**
1. CLAUDE.md curto, com o que não se descobre lendo o código (`references/claude-md.md`).
2. Travas versionadas em `.claude/settings.json`.
3. Testes isolados de verdade: variáveis forçadas e falha em conexão real.
4. Dublês dos serviços externos (Entra, D365, Graph).
5. Modo local sem `.env`, com `launch.json` relativo.
6. Ambiente declarado e trava no boot; tarja no DEV.
7. Migrations versionadas desde a primeira tabela.
8. Dependências travadas com lockfile.
9. Health devolvendo a versão (SHA) em execução.
10. CI no PR, com Actions fixadas por SHA.

**Antes de produção**
11. Deploy versionado e repetível (executor da `fusopar-deploy-setup` ou `deploy/`), com backup exclusivo e rollback.
12. Serviço systemd só em loopback, atrás do nginx, logs no journald.
13. Alerta de rotina parada.

## Regras

- O CLAUDE.md do projeto vence esta skill.
- Nunca abra, imprima nem copie `.env` ou credencial; só nomes de variável e `.env.example`.
- Escrita no D365 pelo Claude é decisão do projeto, pela `fusopar-d365`; o bloco dela se soma ao do pilar 2.
- Pilares 11 a 13 são entregues pela `fusopar-deploy-setup`; aqui só se listam e conferem.
- Código de produção não se edita na VM: clone local, branch e PR.
- Pilar sem prova não está pronto. "Deve funcionar" não conta.

### O que não vira regra geral

O Painel-Qualidade é o exemplo de vários pilares, mas tem coisas que só fazem sentido nele. Não copie:

- bundle do frontend versionado com checagem de `git diff` na CI (existe porque aquela VM não tem Node);
- etiqueta de merge automático que nunca foi usada;
- cron de DEV que publica sem rodar testes e sem conferir a versão;
- `create_all` mais `ALTER TABLE` à mão no lugar de migrations;
- regras do OData e da grid daquele projeto.

## Referências

| Arquivo | Quando ler |
|---|---|
| `references/pilares.md` | sempre: os 13 pilares, quando se aplicam, ordem de risco |
| `references/fluxo.md` | ao escolher o fluxo de branch (com homologação ou direto) |
| `references/claude-md.md` | ao escrever ou revisar o CLAUDE.md |
