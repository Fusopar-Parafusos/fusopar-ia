# Regras de layout, filosofia visual e logotipo

Tokens, medidas e CSS de cada peça: [fusopar-design-system.md](fusopar-design-system.md). Implementação pronta:
[`assets/painel/fusopar-ui.css`](../assets/painel/fusopar-ui.css) + [`assets/painel/fusopar-tema.js`](../assets/painel/fusopar-tema.js).
Este arquivo cobre as decisões de layout (o quê e por quê).

## Filosofia visual

- Ferramenta interna profissional no padrão do **Dynamics 365 com a identidade Fusopar**: quem usa o Dynamics opera
  qualquer painel sem reaprender a navegar.
- **Três temas** (Claro, Escuro, Fusopar), todos de primeira classe — não há tema "principal". Só tokens, nunca cor direta.
- Alta densidade sem poluição: título e ações na mesma linha, cabeçalhos finos, tabela ocupando a tela.
- Barra superior sólida (`--hdr-bg`), sem degradê nem blur. Cards com raio 12 e sombra leve (no escuro, só a borda).
- **Nunca**: banner alto com degradê, glassmorphism, sombras pesadas, bordas luminosas, cores neon, pílulas coloridas
  como abas, cards enormes no lugar de tabela, emojis como ícone, várias ações principais competindo, menu horizontal
  de áreas, blocos "Recentes"/"Fixados".

## Estrutura padrão da aplicação

```text
html (.light-mode | — | .tema-fusopar)
└── body
    ├── a.skip-link
    └── .app (.nav-collapsed quando o menu está recolhido)
        ├── aside.sidebar
        │   ├── .sidebar-logo ........ marca (topo do menu = parte esquerda da barra superior) + tarja DEV
        │   ├── button.nav-toggle .... ≡ recolher/expandir (#navToggle)
        │   ├── a.nav-item ........... Início
        │   ├── .nav-grupo[role=group] > .nav-label + a.nav-item…
        │   └── .sidebar-footer
        └── .main
            ├── header.top-banner .... .portal-nome · .hdr-acoes (Configurações .cfg + .avatar)
            ├── main.content#main-content
            │   ├── nav.trilha
            │   ├── .cabecalho-tela .. (.tela-nav) .top-banner-text (h1 + p) · .top-actions
            │   ├── .kpi-grid
            │   └── .widget (.widget-header com título + .filters) > tabela
            └── footer (opcional)
```

Esqueleto de uma tela real (Painel de Logística):

```html
<head>
  <link rel="icon" type="image/png" href="img/logoFI.png">
  <link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Carlito:ital,wght@0,400;0,700;1,400&family=Poppins:wght@400;600;700&display=swap" rel="stylesheet">
  <script src="fusopar-tema.js"></script>        <!-- SÍNCRONO, antes do CSS: aplica o tema sem piscar -->
  <style>/* CSS próprio da tela (se houver) */</style>
  <link rel="stylesheet" href="fusopar-ui.css">  <!-- DEPOIS do <style> da página: vence o CSS antigo -->
</head>
<body>
<a href="#main-content" class="skip-link">Pular para o conteúdo</a>
<div class="app">
  <aside class="sidebar" role="navigation" aria-label="Menu principal">
    <div class="sidebar-logo">
      <a class="sidebar-home" href="index.html" aria-label="Página inicial">
        <img src="img/logo-completo.png" alt="Fusopar …" class="bi-logo-img"><img src="img/monograma.png" alt="" class="logo-fv">
      </a>
    </div>
    <button type="button" class="nav-toggle" id="navToggle" aria-expanded="true" aria-label="Recolher ou expandir o menu">…</button>
    <a class="nav-item" href="index.html">…<span>Início</span></a>
    <div class="nav-grupo" role="group" aria-labelledby="ng-1">
      <div class="nav-label" id="ng-1">Ordens de venda</div>
      <a class="nav-item active" aria-current="page" href="…">…<span>Urgentes</span></a>
    </div>
    <div class="sidebar-footer">Fusopar Parafusos<br>Painel operacional</div>
  </aside>
  <div class="main">
    <header class="top-banner">
      <span class="portal-nome">Logística</span>
      <div class="hdr-acoes"><div class="cfg">…engrenagem + .cfg-painel com .seletor-tema…</div><div class="avatar">IO</div></div>
    </header>
    <main class="content" id="main-content">
      <nav class="trilha" aria-label="Você está em">…</nav>
      <div class="cabecalho-tela">
        <div class="top-banner-text"><h1>Título</h1><p>contexto</p></div>
        <div class="top-actions">… .live · .btn · .btn.btn-principal …</div>
      </div>
      <div class="kpi-grid">…</div>
      <div class="widget"><div class="widget-header"><span class="widget-title">…</span><div class="filters">…</div></div>…tabela…</div>
    </main>
  </div>
</div>
</body>
```

