# Fusopar — Padrão de design dos painéis (modelo atual)

> **Fontes oficiais** (VM `172.17.2.158`, pasta `/home/n8n/kanban/layout_novo/`):
> - **"Padrão de design dos painéis"** v2 — 02/10/2026 (`padrao-design-paineis-fusopar*.html/.docx`)
> - **"Guia de Interface Fusopar"** v2.3 (`Fusopar_Guia_Interface_v2_3*.docx` + `Fusopar_Guia_Interface_Referencia_Visual*.html`)
>
> **Quando os dois divergem, vale o Padrão dos painéis** (mais novo e específico): tabela **zebrada**, **três temas**,
> **sem Recentes/Fixados**, menu lateral sempre.
>
> **Implementação de referência** (a que está no ar no Painel de Logística / Fusopar Vision desde 16/10/2026):
> [`assets/painel/fusopar-ui.css`](../assets/painel/fusopar-ui.css) e [`assets/painel/fusopar-tema.js`](../assets/painel/fusopar-tema.js).
> Copie esses dois arquivos para um painel HTML/JS novo em vez de reescrever o CSS. (Algumas regras no fim do CSS são
> específicas do Painel de Logística — `.rk-wrap`, `.b-waved`, `.tv-cta` — e podem ser removidas em outro projeto.)

---

## 1. Princípios

- **Três temas** — Claro, Escuro e **Fusopar** (escuro azulado da marca). Não existe mais "dark-first": sem escolha
  salva, a tela segue o sistema operacional; a TV (`?tv=1`) sem escolha fica no Escuro.
- **Só tokens, nunca cor direta.** É isso que faz a mesma tela funcionar nos três temas.
- **Menu lateral sempre.** Nada de menu horizontal no topo para trocar de área.
- **O máximo de informação na mesma linha:** título + contexto à esquerda, ações à direita.
- **Tabela é o centro** dos sistemas operacionais (ordens, remessas, cotações, compras, estoque, cadastros, dados do
  Dynamics). Cards só resumem (KPIs).
- **Uma ação principal por tela**, na cor de destaque. O resto é secundário.
- **Botão "abraça" o conteúdo**, mas tem cara de botão (fundo + borda).
- **Sem Recentes e Fixados** — nem no menu, nem na tela de Início.
- **A cor nunca é o único sinal** (selo = ponto + texto).
- **Animações curtas e desligáveis** (`prefers-reduced-motion`).

---

## 2. Paleta oficial (três temas)

### 2.1 Como os temas se ligam

| Tema | Classe no `<html>` |
|---|---|
| Claro | `light-mode` |
| Escuro | *(nenhuma)* |
| Fusopar | `tema-fusopar` |

O **Claro é a base** (`:root`). O **Escuro** sobrescreve em `html:not(.light-mode)`. O **Fusopar** sobrescreve de novo
em `html.tema-fusopar:not(.light-mode)`. Token que um tema não redefine é herdado do anterior (o Fusopar usa err/ok/warn
do Escuro; todos usam as cores de marca do Claro).

> A classe fica no **`<html>`**, não no `<body>`. O antigo `body.light-mode` está **obsoleto**.

### 2.2 Todos os tokens

