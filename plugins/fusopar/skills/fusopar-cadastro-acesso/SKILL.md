---
name: fusopar-cadastro-acesso
description: Usar quando for criar, padronizar, revisar ou corrigir o cadastro de usuários (controle de acesso por tela/aba) de um painel ou sistema interno Fusopar — quem pode abrir o quê depois do login. Gatilhos "padronize o cadastro de usuários", "controle de acesso igual ao painel de cotações", "cadastro de acesso", "e-mail de login diferente do Dynamics", "usuário @fusopar.onmicrosoft.com sem acesso", "403 para usuário cadastrado". Não é para o login Entra ID em si (isso é microsoft-login).
---

# Cadastro de acesso padrão Fusopar

## Visão geral

O cadastro de usuários do **Painel de Cotações** (`C:\dev\painel-cotacoes`) é o padrão da empresa. O padrão é um **contrato de comportamento**, não um código para copiar: cada painel mantém a sua stack, o seu armazenamento e as suas dimensões próprias, mas todos cumprem o mesmo contrato.

```text
Login Microsoft (Graph /me)  → quem é você            ← skill microsoft-login
↓ normalizar e-mail          → onmicrosoft → fusopar.com.br
↓ traduzir login → principal → só no modo Dynamics
↓ ler cadastro (com cache)   → telas que a pessoa abre
↓ checagem por rota          → 403 marcado se não pode
↓ /me                        → a tela monta o menu (UX, nunca autorização)
```

## Fase 1 — Analisar o projeto antes de propor

Responda cada item com evidência (arquivo:linha) e marque CONFIRMADO / INFERIDO / HIPÓTESE:

1. Stack, ponto de entrada e como as rotas são protegidas hoje.
2. De onde vem a identidade (Graph `/me`? `mail || userPrincipalName`?).
3. Onde o acesso é gravado hoje (banco, JSON, `.env` allowlist, departamento do Entra) e quem decide.
4. Catálogo de telas/abas: existe? Está no servidor?
5. Como o primeiro administrador nasce.
6. **Integração com o Dynamics** (ver Fase 2).
7. Onde e-mails entram no sistema: login, busca, formulário, script, dados já gravados. Cada um é um ponto de normalização.
8. O que já cumpre o contrato. Não refaça o que já está certo; confirme e cite.

## Fase 2 — Decidir o modo

**Integração direta com o Dynamics** = o projeto tem credencial própria e chama o OData do D365 F&O (lê ou grava). Conta como evidência: cliente OData, token para `*.operations.dynamics.com`, chamadas a entidades.
Ler só a réplica BI (Postgres) **não** é integração direta, porque a réplica não tem o e-mail do trabalhador.

| | Modo Dynamics | Modo só e-mail |
|---|---|---|
| Chave do cadastro | e-mail **principal** = `EssWorkers.AadUserPrincipalName` | o e-mail com que a pessoa entra |
| E-mail de login | campo opcional, livre, leva ao principal | não existe |
| Cadastro novo | principal precisa existir no D365 | só formato válido |
| Matrícula (`PersonnelNumber`) | metadado, vindo do D365 | não existe |

Se a credencial do projeto não conseguir ler `EssWorkers`, isso é **BLOQUEADOR** do modo Dynamics. Teste com um GET antes de implementar e reporte.
Quando não der para testar agora (credencial só no servidor, tarefa somente leitura), o plano segue com o modo marcado **PENDENTE**. Os itens que não dependem do D365 podem ser implementados; a parte do Dynamics espera a confirmação.

## Fase 3 — O contrato (núcleo obrigatório)

Detalhes, modelo de dados e mapa do código de referência: [references/contrato.md](references/contrato.md).

1. **Default-deny.** Sem cadastro, a pessoa não abre nenhuma tela. Arquivo ou tabela ilegível também resulta em ninguém entrar, nunca em todos entrarem.
2. **Chave = e-mail normalizado** (trim + minúsculas + domínio do tenant trocado). Toda comparação usa a chave normalizada.
3. **Catálogo de telas no servidor**, uma lista só. A tela de cadastro recebe o catálogo pela API, e o servidor recusa tela desconhecida.
4. **Papel é atalho, não autorização.** Ele pré-marca telas; quem autoriza é o conjunto de telas gravado por pessoa.
5. **Checagem no servidor em toda rota que devolve dado de tela.** Esconder o menu é UX. Todo 403 de *autorização* leva o header `X-Fuso-Sem-Acesso: 1`, inclusive o de "não cadastrado" e o de "nível insuficiente"; o front, ao vê-lo, revalida o `/me`. O 403/409 de regra de negócio não leva o header.
6. **`/me` fica fora da checagem por tela.** Ele devolve as telas da pessoa, e lista vazia faz o front mostrar a tela "sem acesso" com o botão Sair.
7. **Anti-lockout no módulo do cadastro**, não na rota. Nenhuma escrita (salvar, lote, excluir) pode zerar os administradores. A contagem e a gravação são atômicas: no banco, uma transação; num arquivo JSON, código síncrono num processo só já basta, e um CLI que também grava relê o arquivo e usa escrita atômica (tmp + rename).
8. **Mudança vale na hora.** Pode haver cache de leitura (TTL curto), mas toda escrita limpa o cache.
9. **Auditoria**: listagem do cadastro, busca de pessoa (expõe dados de RH), salvar, lote e excluir, sempre com ator, ação, chave e quando. O `/me` e as checagens de cada requisição **não** entram na auditoria; vão para o log comum só quando negam.
10. **Primeiro administrador** nasce por um comando único (script ou CLI) e documentado. Nunca por allowlist permanente no `.env`.

