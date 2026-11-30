# O lado do Help-Desk

O Help-Desk da TI (repositório `Help-Desk`, Node/Express + React, banco PostgreSQL próprio) recebe o pedido do megafone numa rota feita para isso em 13/11/2026 (Help-Desk PR #7), junto com o megafone do Portal RH (site-rh PR #187). O arquivo é `backend/src/routes/integracao.js`.

Quem cuida do Help-Desk é a Ana. Regras de lá: **tudo vai primeiro para a branch `dev`**, nada chega à `main` (produção) sem ela pedir, e **o DEV do Help-Desk usa o MESMO banco do PROD** — chamado de teste aberto no DEV aparece na lista real da TI, e mudança de tabela no DEV vale para o PROD. Avise antes de testar ou de mexer em coluna.

## A rota

```
POST {HELPDESK_INTEGRACAO_URL}/api/integracao/chamados
x-integracao-chave: {HELPDESK_INTEGRACAO_CHAVE}
content-type: application/json

{
  "email": "e-mail de quem abriu",           // obrigatório; acha ou cria a pessoa
  "nome": "nome de quem abriu",
  "natureza": "bug" | "melhoria",           // informativo; quem decide é o tipo
  "tipo": "erro" | "sugestao",              // erro → natureza bug (BUG-…); sugestao → melhoria (MLH-…)
  "titulo": "[Sistema] Erro: ...",          // obrigatório, até 200
  "descricao": "texto puro",                // obrigatório, até 5000; a rota escapa o HTML
  "origem": "Nome do Sistema",              // até 50
  "url_origem": "/caminho/da/tela",         // até 500
  "id_origem": "prefixo-do-sistema-123"     // até 100; único entre TODOS os sistemas
}
```

| Resposta | Quando | O que o sistema faz |
|---|---|---|
| `201 { id, numero }` | chamado criado (`numero` = `BUG-42` ou `MLH-42`) | marca `enviado_em` e guarda o número |
| `200 { id, numero, repetido: true }` | o mesmo `id_origem` já tinha chamado (reenvio) | igual ao 201 |
| `400` | e-mail, tipo, título ou descrição inválidos | **definitivo**: sai da fila, fica com `ultimo_erro` |
| `401` | chave errada | tenta de novo depois (é configuração, não o pedido) |
| `404` | rota desligada (variável da chave vazia ou com menos de 32 caracteres) | tenta de novo depois |
| `500` / sem resposta / 8 s | Help-Desk fora | tenta de novo depois; a fila para no primeiro que falhar |

Natureza Bug: criada no Help-Desk em 25/11/2026 (etapas Novo, Em correção, Em validação, Resolvido); a rota passou a abrir o erro como Bug em 30/11/2026 (Help-Desk, branch `feat/integracao-bug`). Até esse PR chegar à `main` do Help-Desk, o erro ainda nasce como `MLH-…`; o sistema não precisa mudar nada, porque a rota decide pelo `tipo`. Confira: `git grep -n "prefixo: 'BUG'" origin/main -- backend/src/routes/integracao.js`.

O que a rota faz por dentro: confere a chave em tempo constante; se o `id_origem` já existe, devolve o chamado que já existe; senão trava a numeração (`pg_advisory_xact_lock`), acha ou cria a pessoa pelo e-mail como `solicitante` (no primeiro login pela Microsoft o cadastro se completa), grava o chamado com a natureza do tipo (`bug` ou `melhoria`, numeração na mesma sequência global dos outros chamados), SLA de 24 h e prioridade média nas colunas `origem`, `url_origem` e `origem_id`, registra o evento de abertura e manda o aviso de chamado novo aos atendentes (desligado no DEV).

## Antes de ligar um sistema novo: uma chave por sistema

Em 25/11/2026 a rota só conhece **uma** chave (`INTEGRACAO_PORTAL_RH_KEY`) e grava o tipo como `Portal RH - Erro` / `Portal RH - Sugestão` para qualquer origem. Combinado em 13/11/2026: **cada sistema tem a sua chave**, para poder desligar um sem derrubar os outros e para o tipo no Help-Desk dizer de onde veio.

Confira primeiro como está a rota na `main` do Help-Desk:

```
git grep -n "INTEGRACAO_" origin/main -- backend/src/routes/integracao.js
```

Se ainda só aparecer `INTEGRACAO_PORTAL_RH_KEY`, o ajuste vem **antes** do sistema novo, num PR para a branch `dev` do Help-Desk, combinado com a Ana. O desenho:

- Uma lista de sistemas no código, cada um com nome, variável da chave e prefixo do `id_origem`:
  `{ 'portal-rh': { nome: 'Portal RH', env: 'INTEGRACAO_PORTAL_RH_KEY' }, 'painel-x': { nome: 'Painel X', env: 'INTEGRACAO_PAINEL_X_KEY' } }`.
- A chave enviada diz qual é o sistema (compara com todas em tempo constante; sistema com variável vazia ou curta fica desligado).
- `origem` e o tipo gravado (`<nome> - Erro` / `<nome> - Sugestão`) saem da lista, **não do corpo**: um sistema não consegue se passar por outro.
- O `id_origem` tem de começar com o prefixo do sistema da chave; senão `400`.
- `INTEGRACAO_PORTAL_RH_KEY` continua valendo como está: o Portal RH não muda nada.
- Sem coluna nova: `origem` já existe.

Ligar um sistema depois disso é só: entrada nova na lista + variável nova no `.env` do Help-Desk (DEV e PROD), chave gerada com pelo menos 32 caracteres (`openssl rand -hex 32`), entregue a quem cuida do sistema por canal privado — nunca em chat, commit ou PR.

## Do lado do sistema

| Variável | O quê |
|---|---|
| `HELPDESK_INTEGRACAO_URL` | endereço base do Help-Desk (sem `/api`); `http://` ou `https://` |
| `HELPDESK_INTEGRACAO_CHAVE` | a chave deste sistema |

Sem as duas, a integração fica **desligada**: o megafone funciona, o pedido fica guardado na tabela `chamados_ti` e sai no primeiro envio depois que elas forem configuradas. É assim que se desenvolve sem tocar no Help-Desk. O `.env.example` do projeto ganha as duas linhas **vazias** (e as duas do GitHub, ver [github.md](github.md)); o valor real só no `.env` da VM, por quem cuida do servidor.