| Token | Uso | Claro | Escuro | Fusopar |
|---|---|---|---|---|
| `--m` | Marca: azul-marinho (estrutura, títulos) | `#202951` | ↑ | ↑ |
| `--a` | Marca: azul médio (ação) | `#205EA0` | ↑ | ↑ |
| `--c` | Marca: ciano (marcador, gráfico, foco de campo) | `#1DACC9` | ↑ | ↑ |
| `--bg` | Fundo da tela | `#F6F7F9` | `#0A1422` | `#0A1438` |
| `--card` | Cards e painéis | `#FFFFFF` | `#0F1D31` | `#0F1D4A` |
| `--card2` | Card secundário | `#F9FAFC` | `#13263F` | `#16275B` |
| `--fill` | Preenchimento, somente leitura, hover | `#F1F3F7` | `#13263F` | `#1B2E66` |
| `--line` | Divisores | `#E8EBF0` | `rgba(142,163,189,.14)` | `rgba(140,170,255,.12)` |
| `--field` | Borda de botão e campo | `#DDE1E8` | `#1C3350` | `rgba(160,185,255,.26)` |
| `--tint` | Realce (seleção, contador) | `#EEF3FA` | `rgba(96,165,250,.14)` | `rgba(111,163,219,.16)` |
| `--k` | Texto principal | `#1E1E1C` | `#E6EDF5` | `#E9ECF3` |
| `--heading` | Títulos | `#202951` | `#E6EDF5` | `#E6EAF4` |
| `--g` | Texto secundário | `#617283` | `#B4C3D6` | `#A3AEC2` |
| `--g-on-fill` | Rótulos | `#4E5D6C` | `#8EA3BD` | `#B5BFD0` |
| `--g-off` | Apagado | `#9AA5B2` | `#8EA3BD` | `#7C879C` |
| `--link` | Links e ações | `#205EA0` | `#38BDF8` | `#6FA3DB` |
| `--destaque` | Botão principal, opção ativa | `#205EA0` (azul) | `#F58634` (laranja) | `#205EA0` |
| `--destaque-hover` | Hover do destaque | `#202951` | `#F79A55` | `#2A6DB5` |
| `--on-destaque` | Texto sobre o destaque | `#FFFFFF` | `#0A1422` | `#FFFFFF` |
| `--controle-bg` | Fundo de botão, campo, filtro | `#FFFFFF` | `#13263F` | `#0F1D4A` |
| `--hdr-bg` | Barra superior | `#060D2E` | `#0A1422` | `#060D2E` |
| `--hdr-line` | Linha sob a barra superior | `transparent` | `rgba(142,163,189,.14)` | ↑ |
| `--sb-bg` | Fundo do menu lateral | `#E8EBF0` | `#07101C` | `#0C1840` |
| `--sb-line` | Divisórias do menu | `#DDE1E8` | `rgba(142,163,189,.10)` | ↑ |
| `--sb-hover` | Item do menu (hover) | `#DFE3EA` | `rgba(255,255,255,.05)` | `rgba(140,170,255,.08)` |
| `--sb-active` | Item ativo do menu | `#D3DCE8` | `rgba(96,165,250,.14)` | `rgba(111,163,219,.18)` |
| `--sb-active-bd` | Borda do item ativo | `transparent` | `rgba(96,165,250,.30)` | `transparent` |
| `--sb-marker` | Marcador do item ativo | `#1DACC9` | `#60A5FA` | `#1DACC9` |
| `--nav-text` | Texto do menu | `#3A4658` | `rgba(255,255,255,.80)` | `#C9D0DD` |
| `--sb-muted` | Rótulos de grupo e ícones do menu | `#4E5D6C` | `rgba(255,255,255,.50)` | `#A3AEC2` |
| `--row-line` | Linha entre linhas da tabela | `#F0F2F5` | `rgba(142,163,189,.10)` | `rgba(140,170,255,.09)` |
| `--row-alt` | Listra da tabela | `#F7F8FB` | `#112138` | `#122253` |
| `--row-hover` | Linha com mouse em cima | `#EEF1F6` | `#172C48` | `#182B62` |
| `--row-sel` | Linha selecionada | *(usa `--tint`)* | `#1A304D` | `#13265C` |
| `--err` | Erro (só estados) | `#B3261E` | `#F08A82` | ↑ |
| `--ok` | Sucesso (só estados) | `#1E7145` | `#5CC58E` | ↑ |
| `--warn` | Alerta (só estados) | `#A56A00` | `#E6B04F` | ↑ |

↑ = herdado do tema à esquerda.

**Destaque:** azul no Claro e no Fusopar, **laranja no Escuro**. No Escuro o texto sobre o laranja é **escuro**
(`--on-destaque: #0A1422`): branco sobre `#F58634` tem contraste baixo demais.

O CSS pronto (copiar e colar) é a seção 1 de [`fusopar-ui.css`](../assets/painel/fusopar-ui.css).

### 2.3 Variáveis antigas (ponte para migração)

Telas antigas usam `--card/--text/--blue/--border/--muted/--accent…`. Em vez de reescrever cada regra, aponte os nomes
antigos para os tokens (seção 2 do `fusopar-ui.css`): `--text: var(--k)`, `--muted: var(--g)`, `--border: var(--line)`,
`--blue: var(--link)`, `--green: var(--ok)`, `--amber: var(--warn)`, `--red: var(--err)`, `--radius: var(--r-card)` etc.
Assim o CSS antigo segue os três temas sem edição. Carregue o `fusopar-ui.css` **depois** do `<style>` da página.

---

