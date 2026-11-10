---
name: fusopar-email
description: "E-mail de aviso interno no padrão Fusopar (relatório, aviso, pedido de ação, erro de automação): criar em sistema ou fluxo N8N, ou passar um e-mail antigo para o padrão com comparação antes × depois. Só e-mail para a equipe; não é para cliente nem fornecedor."
---

# Fusopar E-mail

Modelo único para os e-mails que sistemas e automações da Fusopar mandam **para a equipe**: vencimentos, relatórios, avisos, pedidos de ação e erros de automação. Ele parte do "Vencimentos do varejo" do Painel de Cotações (repositório `painel_cotacoes`, `templates/emails/vencimentos_varejo.html`) e acrescenta os selos GPTW 2025 no cabeçalho.

## Quando usar

- Criar um e-mail de aviso interno num sistema (Python, Node, Next.js) ou num fluxo do N8N.
- Passar um e-mail interno que já existe para o padrão (roteiro abaixo).

Fica de fora:
- **E-mail para cliente ou fornecedor**, como cotação, pedido confirmado ou OC. Esses continuam como estão.
- **O remetente**, que é livre: cada sistema usa a caixa que já usa.
- **O serviço de envio** (Graph, SMTP ou o nó do Outlook), que também continua o mesmo.

## Regras que não se negociam

- **Copiar o modelo, não reescrever.** Use [assets/email_fusopar.html.j2](assets/email_fusopar.html.j2) (Python) ou [assets/email-fusopar.js](assets/email-fusopar.js) (N8N, Node, Next). As duas versões geram o mesmo HTML; quem mudar uma muda a outra no mesmo PR deste repositório.
- **E-mail é para o Outlook desktop:** só `<table>` e estilo inline, nada de `<style>`, variável CSS, flexbox, grid ou SVG. O porquê está em [references/anatomia.md](references/anatomia.md).
- **Todo texto vindo de dados é escapado** (planilha, D365, formulário). HTML cru só pelo campo `htmlSeguro`, e só com HTML que o próprio código montou.
- **A regra de negócio não muda** ao passar um e-mail para o padrão: quem recebe, quando dispara e o que entra na lista continuam iguais. Diferença de conteúdo vira sugestão separada.
- **Produção não se edita:**
  - fluxo publicado do N8N não se altera pela API;
  - nada se muda na VM sem pedido explícito na conversa;
  - código passa por branch e PR.
- O **CLAUDE.md do projeto** vence esta skill.

## As 4 variações

| `variacao` | Quando | Miolo |
|---|---|---|
| `relatorio` | periódico, com linhas (vencimentos, giro, faturamento) | `secoes`: tabela com cabeçalho; célula com código forte, descrição embaixo e situação colorida (`tom`) |
| `aviso` | aconteceu algo, sem ação ("crédito aprovado", "demanda encerrada") | `ficha`: pares rótulo/valor. Se for o caso, a abertura termina com "Nada a fazer." |
| `acao` | alguém precisa fazer algo ("análise manual", "ajustar LP 11") | `tarefa` (o que fazer e até quando) numa caixa âmbar, mais a `ficha` |
| `erro` | para quem cuida da automação | cabeçalho vermelho, `ficha` (quando, passo, tenta de novo?, itens afetados) e `detalhe` técnico em monoespaçado |

Os exemplos prontos das 4 estão em [assets/exemplos/](assets/exemplos/). Para abrir no navegador, troque `{{SELOS_URL}}` pela URL dos selos.

## Assunto

A função monta o assunto; não escreva à mão.

| `variacao` | Formato |
|---|---|
| `relatorio`, `aviso` | `[Sistema] O que aconteceu — dado principal` |
| `acao` | `[Sistema] Ação necessária: o quê — sobre quem` |
| `erro` | `[Erro] Sistema — o que falhou (dd/mm hh:mm)` |

Sem emoji. A urgência vai nas palavras ("3 vencidos").

## Os dados

O mesmo objeto nas duas versões. A definição completa está no `@typedef DadosEmail` de [assets/email-fusopar.js](assets/email-fusopar.js).

