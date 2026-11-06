---
name: fusopar-design-system
description: Use when creating, modernizing, fixing, or standardizing the visual design of any Fusopar internal site, system, or panel — dashboards, sidebars, headers, forms, tables, login screens. Triggers include "crie um painel para a Fusopar", "modernize esta tela", "ajuste o layout deste site", "deixe no padrão Fusopar", "crie um dashboard interno", "melhore a sidebar", "padronize este sistema", "aplique o design system da Fusopar".
---

# Fusopar Design System

## Overview

Aplica o **"Padrão de design dos painéis" v2 (02/10/2026)** + **"Guia de Interface Fusopar" v2.3** — o modelo que está
no ar hoje nos painéis (Painel de Logística / Fusopar Vision, Kanban, Cotações, Compras…) — a um projeto já aberto,
preservando funcionalidades, regras de negócio, integrações e estrutura.

Em uma frase: **três temas (Claro, Escuro, Fusopar) só com tokens**, barra superior fina, **menu lateral em grupos**
(recolhível), **título + ações na mesma linha**, **uma ação principal por tela**, **tabela zebrada com a linha inteira
clicável**, fontes **Poppins + Carlito**, seletor de tema dentro de **Configurações**, sem Recentes/Fixados.

A implementação de referência (copiar, não reescrever) está em [assets/painel/](assets/painel/):
`fusopar-ui.css` (paleta dos 3 temas + todos os componentes + ponte das variáveis antigas) e `fusopar-tema.js`
(tema sem piscar, seletor em Configurações, Voltar/Início no título).

## When to use

Qualquer pedido de criar, modernizar, corrigir ou padronizar a interface de um site/sistema/painel da Fusopar — telas
administrativas, dashboards, formulários, cabeçalhos, menus, telas de login, modo TV. Não é para arquitetura de
backend, regra de negócio ou integração — só a camada visual.

## Antes de alterar qualquer coisa: analisar o projeto

1. Ler a estrutura do projeto e identificar o framework e o sistema de estilos (CSS puro, Tailwind, styled-components…).
2. Ver se o projeto **já usa** o padrão (procurar `fusopar-ui.css`, `fusopar-tema.js`, tokens `--hdr-bg`/`--destaque`,
   classes `light-mode`/`tema-fusopar` no `<html>`). Se sim, **seguir o que já existe** e só completar.
3. Identificar layout principal (menu, barra, título), componentes, ícones, tabelas, formulários, autenticação, ids
   usados por JS, e a marca do painel (Intelligence ou Vision).
4. Escrever um plano curto e executar — sem pedir confirmação para mudanças óbvias e reversíveis; alterar os arquivos,
   não só descrever.

## Regras não-negociáveis

- **Ler [references/fusopar-design-system.md](references/fusopar-design-system.md) antes de estilizar** — paleta
  oficial (todos os tokens dos 3 temas), tipografia, medidas, estrutura, componentes, seletor de tema, Início,
  gráficos, modo TV, checklist. **Nunca usar cor direta**: só tokens.
- **Três temas, classe no `<html>`**: `.light-mode` (Claro) · nenhuma (Escuro) · `.tema-fusopar` (Fusopar). Destaque
  azul no Claro/Fusopar e **laranja no Escuro**. `body.light-mode` e "dark-first" são do modelo antigo — não usar.
- **Testar nos três temas.**
- **Logo do painel no topo do menu** (completo aberto, símbolo/monograma recolhido) — sem redesenhar nem alterar
  cores. Regras em [references/layout-rules.md](references/layout-rules.md#logotipo--regra-obrigatória).
- **Preservar tudo que é funcional**: regras de negócio, endpoints, payloads, nomes de campo, ids usados por JS,
  validações, filtros, ações, permissões, autenticação — ver [references/component-patterns.md](references/component-patterns.md).
- **Tabela antes de card** em sistemas operacionais; cards só para KPIs/resumos.
- **Nunca `alert()`** — usar `fusoToast` ou o toast do projeto.
- **Sem Recentes e Fixados**; **sem menu horizontal de áreas**.

## Referências

- [references/fusopar-design-system.md](references/fusopar-design-system.md) — o padrão completo: fontes oficiais,
  paleta (tabela de tokens Claro/Escuro/Fusopar), tipografia, medidas, estrutura da tela, seletor de tema, botões,
  KPIs, cards, abas, campos, tabelas (zebra + linha clicável), fluxo de bolinhas, selos, toast, diálogos, Início,
  gráficos em blocos, modo TV, responsividade, acessibilidade, checklist e decisões.
- [references/layout-rules.md](references/layout-rules.md) — filosofia, esqueleto HTML de uma tela, barra superior,
  menu em grupos, título e ações, tabela × card, responsividade, temas, logotipo.
- [references/component-patterns.md](references/component-patterns.md) — regras de uso de cada componente e de
  preservação funcional; problemas comuns ao modernizar.
- [references/accessibility-checklist.md](references/accessibility-checklist.md) — WCAG 2.1 AA.
- [references/validation-checklist.md](references/validation-checklist.md) — validação técnica e formato de entrega.
- [assets/painel/fusopar-ui.css](assets/painel/fusopar-ui.css) e [assets/painel/fusopar-tema.js](assets/painel/fusopar-tema.js)
  — implementação em uso (cópia do Painel de Logística, 10/2026).
- [assets/BiLogo.tsx](assets/BiLogo.tsx) — logotipo oficial FUSOPAR Intelligence.
- Documentos originais (VM `172.17.2.158`, `/home/n8n/kanban/layout_novo/`): `padrao-design-paineis-fusopar*.html`
  (com exemplos ao vivo nos 3 temas) e `Fusopar_Guia_Interface_v2_3*.docx`. Kit de gráficos: `/home/n8n/kits/graficos-blocos/`.

## Depois de implementar

Rodar a validação de [references/validation-checklist.md](references/validation-checklist.md) — build/parse, console
sem erro, **três temas**, 820 e 390 px sem rolagem lateral, teclado, modais, tabelas, modo TV quando houver, nenhuma
regressão funcional — e reportar de forma objetiva, dizendo também o que não foi possível validar.