## 3. Tipografia

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Carlito:ital,wght@0,400;0,700;1,400&family=Poppins:wght@400;600;700&display=swap" rel="stylesheet">
```

| Uso | Fonte | Tamanho |
|---|---|---|
| Títulos (h1–h4), números de KPI, botões, marca | **Poppins** (`--fonte-titulo`) | H1 da tela 26 px Bold; H2 24; H3 18 Regular |
| Corpo, tabelas, campos | **Carlito** (`--fonte-corpo`, fallback Calibri) | 15 px corpo, 14 px tabela |
| Rótulo de campo | Carlito 13 px, `--g` | |
| Cabeçalho de tabela | Carlito **Bold 13 px**, `--g-on-fill`, **sem caixa alta** | |
| Rótulo de KPI | Carlito Bold 12,5 px, caixa alta, `letter-spacing .04em` | |

`body { font-variant-numeric: tabular-nums; }` — números alinham em colunas.

---

## 4. Medidas

| Item | Valor |
|---|---|
| Escala de espaço | base **4 px** (4, 8, 12, 16, 24, 32, 48, 64) |
| Raios | `--r-sm` **6** (tooltip, item de lista) · `--r` **8** (botão, campo) · `--r-card` **12** (card, menu) · `--r-modal` **16** (modal, painel) |
| Elevação | `--sombra-0` card · `--sombra-1` menu, toast · `--sombra-2` modal. **No escuro a separação vem da borda `--line`**, não da sombra |
| Barra superior | `--hdr-h` **56 px** |
| Menu lateral | `--sb-w` **248 px** aberto · `--sb-w-rail` **72 px** recolhido |
| Botão | altura mínima **34 px** (padrão do painel); 40 px em formulário |
| Conteúdo | `padding: 20px 32px 32px` (16 px abaixo de 680 px) |

---

## 5. Estrutura da tela

```text
html (classe do tema)
└── body
    ├── a.skip-link → #main-content
    └── .app
        ├── aside.sidebar ............ menu lateral (marca no topo, grupos, rodapé)
        └── .main
            ├── header.top-banner .... barra superior fina: nome do portal + Configurações + avatar
            └── main.content#main-content
                ├── nav.trilha ....... Início / Área / Tela
                ├── .cabecalho-tela .. [Voltar][Início] título + contexto ............ ações
                ├── .kpi-grid ........ KPIs (opcional)
                └── .widget .......... card com filtros e TABELA
```

### 5.1 Barra superior (uma barra de ponta a ponta)

É feita de **duas peças que se encostam**: o topo do menu (`.sidebar-logo`, com a marca) e o `.top-banner` da área
principal. As duas usam `--hdr-bg` e a mesma altura (`--hdr-h`), então leem como **uma barra só**. Nada de degradê,
blur ou banner alto.

- `.portal-nome` — nome do portal (ex.: "Logística"), Poppins 14 px, branco, com um divisor à esquerda.
- `.hdr-acoes` à direita: **Configurações** (engrenagem, `.cfg` → `.hdr-btn.cfg-btn` + `.cfg-painel`) e **avatar**
  (`.avatar`, iniciais, fundo `--a`).
- Tarja de ambiente (`DEV`) fica ao lado da marca, no topo do menu.

### 5.2 Menu lateral

- **Marca no topo do menu**: logo completo com o menu aberto; com o menu recolhido, o **monograma/símbolo** (ex.: "FI"
  da Fusopar Intelligence, "FV" da Fusopar Vision). A marca fica visível nos dois estados.
- Botão **≡** (`.nav-toggle`, 40 × 40) recolhe/expande; o menu recolhido vira **trilho de 72 px** com itens 44 × 40
  centralizados e sem barra de rolagem visível.
- **Itens em grupos** (`.nav-grupo` + `.nav-label` em caixa alta 11,5 px `--sb-muted`); entre grupos no trilho, uma linha.
- Item (`.nav-item`): 40 px de altura, raio 8, ícone 18 px em `--sb-muted`. **Ativo**: fundo `--sb-active`, texto
  `--heading` bold (branco no escuro), ícone `--link` e **marcador de 3 px** à esquerda em `--sb-marker`.
  Use `aria-current="page"` no ativo.
- Rodapé discreto (`.sidebar-footer`, 12 px `--sb-muted`).
- **Sem Recentes e Fixados.**

### 5.3 Título da tela (regra 1.4 — tudo na mesma linha)

```html
<nav class="trilha" aria-label="Você está em"><a href="index.html">Início</a><span class="sep">/</span><span>Expedição</span><span class="sep">/</span><b aria-current="page">Contêineres Enviados</b></nav>
<div class="cabecalho-tela">
  <div class="top-banner-text">
    <h1>Contêineres Enviados</h1>
    <p>Packing fechado hoje · remessa não remetida</p>
  </div>
  <div class="top-actions">
    <div class="live"><span class="dot"></span><span>atualizado 10:42</span></div>
    <button class="btn btn-principal">…ação principal…</button>
  </div>