- **Obrigatórios:** `variacao`, `sistema`, `titulo`, `resumo` e `abertura`. A `abertura` aceita texto ou lista de trechos, com `{texto, forte: true}` para negrito.
- **Opcionais:**
  - `destaque`, `tarefa`, `secoes`, `ficha`, `detalhe`, `htmlSeguro`;
  - `botao` (`{texto, link}`, um só, com texto do tipo "Abrir X no sistema");
  - `rodape` (por que a pessoa recebe e com que frequência);
  - `selosUrl`.
- Seção sem linhas não aparece. Não mande e-mail de relatório vazio: o fluxo decide antes, como faz o "Tem Alertas?".

## Como usar

- **Python (Jinja):** copie o `.j2` para a pasta de templates do projeto. O escape está dentro do próprio modelo, então serve qualquer `Environment`, inclusive o `app.jinja_env` do Flask:

  ```python
  modelo = env.get_template("email_fusopar.html.j2").module   # Flask: app.jinja_env
  assunto = str(modelo.assunto(d)).strip()
  html = str(modelo.email(d))
  ```

  Dentro de outro template: `{% from "email_fusopar.html.j2" import email %}` e `{{ email(d) }}`.
- **Node / Next.js:** copie o `.js` para o projeto e use `const { montarEmail } = require("./email-fusopar.js")` (ou `import`). Ele devolve `{ assunto, html }`.
- **N8N:**
  - cole o conteúdo do `.js` num nó Code e termine com `return [{ json: montarEmail({ ... }) }];`;
  - no nó do Outlook, use `subject = {{ $json.assunto }}`, `bodyContent = {{ $json.html }}` e, em Additional Fields, `bodyContentType: html`;
  - se a lista estiver vazia, não envie (nó IF antes).
- **Envio:** use o módulo que o projeto já tem. Num projeto novo, o padrão Graph do Painel de Cotações (`graph_mail.py`) é a referência de leitura.

## Selos GPTW

- Os PNG ficam em [assets/selos/](assets/selos/), com 80×80 e exibidos com 40. Na mesma pasta ficam os fundos do cabeçalho (`fundo-cabecalho.png` e `fundo-cabecalho-erro.png`, o degradê em imagem). Publique a pasta inteira.
- No e-mail, eles vêm de um endereço público fixo. **A URL não fica escrita no código**: ela vem da configuração do projeto (`FUSO_EMAIL_SELOS_URL`), documentada no README do projeto, e é passada em `selosUrl`. Sem ela, o cabeçalho sai sem selos.
- Para trocar os selos (prêmio novo): troque os PNG, a lista `SELOS` nas duas versões (mais recente primeiro, com `alt` igual ao texto do selo) e suba a versão do plugin.

## Roteiro: passar um e-mail existente para o padrão

1. **Achar o e-mail atual:** o nó ou função que monta o HTML, o assunto, os destinatários e os dados que entram.
2. **Montar o "antes":** gerar o HTML atual com dados de um envio real, ou o mais próximo disso, **sem disparar e-mail**.
3. **Montar o "depois":** escolher a variação e gerar o mesmo e-mail no padrão, **com os mesmos dados**.
4. **Página de comparação:** antes e depois lado a lado, numa página local ou num artefato, com uma lista curta do que muda (assunto, informação que entrou ou saiu, texto reescrito). Diferença de conteúdo entra como sugestão separada.
5. **Esperar a decisão** do responsável pelo padrão (hoje, o Lucas, da TI): aprovar, pedir ajuste ou manter o antigo. Nada muda antes disso.
6. **Depois de aprovado:**
   - **código:** branch `feat/` ou `fix/` e PR no fluxo do projeto;
   - **N8N:** entregar o código do nó Code (ou o JSON do nó) para a pessoa colar ou importar.
7. **Teste de envio:** um e-mail para a caixa de quem pediu, antes de ligar para os destinatários reais. Se o sistema não permitir, diga que não foi testado.

A fila dos e-mails a trocar fica num issue do repositório `fusopar-ia`. O retrato de 09/11/2026 está em [references/inventario-2026-11-09.md](references/inventario-2026-11-09.md).

## Relação com outras skills

- `fusopar-design-system` é a interface dos painéis (tokens, temas, CSS). Não serve para e-mail, mas a paleta é a mesma.
- `fusopar-login` tem os selos de origem (SVG/PNG) usados para gerar os PNG daqui.