### Normalização `@fusopar.onmicrosoft.com` → `@fusopar.com.br`

Contas sem `mail` no Entra chegam pelo `userPrincipalName` com o domínio do tenant. O D365 e o cadastro usam `@fusopar.com.br`. Sem normalizar, o resultado é **403 silencioso em tudo**.

Use **uma função só**, aplicada em **todos** os pontos de entrada:
- identidade vinda do Graph;
- e-mail principal e e-mail de login **gravados pelo módulo do cadastro** (não só pela rota: um painel sem Dynamics não tem o D365 para barrar um principal com o domínio errado);
- busca da tela;
- **dados já gravados**: na carga ou por migração única. Se dois registros colidirem depois de normalizados, nunca escolha um em silêncio (pela data, por exemplo). Numa migração, pare e reporte. Na carga de cada leitura, negue o acesso **daquela chave**, registre erro no log e recuse gravar nela até um admin resolver; o resto do cadastro continua funcionando.

Troque **só** esse domínio, nada além dele.

### Só no modo Dynamics — e-mail de login

- Gravado vazio/NULL quando é igual ao principal. É único.
- Um endereço leva a **um** cadastro: recuse login que seja principal ou login de outro, **nos dois sentidos**.
- A tradução login → principal acontece **num ponto só**, logo depois da identidade, antes de qualquer cache por e-mail, log, autoria ou resolução de matrícula. O endereço original fica num campo à parte (`email_login`).
- A busca da tela pelo e-mail de login abre o cadastro do principal.
- O principal precisa estar no D365 quando o cadastro é **novo** ou quando o **login é diferente**. Cadastro antigo fora do D365 continua editável (exceção do legado). Com o D365 fora do ar, cadastro novo recebe 503 e edição de cadastro existente segue normalmente.
- Rótulos da tela: **"E-mail principal (Dynamics)"** e **"E-mail de login"**, este último pré-preenchido com o principal.

## O que NÃO é padrão

Dimensões de negócio de cada painel (no de cotações: sites, área comercial, vendedor externo, representante, preposto, desconto máximo). Não copie essas dimensões. Se o painel precisa de uma dimensão própria (setor, filial, depósito), ela entra como coluna extra seguindo as mesmas regras: validação no módulo do cadastro, catálogo no servidor e default-deny.

## Quando o painel já faz diferente

| Situação encontrada | O que fazer |
|---|---|
| Interruptor "desligado = todos entram" (arquivo ausente, flag no `.env`) | Contraria o default-deny, mas é deliberado. **Não remova em silêncio.** Apresente ao usuário como decisão, recomendando que a ausência do cadastro negue e que o "desligar" vire uma flag explícita e registrada. |
| Admin por campo próprio (`tipo: admin`) em vez de "tem a tela de cadastro" | Equivalente, se for checado no servidor e protegido pelo anti-lockout. Não migre; anote como "cumpre por equivalência". |
| Níveis por tela (ver/editar), sites, tiles | Dimensões próprias do painel; ficam. O "nível insuficiente" segue o item 5. |
| Clientes sem identidade (TV, feed estático, IP liberado) | Fora de escopo por padrão. Liste no plano como risco, com o que fica exposto. |
| Login Microsoft desligável no projeto | A validação cobre os dois estados (ligado e desligado). |

**Armazenamento e stack:** use os que o projeto já tem (Postgres, SQLite, JSON com escrita atômica). Trocar de armazenamento não faz parte da padronização. Se for necessário, é uma decisão separada, a ser apresentada ao usuário.

## Entrega

1. Plano curto que diga, item a item do contrato: **já cumpre** / **muda** / **fora de escopo**.
2. Implementar em etapas verificáveis: módulo do cadastro → identidade/tradução → rotas → tela.
3. Validar com [references/validacao.md](references/validacao.md). Nada em produção sem pedido explícito.
4. Reportar separando IMPLEMENTADO de VALIDADO, além do impacto em quem já está cadastrado.

## Erros comuns

| Erro | Consequência |
|---|---|
| Entender o "padrão" só como a regra de e-mail/Dynamics | sobram default-deny, 403 marcado, anti-lockout e auditoria sem padronizar |
| Normalizar só no login | admin digita `@fusopar.onmicrosoft.com`, o cadastro nunca casa, 403 sem pista |
| Traduzir o login depois do cache ou do log | autoria com o apelido; mudança de login não vale na hora |
| Conferir conflito só login × login | rosi@ vira login de um e principal de outro, e a identidade depende da ordem da consulta |
| Exigir Dynamics para editar cadastro antigo | quem já usa o painel (representante com Gmail) fica impossível de editar |
| Tratar réplica BI como "tem Dynamics" | não há e-mail na réplica, então a conferência do principal não se sustenta |
| Trava anti-lockout só na rota | o caminho de lote ou exclusão zera os admins |
| Migrar para o banco "porque o padrão usa Postgres" | refatoração fora do escopo; o padrão é o contrato |