</div>
```

- `.cabecalho-tela`: flex com quebra — título à esquerda (`margin-right:auto`), ações à direita; em tela estreita os
  botões descem sozinhos. H1 Poppins **26 px Bold** `--heading`; contexto 14 px `--g`.
- **Voltar (←) e Início (casinha)** à esquerda do título (`.tela-nav` com `.btn.btn-ico-q`) — injetados pelo
  `fusopar-tema.js`. Voltar = tela anterior do histórico se for do mesmo painel; senão sobe um nível da trilha.
  Não aparecem no Início nem no modo TV.

---

## 6. Seletor de tema (dentro de Configurações)

**Um seletor só**, dentro do menu Configurações (engrenagem): três botões lado a lado — **sol = Claro, lua = Escuro,
hexágono (cabeça do parafuso) = Fusopar**. A opção atual fica na cor de destaque. Três botões em vez de um que gira:
o usuário vê tudo e troca num clique.

- **Sem piscar:** o tema salvo é aplicado **antes de a página pintar** → `fusopar-tema.js` carregado **síncrono no
  `<head>`, antes do CSS**.
- Chave `localStorage['tema']` = `claro | escuro | fusopar` (o script também grava `fusoTheme = light|dark` por
  compatibilidade com telas antigas).
- Primeira visita: segue o sistema operacional. TV sem escolha: Escuro.
- **Transição suave**: View Transitions (fade de 260 ms); sem suporte, anima as cores por 220 ms com `html.tema-trocando`;
  com "reduzir movimento", troca seca.
- Dispara o evento **`tema-mudou`** (`detail.tema`) — gráficos e o que pinta por JS escutam e redesenham.
- API: `window.fusoTema.atual()` / `window.fusoTema.trocar('claro')`.

```html
<div class="cfg">
  <button type="button" class="hdr-btn cfg-btn" aria-haspopup="true" aria-expanded="false" aria-label="Configurações" title="Configurações"><!-- engrenagem --></button>
  <div class="cfg-painel" role="dialog" aria-label="Configurações" hidden>
    <p class="cfg-titulo">Configurações</p>
    <p class="cfg-rot" id="cfgTemaRot">Tema</p>
    <div class="seletor-tema" role="radiogroup" aria-labelledby="cfgTemaRot">
      <button type="button" role="radio" data-tema="claro" aria-checked="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>Claro</button>
      <button type="button" role="radio" data-tema="escuro" aria-checked="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>Escuro</button>
      <button type="button" role="radio" data-tema="fusopar" aria-checked="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 2.5l8.2 4.75v9.5L12 21.5l-8.2-4.75v-9.5z"/><circle cx="12" cy="12" r="3"/></svg>Fusopar</button>
    </div>
  </div>