## Barra superior

- **Fina (56 px)**, sólida em `--hdr-bg`, **uma barra de ponta a ponta**: o topo do menu (marca) encosta no `.top-banner`.
- Conteúdo: nome do portal à esquerda (`.portal-nome`), e à direita **Configurações** (engrenagem → seletor de tema e
  outros ajustes, ex.: "Configurar TV") e o **avatar**. Não colocar título da tela nem filtros na barra superior — o
  título mora no conteúdo (`.cabecalho-tela`).

## Menu lateral

- Sempre presente; **248 px** aberto, **72 px** recolhido (trilho só com ícones + monograma). Botão ≡ no topo.
- Itens **em grupos** com rótulo em caixa alta; item ativo com fundo `--sb-active`, marcador ciano de 3 px e
  `aria-current="page"`. No trilho, tooltip/`title` em cada item.
- Logo completo aberto; **monograma/símbolo** recolhido. Sem Recentes e Fixados.
- Em projetos com várias telas estáticas, o menu é gerado num só lugar (no Painel de Logística:
  `tools/update-sidebars.ps1`, com `$GRUPOS`) — tela nova precisa entrar num grupo.

## Título da tela e ações

- Trilha (`Início / Área / Tela`) acima do título.
- **Título + contexto à esquerda, ações à direita, na mesma linha**; em tela estreita as ações descem sozinhas.
- **Voltar** e **Início** como botões de ícone à esquerda do título (injetados pelo `fusopar-tema.js`).
- **Uma** ação principal (`.btn-principal`, cor de destaque); o resto em `.btn` secundário. "Atualizar agora" e o
  indicador "atualizado hh:mm" (`.live`) também ficam aqui.

## Prioridade para sistemas operacionais (tabela × card)

Sistemas com ordens, remessas, cotações, compras, notas fiscais, qualidade, estoque, cadastros, aprovações, dados do
Dynamics → o foco é a **tabela**:

- KPIs compactos numa linha (`.kpi-grid`), card com filtros logo acima da tabela.
- Tabela zebrada, linha inteira clicável, cabeçalho sticky em listas longas, rolagem horizontal **da tabela**.
- Cards resumem indicadores — nunca substituem a lista de registros.

## Responsividade

- > 860 px: menu aberto ou recolhido pelo usuário. ≤ 860 px: trilho de 72 px. ≤ 680 px: conteúdo com 16 px de margem,
  nome do portal some.
- `.main { min-width: 0 }` para a página nunca rolar para o lado; tabelas largas rolam dentro do card.
- Nunca esconder função essencial para caber — reorganizar. Validar em 1440, 1024, 820 e 390 px.

## Temas

- Classe no **`<html>`**: `.light-mode` (Claro), nenhuma (Escuro), `.tema-fusopar` (Fusopar). `body.light-mode` é
  obsoleto.
- `fusopar-tema.js` no `<head>`, síncrono, antes do CSS; chave `localStorage['tema']`; seletor dentro de Configurações;
  evento `tema-mudou` para quem pinta por JS.
- Menu lateral: claro no Claro (`#E8EBF0`), escuro no Escuro e no Fusopar — vem dos tokens `--sb-*`, não fixar cor.

## Logotipo — regra obrigatória

Use a marca do painel em que está trabalhando:

- **FUSOPAR Intelligence** — componente oficial [assets/BiLogo.tsx](../assets/BiLogo.tsx) (FUSOPAR `#FEFEFE` +
  Intelligence `#F58634`); recolhido, o símbolo **FI**.
- **FUSOPAR Vision** — Painel de Logística (`img/logo-fusopar-vision.png` + monograma `img/logo-fv.png`).
- Painel sem marca própria definida: usar FUSOPAR Intelligence. Não trocar a marca de um painel sem pedido.

Local padrão: **topo do menu lateral** (`.sidebar-logo`), que fica sobre `--hdr-bg` escuro nos três temas — por isso
o logo branco sempre tem contraste. Em tela de login, sobre fundo escuro ou dentro de uma área `--hdr-bg`.

```tsx
import BiLogo from '@/components/BiLogo';
<div className="sidebar-logo"><BiLogo className="fusopar-logo" /></div>
```

```css
.fusopar-logo { width: 165px; height: auto; max-width: 100%; }
```

**Nunca**: converter o logo em texto; redesenhar; alterar caminhos, proporções ou cores (`fill`); remover
"Intelligence"/"Vision"; esticar ou cortar; usar outra logo sem autorização.

**Projetos sem React** (HTML puro, PHP, Vue, Angular…): extrair o `<svg>` de `assets/BiLogo.tsx` para um `.svg`
estático preservando `viewBox`, `<path>`, `fill` e `role="img"`/`aria-label`, e inserir no topo do menu.
