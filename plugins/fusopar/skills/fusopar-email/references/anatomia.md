# Anatomia do e-mail interno Fusopar

Valores usados por [../assets/email-fusopar.js](../assets/email-fusopar.js) e [../assets/email_fusopar.html.j2](../assets/email_fusopar.html.j2). Mudar um valor aqui é mudar nas duas versões e regerar os exemplos (`python scripts/gerar_exemplos_email.py` no repositório `fusopar-ia`).

## Por que tabela e estilo inline

| Restrição | Motivo |
|---|---|
| Layout só com `<table>` | O Outlook desktop renderiza com o motor do Word, que ignora flexbox, grid, `float` e boa parte do `display` |
| Estilo inline, sem `<style>` | Outlook e Gmail descartam ou reescrevem `<style>` e classes |
| Sem variável CSS (`var(--x)`) | Nenhum cliente de e-mail corporativo garante suporte |
| Degradê como imagem de fundo, com `bgcolor` por baixo | O Outlook novo mostrou o `linear-gradient` numa rodada e o descartou em outra, com o mesmo HTML (testes de 09/11/2026). Por isso o degradê é um PNG de 640×8 na pasta dos selos (`background` + `background-image:url()`). O Outlook clássico não desenha nenhum dos dois e mostra o `bgcolor`. Sem `selosUrl`, fica o `linear-gradient` |
| Sem SVG | O Outlook desktop e o Gmail não exibem SVG; por isso os selos são PNG |
| Imagem por URL pública absoluta | O Outlook na web e no celular buscam a imagem pela internet; caminho interno não abre fora da rede |
| `alt` em toda imagem | O Outlook pode bloquear imagens até a pessoa liberar; o `alt` mantém o cabeçalho legível |
| Largura máxima de 640px, com tabela de 640px em `<!--[if mso]>` | Cabe no painel de leitura do Outlook sem rolagem lateral. O Outlook clássico ignora `max-width`; a tabela condicional, que só ele lê, segura a largura |
| `<meta name="color-scheme" content="light">` | O e-mail é desenhado claro. O Outlook escuro pode inverter as cores, e o modelo continua legível (conferido com o "Vencimentos do varejo"). Teste de 09/11/2026: o Outlook novo e o celular só escurecem o fundo; o Outlook clássico escuro clareia o cabeçalho e o botão (fundo lilás, texto escuro). Continua legível, e o botão do sol no topo da mensagem mostra as cores originais. Não tente "consertar": só VML resolveria, e não vale o peso |
| Tabela do relatório com `overflow-wrap:break-word`; valor da ficha com `word-break:break-word` | Na tabela de várias colunas, `word-break` deixa o celular quebrar data e código no meio ("02/07/20 / 26", visto no Outlook Android). Na ficha, caminho ou texto técnico sem espaço pode quebrar no meio. Código muito longo vai na ficha ou no `detalhe`, não na tabela |
| Botão com o fundo e o `padding` no `<td>` (`bgcolor`), não no `<a>` | O Outlook pode tirar o estilo do link (no teste de 09/11/2026 o botão virou texto solto) e o clássico ignora `padding` em `<a>` |

## Estrutura (de cima para baixo)

1. **Fundo e cartão:** fundo `#F1F3F7`; cartão branco, `max-width:640px`, borda `#E8EBF0` e raio de 14px. Fonte `'Segoe UI', Arial, Helvetica, sans-serif`, texto `#1E1E1C`.
2. **Cabeçalho:** degradê em imagem de fundo, com `bgcolor` de reserva. Duas tabelas "flutuantes":
   - à esquerda (`align="left"`, até 380px): rótulo `Fusopar · <sistema>` (12px, caixa alta) e título (24px, branco);
   - à direita (`align="right"`): os 4 selos, 40×40.
   
   No desktop ficam lado a lado; em tela estreita os selos descem para baixo do título.
3. **Faixa de 4px**, com a cor da variação.
4. **Abertura:** uma frase com o que aconteceu, 15px, dado principal em negrito.
5. **Miolo:** tarefa (só `acao`), seções (tabelas), ficha e detalhe técnico.
6. **Botão:** um só, opcional.
7. **Rodapé:** por que a pessoa recebe, 12px, `#617283`, separado por um fio `#E8EBF0`.

Nenhum texto abaixo de 12px.

## Cores por variação

| | relatorio / aviso | acao | erro |
|---|---|---|---|
| Cabeçalho (`bgcolor` / degradê) | `#202951` / `#202951 → #205EA0 → #1DACC9` | igual | `#5C1512` / `#5C1512 → #B3261E` |
| Rótulo do cabeçalho | `#BFD3EC` | `#BFD3EC` | `#F4C7C3` |
| Faixa | `#1DACC9` | `#E8A317` | `#E5534B` |
| Botão | `#205EA0` | `#205EA0` | `#B3261E` |

**Demais cores:**
- **Tabela:** cabeçalho `#EEF3FA`, rótulos 12px em caixa alta `#617283`, código forte `#202951`.
- **Tom da célula (`tom`):** `critico #B3261E`, `atencao #7F5200`, `ok #1B6E3A`. Sem tom, a linha de baixo fica `#617283`.
- **Caixa "O que você precisa fazer":** fundo `#FFF6E0`, borda `1px solid #F0D08A`, rótulo `#7F5200`.
- **Detalhe técnico:** `Consolas, 'Courier New', monospace`, 12px, fundo `#F6F7F9`. Cada quebra de linha vira `<br>`.

## Selos (ordem fixa: mais recente primeiro)

| Arquivo | `alt` |
|---|---|
| `gptw-industria-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar, Indústria, Brasil 2025 |
| `gptw-rio-grande-do-sul-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar no Rio Grande do Sul, Brasil 2025 |
| `gptw-serra-gaucha-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar na Serra Gaúcha, Brasil 2025 |
| `gptw-varejo-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar, Varejo, Brasil 2025 |

## Escape

`& < > " '` viram `&amp; &lt; &gt; &#34; &#39;`, igual ao autoescape do Jinja, em todo texto de dados (inclusive `link` do botão e `selosUrl`). Não são escapados o `htmlSeguro` (HTML cru, de propósito) e o assunto (texto puro, não HTML).
