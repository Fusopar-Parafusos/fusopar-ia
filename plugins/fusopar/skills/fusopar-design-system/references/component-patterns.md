# Padrões de componente e regras de preservação funcional

CSS e medidas de cada componente: [fusopar-design-system.md §7](fusopar-design-system.md#7-componentes). Este arquivo
cobre as regras de uso e comportamento.

## Tabelas (componente prioritário)

- **Zebrada nos três temas**, hover um degrau acima, cabeçalho em Carlito Bold 13 px **sem caixa alta**.
- **A linha inteira abre o detalhe** (`<tr data-abrir="…" tabindex="0">`, Enter também abre). Caixa de seleção, menu
  "⋯", links e botões dentro da linha fazem a própria ação; seleção de texto não abre.
- Prever: carregando (esqueleto), vazio (frase + ação), erro, ordenação, filtros perto da tabela, busca, paginação
  (até ~50 por página) ou rolagem, seleção de linha quando fizer sentido, ações por linha ("⋯"), cabeçalho sticky em
  listas longas, rolagem horizontal **dentro do card**.
- Número/código do documento na 1ª coluna em `--link` bold; números alinhados (`tabular-nums`).
- Situação em **selo** (ponto + texto) ou **fluxo de bolinhas** com dica.

## Cards e KPIs

KPIs (`.kpi`): rótulo pequeno em caixa alta, número em Poppins Bold 28 px, uma linha de apoio. Cards (`.widget`)
agrupam conteúdo (filtros + tabela, gráfico). Nunca um card por registro de lista operacional. Hover só em card
clicável (e aí o card inteiro é o alvo).

## Formulários (Guia §4.5)

Rótulo sempre visível acima do campo (placeholder nunca substitui o rótulo); obrigatório com `*`; foco com borda
`--a` + halo ciano; erro em `--err` logo abaixo do campo com o que fazer; somente leitura em `--fill` com o motivo;
grid responsivo; ação principal à direita. Criação rápida em painel lateral de 440 px; edição complexa em tela própria.

**Ao modernizar um formulário existente, preservar sempre:** nomes de campos, validações, bindings, integrações, IDs
usados por scripts/testes, event handlers e o payload enviado à API.

## Botões

| Papel | Classe | Regra |
|---|---|---|
| Principal | `.btn.btn-principal` | **Uma por tela** — criar, liberar, confirmar. Cor `--destaque` (azul no Claro/Fusopar, laranja no Escuro). |
| Secundário | `.btn` | Fundo `--controle-bg` + borda `--field`; nunca texto solto sem cara de botão. |
| Só ícone | `.btn.btn-ico-q` | 36 × 36, `aria-label` + `title`. |
| Destrutivo | vermelho (`--err`) | Só dentro do diálogo de confirmação; preferir **desativar** a excluir. |

O botão abraça o conteúdo (padding `6px 12px`, sem largura fixa, `nowrap`). Contador dentro do botão com `.contador`.

## Abas

Texto; ativa em `--heading` bold com sublinhado ciano de 2 px; linha de base. Nunca pílulas coloridas. Contagem entre
parênteses ("Itens (12)").

## Ícones

Uma biblioteca por projeto, traço consistente (SVG de linha, `stroke="currentColor"`, 16–18 px; Lucide quando o
projeto não tiver uma). Ícones fixos do seletor de tema: sol (Claro), lua (Escuro), hexágono (Fusopar). Nunca emoji
como ícone.

## Toasts

Nunca `alert()` — usar `fusoToast(texto, tipo)` (ou o toast já existente no projeto, estilizado com os tokens).
Canto inferior direito, card com ícone na cor funcional, `aria-live="polite"`. Mensagem diz o que aconteceu e, se
falhou, o que fazer.

## Modais e diálogos

Confirmação: 480 px, raio 16, título = ação, texto = consequência, ações à direita (destrutiva em vermelho, cancelar
secundário). Requisitos: `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, foco preso, Esc fecha, foco volta ao
elemento de origem, fundo sem rolar. **Fechar pelo overlay só se o clique começou nele** (arrastar uma seleção de
texto para fora não pode fechar) e, com algo digitado, pedir confirmação antes de descartar. Mensagens de erro de
validação **dentro** do modal (um toast fica atrás dele).

## Estados obrigatórios

Todo componente com dado assíncrono prevê: carregando (esqueleto ou indicador compacto), erro (com ação de tentar de
novo), vazio, carregado, sem permissão e sessão expirada. Nada de tela em branco. Indicador "atualizado hh:mm" com
estado de erro quando a fonte (ex.: D365) não responde.

## Preservação funcional (ao redesenhar qualquer tela)

Nunca, ao redesenhar: remover regras de negócio; alterar endpoints ou payloads; renomear campos ou **ids usados por
JS** (ex.: `refreshBtn`, `live`, `lastUpd`, `.top-actions` — scripts compartilhados procuram por eles); remover
filtros, ações ou permissões; quebrar atalhos; mexer em autenticação sem necessidade; apagar código não compreendido.
Em migração, prefira a **ponte de variáveis** (tokens antigos → novos) e carregar o `fusopar-ui.css` depois do CSS da
página a reescrever cada regra.

## Problemas comuns a corrigir ao modernizar uma tela

Banner alto com degradê; título longe das ações; várias ações principais; botões como texto solto; abas em pílula
colorida; tabela sem zebra ou só o número clicável; cor direta no código (quebra nos outros temas); `body.light-mode`
em vez da classe no `<html>`; página rolando para o lado por tabela larga; cards enormes no lugar da tabela;
Recentes/Fixados; falta de estado vazio/carregando; tema que pisca ao carregar.
