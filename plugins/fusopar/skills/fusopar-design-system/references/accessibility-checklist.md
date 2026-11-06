# Checklist de acessibilidade (WCAG 2.1 AA)

Todo painel Fusopar busca WCAG 2.1 nível AA. Regras e CSS de referência em
[fusopar-design-system.md §12](fusopar-design-system.md#12-acessibilidade-wcag-21-aa) e no
[`fusopar-ui.css`](../assets/painel/fusopar-ui.css) — copie em vez de reescrever.

Verificar em toda tela/componente entregue:

- [ ] Skip link como primeiro elemento do `<body>`, apontando para `#main-content`.
- [ ] Foco visível (`:focus-visible`, contorno `--link`; na barra superior `--c`) em todo elemento interativo.
- [ ] Todo campo tem `<label>` visível (`for`/`id`) — placeholder não substitui rótulo; campo obrigatório marcado.
- [ ] Todo botão só de ícone tem `aria-label` (e `title`).
- [ ] Item ativo do menu com `aria-current="page"`; trilha com `aria-label="Você está em"`.
- [ ] Seletor de tema como `role="radiogroup"` + `role="radio"`/`aria-checked`, navegável por setas.
- [ ] Menu Configurações: `aria-haspopup`/`aria-expanded` na engrenagem, Esc fecha e devolve o foco.
- [ ] Toasts em região `aria-live="polite"`.
- [ ] Modais com `role="dialog"`, `aria-modal="true"`, `aria-labelledby`; foco preso, Esc fecha, foco devolvido,
      fundo sem rolar.
- [ ] Linha clicável da tabela focável (`tabindex="0"`) e abre com Enter; fluxo de bolinhas com dica também no foco.
- [ ] Nenhum estado comunicado só por cor — selo = ponto **+ texto**; erro com mensagem.
- [ ] Contraste conferido nos **três temas** (Claro, Escuro, Fusopar), em especial texto sobre `--destaque` (no
      Escuro é `#0A1422` sobre laranja) e o logo branco.
- [ ] `color-scheme` correto por tema (rolagens e campos nativos acompanham).
- [ ] `prefers-reduced-motion: reduce` respeitado (troca de tema seca, gráficos sem animação).
- [ ] Imagens com `alt` descritivo, ou `alt=""` quando decorativas (ex.: monograma ao lado do logo completo).
- [ ] Navegação completa só com teclado, inclusive com o menu recolhido (nome do item no `title`).
- [ ] Ordem de foco lógica (segue a ordem visual).
