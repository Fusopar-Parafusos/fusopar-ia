# Megafone fora do Next.js

O código pronto em `assets/nextjs/` é TypeScript (Next.js App Router + Prisma). Em projeto Python (Flask, FastAPI), Express ou página estática com backend próprio, **porte o comportamento**, não o código. A lista abaixo é o que tem de sair igual; os testes de `assets/nextjs/lib/chamados-ti/regras.test.ts` viram os testes do porte (mesmas entradas, mesmas saídas).

## Tela

- Megafone no cabeçalho, junto dos outros ícones, com `aria-label` e `title` ("Reportar erro ou sugerir melhoria").
- Janela "Falar com a TI" com dois cartões de escolha — **Reportar erro** e **Sugerir melhoria** — e uma caixa de texto (10 a 3.000 caracteres, contador visível). O botão "Enviar para a TI" só acende com tipo escolhido e 10 caracteres.
- Modal no padrão da `fusopar-design-system`: foco preso, Esc fecha, fundo não rola, fecha pelo fundo só se o clique começou nele, e pergunta antes de descartar o que foi escrito. Erro de validação dentro da janela.
- Depois de enviar: "Chamado BUG-42 aberto na TI." (erro) ou "Chamado MLH-42 aberto na TI." (sugestão) quando o Help-Desk respondeu; "Pedido registrado para a TI." quando ficou guardado. Nas duas, dizer que a resposta vem pelo Help-Desk.
- A tela manda junto o caminho em que a pessoa está (`location.pathname + location.search`).

## Servidor

1. **Quem está logado** vem da sessão (com o login da `fusopar-login`: `oid`, nome, e-mail). Sem sessão: "Sua sessão expirou".
2. **Validar**: tipo `ERRO` ou `MELHORIA`; texto sem caracteres de controle (menos quebra de linha e tab), no máximo duas quebras seguidas, aparado, 10 a 3.000. A tela de origem só vale se for caminho interno: começa com `/`, não com `//`, sem espaço nem barra invertida, até 300.
3. **Limite**: 5 pedidos por pessoa por hora (conta na tabela).
4. **E-mail obrigatório**: o Help-Desk abre o chamado em nome do e-mail. Se o login não trouxer, use o do cadastro do sistema; sem nenhum, recuse com mensagem clara.
5. **Guardar antes de enviar** na tabela `chamados_ti` (ver `assets/nextjs/migration.sql`).
6. **Enviar** com tempo limite de 8 s (contrato em [helpdesk.md](helpdesk.md)). Título: `[Sistema] Erro: <primeira linha>` ou `[Sistema] Sugestão: …`, até 90 caracteres, cortado numa palavra com `…`. Descrição em **texto puro**: o texto, uma linha em branco, `—`, e as linhas "Aberto pelo botão de megafone do <Sistema> (pedido nº N).", "Tipo:", "Quem abriu: Nome <e-mail>", "Tela:".
7. **Resultado na linha**: deu certo → `enviado_em` e `numero_helpdesk`; `400`/`422` → recusa definitiva, `tentativas` vai ao máximo (20) e sai da fila; qualquer outra falha → `tentativas + 1` e `ultimo_erro`.
8. **Reenvio**: quando um envio dá certo, mande até 5 pendentes, do mais antigo ao mais novo; pare no primeiro que falhar sem ser recusa definitiva. `id_origem` = `<prefixo-do-sistema>-<id da linha>`, então reenviar nunca duplica chamado.
9. Sem as duas variáveis de ambiente, **não tente enviar**: só guarde.
10. **Issue no GitHub** (ver [github.md](github.md)), em paralelo ao Help-Desk e com fila própria (colunas `github_*`): `POST /repos/<dono/repo>/issues` na API REST do GitHub (host `api.github.com`) com `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28` e um `User-Agent`. Título `Erro: …`/`Sugestão: …` sem o `[Sistema]`; etiquetas `megafone` + `bug`/`enhancement`; corpo com o texto citado (`> `), Tipo, Quem abriu (nome e e-mail), Tela entre crases (crase trocada por aspas), nº do pedido e do Help-Desk, e a marca `megafone:<prefixo>-<id>` no rodapé. Desarme menções: `@` precedido de início ou de caractere que não é letra, número ou crase, e seguido de letra, número ou hífen, ganha um espaço de largura zero (U+200B) depois. No reenvio, procure a marca nas últimas 100 issues com a etiqueta antes de criar. `422` sai da fila; o resto fica pendente.
11. Sem `GITHUB_ISSUES_REPO` (no formato `dono/nome`) e `GITHUB_ISSUES_TOKEN`, a issue fica desligada e o pedido espera.