</div>
```

Teclado: setas trocam a opção; Esc fecha o painel e devolve o foco à engrenagem; clique fora fecha.

---

## 7. Componentes

### 7.1 Botões (padrão §2, Guia §4.3)

| Classe | Uso |
|---|---|
| `.btn` | Secundário: fundo `--controle-bg`, borda `--field`, Poppins 600 13,5 px, padding `6px 12px`, min-height 34 px, raio 8, ícone 16 px |
| `.btn.btn-principal` | **A** ação principal da tela (criar, liberar, confirmar): `--destaque` / `--on-destaque` |
| `.btn.btn-ico-q` | Botão só de ícone 36 × 36 (com `aria-label` e `title`) |
| `.btn .contador` | Contador dentro do botão ("Em aberto **1.603**") — pílula `--tint` / `--link` |
| `.btn-refresh` | "Atualizar agora" quando é a ação principal da tela |

- Sem largura fixa; `white-space: nowrap`; hover `--fill`; foco `outline 2px --link`.
- **Destrutivo** (desativar/excluir): só dentro de diálogo de confirmação, em vermelho (`--err`); o cancelar é secundário.
  Registros são **desativados**, não excluídos.

### 7.2 Indicador "atualizado" (`.live`)

Selo neutro (pílula, borda `--field`), ponto verde (`--ok`); com erro: `.live.erro` (fundo e texto em `--err`).

### 7.3 KPIs (Guia §6.10)

`.kpi-grid` (gap 16) com `.kpi`: card `--card`, borda `--line` (sem borda no Claro), raio 12, `padding 16px 20px`.
`.label` Carlito Bold 12,5 px caixa alta `--g` (ícone em `--c`); `.value` **Poppins Bold 28 px** `--heading`;
`.sub` 13 px `--g`. Variantes: `.kpi.alerta` (valor em `--link`), `.kpi.accent` (valor em `--g`).

### 7.4 Card de conteúdo (`.widget`)

`--card`, borda `--line` (transparente no Claro, com `--sombra-0`), raio 12. Cabeçalho `.widget-header`
(`padding 12px 18px`, linha `--line`) com `.widget-title` Poppins 15 px 600 + ícone `--link`, e os filtros à direita.

### 7.5 Abas (Guia §5.2)

Texto cinza `--g`; **ativa** em `--heading` **bold** com **sublinhado ciano de 2 px** (`box-shadow: inset 0 -2px 0 var(--c)`);
linha de base `--line`; 4 px entre abas. **Não** usar pílulas coloridas.

### 7.6 Filtros e campos (Guia §4.5)

Campo: `--controle-bg`, borda `--field`, raio 8, min-height 34. **Foco**: borda `--a` + halo
`0 0 0 4px color-mix(in srgb, var(--c) 18%, transparent)`. Placeholder `--g` (nunca substitui o rótulo).
Erro: borda e mensagem em `--err` abaixo do campo. Somente leitura: fundo `--fill`. Dropdown de múltipla escolha
(`.ms-dd` / `.ms-btn` / `.ms-panel`) com ações "Todos / Nenhum".

### 7.7 Tabelas (padrão §3, Guia §5.1) — componente central

- **Zebrada nos três temas**: `tbody tr:nth-child(even) td { background: var(--row-alt) }`; hover `--row-hover`;
  linha entre linhas `--row-line`; selecionada `aria-selected="true"` → `--row-sel` (Claro: `--tint`).
- Cabeçalho: fundo `--card`, linha inferior `--line`, Carlito **Bold 13 px** `--g-on-fill`, **sem caixa alta**.
  Seta de ordenação em `--link`.
- Células `padding 10px 12px`, 14 px; código/número de documento na 1ª coluna em `--link` bold.
- **A linha inteira abre o detalhe** (não só o número):

```js
// <tr data-abrir="/cotacoes/CT000414632" tabindex="0">
document.querySelectorAll('.grade tbody').forEach(function (corpo) {
  function abrir(tr) { if (tr && tr.dataset.abrir) window.location.href = tr.dataset.abrir; }
  corpo.addEventListener('click', function (e) {
    if (e.target.closest('input, button, a, select, label, [data-nao-abre]')) return; // caixa, "⋯", links fazem a própria coisa
    if (window.getSelection().toString()) return;                                     // estava selecionando texto
    abrir(e.target.closest('tr'));
  });
  corpo.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.matches('tr')) abrir(e.target); });
});
```

- A tabela fica num card; quem rola para o lado é **a tabela**, nunca a página (`.main { min-width: 0 }`).
- Prever carregando (esqueleto), vazio (`.empty` com frase + ação), ordenação, filtros, paginação quando longa.

### 7.8 Status como fluxo de bolinhas (padrão §3.3)

Uma bolinha por etapa: **feita** (azul `--a` com ✓), **atual** (anel `--c` com halo), **futura** (anel `--g-off`),
ligadas por traço `--field`. Hover/foco mostra o nome da etapa (e, na atual, há quanto tempo). Na tabela, ao lado do
selo da etapa atual. Use `<ol class="fluxo" aria-label="Andamento: etapa 3 de 6, …">` com `<li tabindex="0" data-dica="…">`.
CSS completo no documento oficial, seção 3.3.

### 7.9 Selos de situação (Guia §5.7)

`.badge`: pílula com **ponto + texto**, fundo da cor a ~13 % (`color-mix(in srgb, var(--selo) 13%, transparent)`).
`--selo`: em curso `--link`; etapa interna `--c`; concluído `--ok`; carregado `--a`; cancelado `--err`; outro `--g`.
Identificador (ex.: site) é **chip neutro** sem ponto (`.b-site`: fundo `--fill`).

### 7.10 Toast (Guia §5.6)

**Nunca `alert()`.** Use `fusoToast(texto, 'success'|'info'|…)`: card `--card`, borda `--line`, raio 12, `--sombra-1`,
ícone na cor funcional (`--ok`, `--link`, `--err`, `--warn`), canto **inferior direito** do painel
(`#fuso-toast-container { bottom:20px; right:20px }`), `aria-live="polite"`.

