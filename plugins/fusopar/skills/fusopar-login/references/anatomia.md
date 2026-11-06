# Anatomia da tela de login Fusopar

Fonte da verdade: `src/app/login/page.tsx` e `src/app/login/login.css` do Portal RH (site-rh). Se este arquivo e o código divergirem, vale o código.

## Grade

```
┌──────────────────────────────────────────────┬─────────────────────┐
│ login__brand  (foto + degradês)              │ login__panel        │
│                                              │   Fusopar Parafusos │ ← login__company (alinhado à direita)
│  [BiLogo]                                    │                     │
│                                              │   Entrar            │ ← login__form, centralizado
│                                              │   texto de apoio    │   (max 360px, margin:auto)
│                                              │   [■ Entrar com MS] │
│  PORTAL INTERNO          ← eyebrow           │   🔒 aviso          │
│  Portal RH               ← headline          │                     │
│  frase de uma linha      ← lead              │                     │
│  ─────────────────────── ← fio               │                     │
│  RECONHECIMENTOS GPTW · 2025                 │                     │
│  [selo][selo][selo][selo]                    │ © ano  ·  Auth      │ ← login__footer
└──────────────────────────────────────────────┴─────────────────────┘
   minmax(0, 1fr)                                clamp(400px, 30vw, 500px)
```

- `.login`: `display: grid`, `grid-template-columns: minmax(0, 1fr) clamp(400px, 30vw, 500px)`, `min-height: 100vh`.
- `.login__brand` e `.login__panel`: coluna flex com `justify-content: space-between` — logo em cima, conteúdo embaixo; empresa em cima, rodapé embaixo, formulário no meio.
- Padding das duas colunas: `clamp(24px, min(4vw, 6vh), 48px)` vertical; horizontal `clamp(32px, 4.4vw, 64px)` (marca) e `clamp(24px, 4.4vw, 64px)` (painel).

## Foto e escurecimento

- Foto `parafusos-porca-arruela.webp`, `object-fit: cover`, `object-position: 45% 55%` (peças no centro, com o parafuso hexagonal gravado FUSOPAR à frente, parafusos Torx, porcas e arruelas; o corte em tela estreita sai das bordas vazias).
- Camadas: moldura da foto em `z-index: -2`, degradê `::after` em `z-index: -1`, `isolation: isolate` na seção.
- Degradê em duas camadas:
  1. Horizontal: `--canvas` 0% → transparente 12%…78% → `--canvas` 100% (funde a foto no painel).
  2. Vertical (de baixo para cima): `--canvas` 0% → 82% 32% → 20% 62% → 55% 100% (com `color-mix(in oklab, ...)`). Forte embaixo (texto legível), leve no meio (peças aparecem), médio em cima (logo).

## Tipografia

