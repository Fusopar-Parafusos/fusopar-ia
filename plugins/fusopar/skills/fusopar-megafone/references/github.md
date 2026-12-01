# Issue no GitHub do sistema

Além do chamado no Help-Desk, cada erro ou sugestão do megafone vira uma **issue no repositório do próprio sistema**. O chamado fica como o histórico da TI; a issue é onde o desenvolvimento acompanha bug e melhoria sem abrir os chamados um por um. Nasceu no Portal RH em 25/11/2026 (site-rh PR #254). Código: `assets/nextjs/lib/chamados-ti/github.ts`.

## O que a issue leva

- **Título:** `Erro: <primeira linha>` ou `Sugestão: <primeira linha>`, sem o `[Sistema]` (o repositório já diz qual é).
- **Etiquetas:** `megafone` e `bug` (erro) ou `enhancement` (sugestão). Crie a etiqueta `megafone` no repositório antes de ligar (`bug` e `enhancement` já vêm de fábrica): o GitHub pode descartar em silêncio a etiqueta que o token não consegue aplicar.
- **Corpo:** o texto da pessoa como citação, depois Tipo, **Quem abriu (nome e e-mail)**, Tela, `nº` do pedido no sistema e o número do Help-Desk quando ele já respondeu, e no rodapé a marca `megafone:<idOrigem>-<id>`.
- **Menções desarmadas:** `@fulano` no texto vira `@​fulano` (com um caractere invisível) para o GitHub não notificar ninguém. E-mail fica como está.

O nome e o e-mail de quem abriu vão na issue por decisão do usuário (25/11/2026). Por isso o repositório tem de ser **privado**. Se o repositório do sistema for público, não ligue a issue sem combinar antes.

## Ligar

| Variável | O quê |
|---|---|
| `GITHUB_ISSUES_REPO` | `dono/nome` do repositório do sistema (ex.: `Fusopar-Parafusos/painel-x`). Pode ir preenchida no `.env.example`, não é segredo. |
| `GITHUB_ISSUES_TOKEN` | token **fine-grained**, só neste repositório, só com **Issues: read and write**. Vazio no `.env.example`. |

Quem cria o token é o usuário, no GitHub (Settings → Developer settings → Fine-grained tokens), com validade. O valor vai só para o `.env` da VM, por quem cuida do servidor. Nunca em chat, commit ou PR; não leia nem copie valores de `.env`.

Sem as duas variáveis a issue fica **desligada**: o pedido continua indo ao Help-Desk e espera na tabela (`github_enviado_em` nulo). Quando ligar, os pedidos antigos também sobem, e o histórico fica completo.

## Como se comporta

- **Independente do Help-Desk:** os dois envios rodam juntos. Um pode falhar e o outro seguir; cada um tem os seus campos (`github_issue`, `github_enviado_em`, `github_tentativas`, `github_ultimo_erro`) e a sua fila de reenvio.
- **Sem issue repetida:** num reenvio (`github_tentativas > 0`) procura primeiro, nas últimas 100 issues com a etiqueta `megafone`, uma que já tenha a marca do pedido. Isso cobre o caso em que a issue foi criada mas a resposta não chegou (tempo esgotado).
- **Recusas:** `422` é definitivo (sai da fila); `401`, `403` e `404` são token ou repositório errados e ficam pendentes até alguém corrigir; rede e 8 s esgotados também ficam pendentes.
- Pendentes saem quando um envio ao GitHub dá certo (até 5 de cada vez), igual ao Help-Desk.