### 7.11 Diálogos (Guia §5.4, §6.11)

- **Confirmação**: modal de **480 px**, raio 16, ícone da ação; título = a ação, texto = a consequência; ações à
  direita (destrutiva em vermelho, cancelar secundário). `role="dialog"`, `aria-modal`, foco preso, Esc fecha, foco volta.
- **Criação rápida**: painel de **440 px** à direita, raio 16, fundo escurecido a 28 %, só campos essenciais.
- Overlay só fecha por clique se o clique **começou** no overlay (arrastar uma seleção para fora não pode fechar), e
  fechar com algo digitado pede confirmação.

### 7.12 Outros (Guia §5.8–5.12)

Tooltip fundo `--m`/`--k`, 12 px, após 500 ms · menu de ações da linha "⋯" · etapas, paginação, upload (arraste ou
selecione; tipos e limite escritos) · avatares com iniciais · esqueleto para lista carregando · progresso com número
("62% (1.240 de 2.000)") · vazio com frase + ação ("Nenhum pedido em aberto — Criar pedido").

### 7.13 Transição de página

`.pgt` ("Abrindo painel"): fundo `--bg`, marca em `--hdr-bg` com raio 12, rótulo Poppins `--g`. Sem degradê.

---

## 8. Tela de Início (padrão §6)

Todo painel abre numa tela de Início montada a partir das funcionalidades **daquele** painel:

1. Faixa de boas-vindas: data por extenso, "Bom dia/Boa tarde/Boa noite, {primeiro nome}", uma frase do que o painel faz.
2. Bloco **"Criar"**: um card por tipo de registro que o painel cria (ícone, "Novo registro", nome, "+"); card inteiro clicável.
3. Bloco **"O que dá para fazer aqui"**: um card por tela do menu (nome + uma linha); card inteiro clicável.

Sem Recentes nem Fixados. Não inventar funcionalidades que o painel não tem. (Painel que já tem Início em tiles
configurados — ex.: Logística com layout da TV — mantém os tiles; confirmar com o usuário antes de trocar.)

---

## 9. Gráficos animados ("em blocos", padrão §7)

Kit pronto em `/home/n8n/kits/graficos-blocos/` na VM .158 (`graficos-blocos.css` + versão React `.tsx`; a versão em
JS puro está no documento oficial). Componentes: **barraBlocos** (medidor tipo bateria, 0–100 %, último bloco
parcial), **barraComposicao** (parte do todo + legenda com destaque no hover), **barrasHorizontais** (ranking),
**tabelaTaxa** (10 blocos com cor por faixa: ok ≤ 5 %, alerta ≤ 20 %, erro acima), **cardGrafico**,
**destaqueCompartilhado**. O CSS lê os tokens (`--card`, `--k`, `--fill`, `--ok`…), então troca com o tema; animação
de entrada (blocos acendendo em onda, card subindo) **só** com `prefers-reduced-motion: no-preference`.

---

## 10. Modo TV

- Link com `?tv=1` (tela fixa com `&tela=`; site com `&site=`). Menu, barra superior, trilha e cabeçalho da tela somem.
- Tema da TV sem escolha salva: Escuro.
- **Escala única**: o conteúdo é desenhado para 1920 px de largura e escalado (`body.style.zoom = largura/1920`); a
  altura útil é medida na hora (`--tvh` / altura até a barra de botões) — nada de alturas fixas.
- **Nada pode ficar escondido**: cada área encolhe por igual (zoom do `.tv-fit`) até caber; conferir também o que
  estoura **dentro** dos cartões. Testar em 75 %, 100 %, 125 % e 150 % de zoom do navegador.
- Barra de botões flutuante embaixo à direita (site, ações, páginas), compacta (≈ 34 px de altura, 13 px).
- Só redesenhar quando o conteúdo mudar (redesenhar a cada leitura faz a TV "piscar").