| Elemento | Fonte | Tamanho | Peso | Cor |
|---|---|---|---|---|
| eyebrow | Carlito | 13px, caixa alta, `letter-spacing: .16em` | 700 | `--blue-600` (#38bdf8) |
| headline (h1) | Poppins | `clamp(32px, 3.2vw, 46px)`, `line-height 1.08`, `-0.02em`, `text-wrap: balance` | 600 | branco |
| lead | Carlito | 19px, `line-height 1.5`, max 480px | 400 | branco 72% |
| rótulo dos selos | Carlito | 12px, caixa alta, `.14em` | 700 | branco 58% |
| empresa (topo do painel) | Carlito | 14px | 400 | `--muted` |
| título "Entrar" (h2) | Poppins | 28px, `-0.01em` | 600 | `--text-2` |
| texto de apoio | Carlito | 16px, `1.5` | 400 | `--muted` |
| aviso | Carlito | 14px, `1.5` | 400 | `--muted` |
| botão | Segoe UI → Carlito | 15px | 600 | #fff |
| rodapé | Carlito | 13px | 400 | `--muted` |

## Cores (tema escuro, sempre)

O `<main>` leva `class="login dark"`: a tela é escura mesmo com o sistema no tema claro.

| Token | Valor | Uso |
|---|---|---|
| `--canvas` | #0a1422 | fundo, degradês |
| `--surface` | #0f1d31 | painel da direita |
| `--text-2` | #e6edf5 | "Entrar" |
| `--muted` | #b4c3d6 | textos secundários |
| `--blue-600` | #38bdf8 | eyebrow |
| `--on-solid` | #ffffff | logotipo |

Fios translúcidos (não são tokens, ficam como estão): borda do painel `rgba(255,255,255,.06)`, fio dos selos `.12`, borda do aviso `.07` com fundo `.04`.

## Componentes

- **Logo**: `BiLogo` com `color: var(--on-solid)`, largura `clamp(168px, 13vw, 200px)` (152px no celular). FUSOPAR em `currentColor`, "Intelligence" laranja #F58634 fixo.
- **Selos GPTW**: grade numa linha só, `--seal: min(96px, 12.5vh)` (64px no celular), colunas `minmax(0, var(--seal))`. Aro de 1px branco 16% + sombra `0 12px 24px -10px rgba(0,0,0,.7)`, raio 3px. Ordem: mais recente primeiro. Alt = texto do selo.
- **Botão "Entrar com Microsoft"** (guia de marca da Microsoft): 100% de largura, `min-height 48px`, fundo #2f2f2f (hover #3b3b3b), borda branco 14%, raio 6px, quatro quadrados #F25022 #7FBA00 #00A4EF #FFB900 à esquerda, gap 12px; `:active` desce 1px; foco com halo `0 0 0 3px rgba(125,211,252,.3)`. Cores fixas: marca de terceiro, não vira token.
- **Aviso**: ícone `Lock` (Lucide, 20px) + texto; padding 16px, raio 8px.
- **Rodapé**: `© {ano} Fusopar Parafusos` e `Autenticação Microsoft Entra ID`, `space-between`, quebra com `flex-wrap`.

## Movimento

`@keyframes login-rise` (opacidade 0 + 14px abaixo → posição), 0.6s, `cubic-bezier(0.16, 1, 0.3, 1)`: logo 0s, formulário 0.04s, intro 0.06s. Desligado em `prefers-reduced-motion: reduce`.

## Responsividade (cinco faixas)

Validada em 03/11/2026 no Painel de Cotações, com a foto atual (1672×941), em 320×568, 375×667, 390×844, 430×932, 768×1024, 1024×1366, 844×390, 1180×820, 1366×768 e 1920×1080: sem rolagem horizontal em nenhuma, os quatro selos sempre numa linha, as peças da foto sempre inteiras.

| Faixa | Condição (media query) | Layout |
|---|---|---|
| 1. Desktop / notebook | padrão | duas colunas (grade acima) |
| 2. Celular e tablet em pé | `(max-width: 899px), (max-width: 1024px) and (orientation: portrait) and (pointer: coarse)` | uma coluna: foto no topo, "Entrar" num cartão |
| 3. Tablet em pé | a 2 com `min-width: 600px` | a mesma coluna, com mais respiro |
| 4. Celular pequeno | `max-width: 359px` | a mesma coluna, compactada |
| 5. Celular deitado | `(orientation: landscape) and (max-height: 540px)` | volta às duas colunas, compactas |

Só a largura não separa tablet em pé de tablet deitado (iPad Pro em pé = 1024px = iPad antigo deitado); o `pointer: coarse` evita que uma janela estreita de desktop vire celular.

### Faixa 2: celular e tablet em pé

- `.login` vira `flex` em coluna; a marca tem `min-height: clamp(460px, 56svh, 600px)`, padding `28px 20px 28px` (+ `safe-area-inset-top`), gap 40px.
- **Foto na proporção original, não esticada**: com `cover` num topo em retrato, a foto paisagem perderia as peças pelas laterais. A moldura fica no alto com `aspect-ratio: 1672 / 941`, `width: 130%` e `left: -6%` — o conjunto (de ~22% a ~80% da largura da foto) ocupa ~3/4 da tela, um pouco à direita do centro, com o parafuso FUSOPAR logo à direita do eyebrow. `mask-image` dissolve a parte de baixo (`#000 55%` → transparente). O excesso à direita é cortado pelo `overflow: hidden` da marca.
- Degradê só vertical: `--canvas` 40% em cima (logo), 5% em 22%, 55% em 40%, cheio a partir de 62% (título e selos).
- Logo 152px; headline 34px; lead 16px; selos em `repeat(4, minmax(0, 96px))` — ocupam a largura, até 96px cada.
- Painel transparente sobre `--canvas`, sem borda; "Fusopar Parafusos" some; o rodapé desce para o fim da página (`margin-top: auto`).
- **Cartão do "Entrar"**: `max-width 440px`, padding `36px 24px 28px`, raio 18px, borda `rgba(125,211,252,.2)`, fundo em degradê `rgba(20,38,62,.92)` → `rgba(13,26,44,.92)`, brilho `0 0 40px -12px rgba(56,189,248,.28)`. Título centralizado, 32px, com um traço `--blue-600` de 56×3px abaixo (`::after`); texto 15px com `text-wrap: balance`; botão com 52px de altura.

### Faixa 3: tablet em pé (≥ 600px)

- **Foto**: `width: 85%`, alinhada à direita, com a borda esquerda também esmaecida (duas máscaras com `mask-composite: intersect` — sem isso aparece uma emenda vertical). As peças terminam a ~34,5% da largura da tela (72% da altura da foto), então a marca cresce com a largura, `min-height: calc(34.5vw + 400px)`, para o título começar sempre abaixo delas (em 768px: peças até ~265px, eyebrow em ~298px).
- Padding `40px 48px`, gap 56px; logo 184px; headline 44px; lead 19px; cartão com `max-width 480px` e padding `44px 40px 36px`; texto 17px.

### Faixa 4: celular pequeno (≤ 359px)

Marca com `min-height 420px` e padding `24px 16px`; logo 136px; headline 28px; lead 15px; rótulo dos selos 11px; cartão com padding `28px 18px 24px`; título 28px; rodapé empilhado e centralizado.

### Faixa 5: celular deitado (altura ≤ 540px)

Empilhado, só a foto ocuparia a tela. Volta a grade de duas colunas (`minmax(0, 1fr) minmax(340px, 46%)`), desfaz a moldura da faixa 2 (volta ao `cover` com o `object-position: 45% 55%` do desktop), esconde o lead, logo 128px, headline 24px, selos de 56px, cartão compacto (título 22px, botão 44px). Em 844×390 cabe sem rolar.

### Recortes de tela

Os recuos usam `env(safe-area-inset-*)`, que só valem com `viewport-fit=cover` no `<meta name="viewport">` (Next.js: `viewportFit: "cover"` no export `viewport`). Sem isso valem 0 e nada quebra.

## Detalhes do projeto de origem

- `padding-top: var(--env-height, 0px)`: a faixa de ambiente de teste do Portal RH é fixa no topo. Em outro projeto sem faixa, o fallback 0 resolve — pode manter.
- `?trocar=1` depois de "Sair" manda `prompt: "select_account"` ao Entra ID para a Microsoft mostrar a escolha de conta. Recriar só se o projeto também usa Entra ID.