---

## 11. Responsividade

| Largura | Comportamento |
|---|---|
| > 860 px | Menu aberto (248 px) ou recolhido pelo usuário (72 px) |
| ≤ 860 px | Menu vira **trilho de 72 px** (só ícones + monograma) |
| ≤ 1100 px | "Atualizar agora" mostra só o ícone |
| ≤ 680 px | Conteúdo com padding 16 px; nome do portal some da barra |

- `.main { min-width: 0 }` — sem isso a página rola para o lado por causa de uma tabela larga.
- Ações do título quebram para a linha de baixo; nunca esconder uma função essencial — reorganizar.
- Validar em 820 px e 390 px sem rolagem horizontal da página.

---

## 12. Acessibilidade (WCAG 2.1 AA)

- `skip-link` como primeiro elemento do `<body>` (fundo `--destaque`).
- `:focus-visible { outline: 2px solid var(--link); outline-offset: 2px }`; na barra superior o foco é `--c`.
- `color-scheme` por tema (`:root{color-scheme:light}` · `html:not(.light-mode){color-scheme:dark}`) — rolagens e
  campos nativos acompanham.
- Selos sempre com texto; ícone sozinho com `aria-label`; menu ativo com `aria-current="page"`; seletor de tema como
  `radiogroup`.
- `prefers-reduced-motion`: troca de tema seca, gráficos sem animação.
- Contraste conferido **nos três temas** (atenção ao texto sobre `--destaque` e ao logo branco sobre fundo claro).

---

## 13. Checklist de revisão de uma tela (padrão §8)

- [ ] Navegação pelo menu lateral; sem menu horizontal de áreas.
- [ ] Logo completo com menu aberto; símbolo/monograma com menu recolhido.
- [ ] Sem Recentes e Fixados (nem no menu, nem no Início).
- [ ] Título e botões na mesma linha; Voltar/Início à esquerda do título.
- [ ] Botões compactos, com fundo e borda visíveis.
- [ ] **Uma** ação principal por tela, em `--destaque` (azul no Claro e Fusopar, laranja no Escuro).
- [ ] Nenhuma cor direta no código: só tokens da paleta oficial.
- [ ] Testada nos **três** temas: Claro, Escuro e Fusopar.
- [ ] Tabelas zebradas, com hover, e a linha inteira abre o detalhe.
- [ ] Status de demanda em bolinhas, com dica no hover.
- [ ] Seletor de tema único, dentro de Configurações, sem piscar ao carregar.
- [ ] Tela de Início com saudação, "Criar" e resumo das funcionalidades.
- [ ] Animações desligam com "reduzir movimento".

---

## 14. Decisões registradas (padrão §9)

| # | Pergunta | Decisão |
|---|---|---|
| 1 | Qual paleta vale? | A paleta oficial de três temas (seção 2). |
| 2 | Destaque azul ou laranja? | Azul no Claro e no Fusopar, laranja no Escuro. |
| 3 | Como marcar o tema? | Um seletor só, classes `light-mode` e `tema-fusopar` no `<html>`. |
| 4 | Painéis sem React? | Gráficos têm versão em JS puro. |
| 5 | Recentes e Fixados | Saem do menu e do Início. |
| 6 | Onde fica o seletor? | Dentro de Configurações. |
| 7 | Dica nas bolinhas? | Sim: nome da etapa e tempo na atual. |
| 8 | Texto do menu escuro | Escuro usa branco 80 %/50 %; Fusopar usa cor fixa. |

Observações da paleta (seguidas como enviadas, a confirmar com o time): no Escuro a barra superior tem a mesma cor do
fundo (separada só por `--hdr-line`); no Fusopar o menu lateral (`#0C1840`) é um pouco mais claro que a tela; no Claro
a linha selecionada usa `--tint` (não há `--row-sel`).

### Marcas usadas hoje

- **FUSOPAR Intelligence** — logo oficial em [`assets/BiLogo.tsx`](../assets/BiLogo.tsx) (símbolo "FI" recolhido).
- **FUSOPAR Vision** — Painel de Logística (`img/logo-fusopar-vision.png` aberto, `img/logo-fv.png` recolhido),
  escolha do usuário em 16/10/2026.
- Favicon dos painéis: `img/logoFI.png`. Use a marca que o painel já usa; não trocar sem pedido.
