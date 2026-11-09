# Padrão de e-mail interno da Fusopar (skill `fusopar-email`) — Desenho

Data: 09/11/2026 · Autor do pedido: Lucas Tochetto (TI) · Base factual: levantamento só leitura feito em 09/11/2026 no N8N da VM (`lnx-n8n`), nas pastas de projeto da mesma VM e na busca de código da organização `suportefusopar` no GitHub.

## 1. Intenção

Sistemas e automações da Fusopar mandam e-mail para avisar quem acompanha um processo: vencimentos, erro de automação, análise manual, relatórios. Hoje cada um monta o e-mail do seu jeito, e quem recebe não reconhece de cara de onde ele veio nem o que precisa fazer. Quem cria uma automação nova reinventa o HTML.

O objetivo é ter um modelo único de e-mail interno, que qualquer sistema ou fluxo do N8N use, e um jeito controlado de passar os e-mails que já existem para esse modelo.

**Por que agora (levantamento de 09/11/2026):**
- **N8N:** 116 workflows; 37 têm envio de e-mail e 22 desses estão ativos, somando cerca de 60 nós de envio. Todos usam o nó do Outlook, com 4 contas remetentes diferentes. Cada fluxo tem um HTML próprio, e alguns mandam texto puro.
- **Código na VM:** cerca de 12 sistemas em produção mandam e-mail, entre eles Painel de Cotações, Demandas de Compras, Portal RH, Hub Financeiro, Engenharia de Aplicação, Guardião NF-e, Painel de Logística e as automações Python do Igor e do Martin.
- **Implementações de envio:** são pelo menos 7 diferentes (`graph_mail.py`, `graph_mailer.py`, `microsoft_graph.py`, `graph-mail.ts`, `email-graph.js`, SMTP e o nó do N8N), cada uma com um visual.
- **O modelo bom já existe:** é o `templates/emails/vencimentos_varejo.html` do Painel de Cotações (repositório `suportefusopar/painel_cotacoes`; Jinja, tabelas, estilo inline, cores do Guia v2), que o Lucas escolheu como padrão. O builder copia a estrutura de lá.
- **A maquete aprovada está no repositório,** em `docs/superpowers/maquetes/2026-11-09-email/`: `variacoes.html` (as 4 variações) e `selos-gptw.html` (opção B, selos no cabeçalho). São fragmentos de HTML; abrir no navegador basta.

**Ficou sem medir:**
- **Volume diário de e-mails.** O N8N apaga o histórico de execuções.
- **Remetente real de cada sistema.** Ele fica no `.env` de produção, que não foi lido.

## 2. Objetivos, não objetivos, antiobjetivos

**Objetivos**
1. Um modelo único de e-mail interno, com 4 variações: relatório em lista, aviso de evento, pedido de ação e erro técnico.
2. O modelo pronto para usar nos três lugares de onde se manda e-mail hoje: Python (Jinja), JavaScript/TypeScript (Node, Next.js) e o nó Code do N8N.
3. Um roteiro para passar um e-mail existente para o padrão. O roteiro mostra antes e depois com os mesmos dados, e a troca só acontece depois da aprovação do Lucas, um e-mail por vez.

**Não objetivos**
- **E-mail para cliente ou fornecedor**, como cotação confirmada/recusada, OC para fornecedor e as respostas do Multi-Agent D365. Esses continuam como estão (decisão do Lucas).
- **O remetente**, que continua livre: cada sistema manda da caixa que já usa (decisão do Lucas).
- **O serviço de envio:** Graph, SMTP e o nó do Outlook ficam como estão. O padrão cobre o HTML e o assunto, não o envio.
- **Regra de negócio:** quem recebe, quando dispara e o que entra na lista não mudam ao trocar o visual. Se a comparação mostrar que falta um dado importante, isso vira sugestão separada.
- **A troca dos e-mails existentes.** Este desenho entrega a skill e o roteiro. Cada troca é um trabalho à parte, um PR ou um fluxo por vez.
- **Uma biblioteca de código importada pelos projetos.** O modelo é copiado da skill para o projeto, como já acontece com o `fusopar-ui.css`.

**Antiobjetivos (fracasso mesmo funcionando)**
- E-mail que quebra ou fica ilegível no Outlook desktop, no modo escuro ou com imagens bloqueadas.
- Trocar o e-mail de um sistema sem o Lucas ter visto a comparação e aprovado.
- Alterar um fluxo publicado do N8N sem pedido explícito na conversa.
- Texto vindo de planilha, D365 ou formulário entrar no HTML sem escape.
- As versões Jinja e JS do modelo divergirem com o tempo.

## 3. Restrições

- **Outlook desktop (motor do Word):** layout em `<table>`, estilo inline e nada de variável CSS, `<style>` com classes, flexbox ou grid. Degradê só como enfeite, com `bgcolor` sólido por baixo. SVG não aparece no Outlook desktop nem no Gmail.
- **Largura máxima de 640 px,** como o modelo de referência.
- **Imagens precisam de endereço público absoluto.** O Outlook na web e no celular busca a imagem pela internet. O Outlook pode bloquear imagens até a pessoa liberar.
- **Regras do repositório `fusopar-ia`** (CLAUDE.md e testes):
  - Toda skill nova entra em `SKILLS_NOVAS` (`tests/test_skills_novas.py`).
  - Os arquivos da skill não podem conter e-mail, IPv4, GUID nem URL fora de `HOSTS_PERMITIDOS`.
  - A `description` tem no máximo 300 caracteres.
  - Uma skill nova sobe a versão no `plugin.json` e ganha entrada no `CHANGELOG.md`.
  - Português do Brasil e fim de linha LF.
- **CI:** Python 3.12 e Node 22 já estão no `ci.yml`.

## 4. Desenho

### 4.1 Skill nova `fusopar-email` (decisão minha)

A skill fica separada da `fusopar-design-system`. Aquela trabalha com tokens CSS, classes e três temas, e nada disso funciona em e-mail. Juntar as duas faria as regras se contradizerem. As duas compartilham só a paleta do Guia v2 e o nome dos sistemas.

Proposta de `description`, dentro do limite de 300 caracteres:

> E-mail de aviso interno no padrão Fusopar (relatório, aviso, pedido de ação, erro de automação): criar em sistema ou fluxo N8N, ou passar um e-mail antigo para o padrão com comparação antes × depois. Só e-mail para a equipe; não é para cliente nem fornecedor.

### 4.2 Anatomia do e-mail

A anatomia é a do `vencimentos_varejo.html`, com o acréscimo dos selos.

| Parte | Regra |
|---|---|
| Fundo | `#F1F3F7`; cartão branco com no máximo 640 px, borda `#E8EBF0` e raio 14 px |
| Cabeçalho | Degradê `#202951 → #205EA0 → #1DACC9`, com `bgcolor="#202951"` de reserva. À esquerda: rótulo `Fusopar · <Sistema>` (12 px, caixa alta, `#BFD3EC`) e título (24 px, branco, curto). À direita: os 4 selos GPTW 2025 lado a lado (decisão do Lucas, 09/11/2026), detalhados em 4.5 |
| Faixa de 4 px | `#1DACC9` no relatório e no aviso; âmbar `#E8A317` no pedido de ação; `#E5534B` no erro |
| Abertura | Uma frase com o que aconteceu, com a data e o dado principal em negrito. Até 15 px, `#1E1E1C` |
| Miolo | Depende da variação (4.3) |
| Botão | Um só, opcional, com o texto "Abrir <coisa> no <sistema>". Fundo `#205EA0` (`#B3261E` no erro), texto branco. Sai quando não houver link |
| Rodapé | Por que a pessoa recebe e com que frequência. 12 px, `#617283`, separado por um fio `#E8EBF0` |
| Esquema de cor | `<meta name="color-scheme" content="light">`, como na referência. Se o Outlook escuro inverter as cores, o e-mail precisa continuar legível (já verificado com a referência, no print do Lucas) |
| Texto | `'Segoe UI', Arial, Helvetica, sans-serif`; nada abaixo de 12 px |

### 4.3 As 4 variações

São as mesmas mostradas ao Lucas na maquete de 09/11/2026.

| Variação | Quando usar | Miolo |
|---|---|---|
| **Relatório em lista** | Periódico, com uma ou mais linhas (vencimentos, giro, faturamento, Treinamentos NR) | Tabela com cabeçalho `#EEF3FA`, rótulos 12 px em caixa alta `#617283`, código em negrito `#202951` com a descrição embaixo e situação colorida (`#B3261E` vencido/atrasado, `#7F5200` atenção, `#1B6E3A` ok). Mais de um grupo, como "vencidos" e "vencem em 30 dias", vira um título de seção acima de cada tabela |
| **Aviso de evento** | Algo aconteceu e não exige ação (crédito aprovado, demanda encerrada, desligamento) | Ficha com pares rótulo/valor numa tabela de 2 colunas. A abertura termina com "Nada a fazer." quando for o caso |
| **Pedido de ação** | Alguém precisa fazer algo (análise manual, ajustar LP 11) | Caixa "O que você precisa fazer", com fundo `#FFF6E0`, borda de 1 px `#F0D08A`, o que fazer e até quando. Embaixo, a ficha com os dados |
| **Erro técnico** | Para quem cuida da automação | Cabeçalho `#5C1512 → #B3261E`, título "A automação falhou", ficha (quando, passo que falhou, tenta de novo?, itens afetados) e o detalhe técnico em fonte monoespaçada sobre `#F6F7F9`. O botão abre a execução ou o log |

### 4.4 Assunto (decisão minha)

- Relatório e aviso: `[Sistema] O que aconteceu — dado principal`. Exemplo: `[Giro Kanban] 4 itens sem giro há mais de 90 dias — 09/11/2026`.
- Pedido de ação: `[Sistema] Ação necessária: o quê — sobre quem`.
- Erro: `[Erro] Sistema — o que falhou (dd/mm hh:mm)`.
- Sem emoji no assunto. Quando há item crítico, como vencido, a urgência aparece nas palavras ("3 vencidos"), não em 🔴.

### 4.5 Selos GPTW

- Os arquivos de origem são os mesmos da `fusopar-login` (`assets/img/gptw-*-2025.*`). Três deles são SVG.
- Gerar PNG com o dobro da resolução de exibição (cerca de 80 px de largura, exibidos com 40 px) e guardar em `fusopar-email/assets/selos/`.
- No e-mail, as imagens vêm de **um endereço público fixo**, usado por todos os e-mails. O endereço não fica escrito na skill. Fica numa configuração do projeto (`FUSO_EMAIL_SELOS_URL` ou equivalente), com valor documentado no README do projeto. Assim o teste de hosts permitidos não precisa mudar. A hospedagem está na seção 7.
- Os HTML de `assets/exemplos/` usam um marcador no lugar do endereço (`{{SELOS_URL}}`). O teste de envio (seção 5) substitui o marcador pelo endereço real.
- Cada selo leva `alt` com o texto do selo, como na tela de login. Com imagens bloqueadas, o cabeçalho continua legível.
- Ordem: do mais recente para o mais antigo, a mesma da `fusopar-login`. Selo novo significa trocar os PNG e uma linha no modelo, e subir a versão da skill.
- Em tela estreita, como o Outlook no celular, os selos podem quebrar para uma segunda linha abaixo do título. Não podem encolher abaixo de 32 px.

### 4.6 Implementações (decisão minha)

São duas fontes, com a mesma saída:

- `assets/email_fusopar.html.j2`: macro Jinja para projetos Python. Recebe `sistema`, `titulo`, `variacao`, `abertura`, os blocos do miolo, `botao` (texto e link), `rodape` e a URL dos selos.
- `assets/email-fusopar.js`: função `montarEmail(dados)` que devolve `{ assunto, html }`. JavaScript puro, sem dependência e sem `import`, para colar no nó Code do N8N (com `return [{ json: montarEmail(...) }]`) e importar em Node e Next.js (com tipos por JSDoc).
- **Escape:** as duas escapam todo texto vindo de dados. A Jinja usa autoescape ligado; a JS usa uma função `esc()` própria. HTML cru só entra por um campo explicitamente marcado (`htmlSeguro`).
- **Teste de igualdade:** um teste no repositório monta as 4 variações com os mesmos dados de exemplo nas duas fontes e compara o HTML depois de normalizar os espaços. Os dados de exemplo ficam em `tests/` e não têm e-mail real. A Jinja2 entra em `requirements-ci.txt`. O teste chama `node` e é pulado com aviso se o Node não estiver no PATH; na CI ele existe.
- **Varredura de endereços:** o teste de skill nova (`tests/test_skills_novas.py`) hoje só olha `.md`. Ele passa a olhar também `.html`, `.j2` e `.js` da skill, para um endereço colado no modelo não escapar.
- **CI:** no `ci.yml`, o `setup-node` passa para antes do `pytest`, para o teste de igualdade rodar com o Node 22.
- **Envio:** a skill não traz código de envio. Ela aponta o módulo de envio que cada projeto já tem e, para os novos, o padrão Graph do Painel de Cotações (`graph_mail.py`), apenas como referência de leitura.

### 4.7 Roteiro de troca de um e-mail existente

O roteiro fica no `SKILL.md`, como passos que o Claude segue:

1. **Achar o e-mail atual:** o nó ou função que monta o HTML, o assunto e os dados que entram.
2. **Montar o "antes":** gerar o HTML atual com dados de um envio real, ou o mais próximo disso, sem disparar e-mail.
3. **Montar o "depois":** gerar o mesmo e-mail no padrão novo, **com os mesmos dados**, e escolher a variação.
4. **Página de comparação:** antes e depois lado a lado numa página local (artefato ou arquivo da sessão), com uma lista curta do que muda: assunto, informação que entrou ou saiu e texto reescrito. Regra de negócio não muda. Uma diferença de conteúdo vira sugestão separada.
5. **Esperar a decisão do Lucas:** aprovar, pedir ajuste ou manter o antigo.
6. **Só depois de aprovado:**
   - **Código:** branch `feat/` ou `fix/` e PR no fluxo do projeto.
   - **N8N:** entregar o código do nó Code (ou o JSON do nó) para o Lucas colar ou importar. Não alterar fluxo publicado pela API sem pedido explícito.
7. **Teste de envio:** um e-mail de teste para a caixa de quem pediu antes de ligar para os destinatários reais, quando o sistema permitir. Se não permitir, o resultado diz isso.

**A fila dos e-mails a trocar** fica num issue do repositório `fusopar-ia`, com uma caixa por e-mail do inventário. O Lucas marca cada um como trocado ou mantido. Assim a skill não precisa de versão nova a cada troca (decisão minha). O inventário de 09/11/2026 vai para `references/inventario-2026-11-09.md`, só com o nome do sistema ou fluxo, o tipo de e-mail e o mecanismo de envio. Ele não leva endereços nem IDs.

### 4.8 Estrutura da skill

```
plugins/fusopar/skills/fusopar-email/
  SKILL.md                       quando usar, regras, variações, assunto, roteiro de troca
  references/
    anatomia.md                  medidas e cores de 4.2–4.5, com o porquê de cada restrição do Outlook
    inventario-2026-11-09.md     retrato do levantamento (sem e-mails/IDs)
  assets/
    email_fusopar.html.j2        fonte Jinja
    email-fusopar.js             fonte JS (N8N + Node/Next)
    exemplos/                    as 4 variações renderizadas (HTML estático) para abrir no navegador
    selos/                       PNG dos 4 selos GPTW 2025
```

A skill entra em `SKILLS_NOVAS`. O `plugin.json` sobe de versão, o `CHANGELOG.md` ganha uma entrada, e a frase de descrição do plugin, no `plugin.json` e no `marketplace.json`, passa a citar e-mail.

## 5. Como saber que funcionou

- `pytest -q tests` passa, incluindo o teste de igualdade Jinja × JS e as regras de skill nova (sem e-mail, IP ou URL proibida e `description` com até 300 caracteres).
- `claude plugin validate .` e `claude plugin validate plugins/fusopar` passam.
- As 4 variações em `assets/exemplos/` são enviadas como teste para a caixa do Lucas e conferidas em:
  - Outlook desktop, claro e escuro;
  - Outlook na web;
  - Outlook no celular;
  - com imagens bloqueadas.
  
  O resultado de cada um vai no PR, com print. O que não puder ser conferido é dito como não conferido.
- **Como o teste é enviado (decisão minha):**
  - O builder entrega o JSON de um fluxo de teste do N8N: gatilho manual, um nó Code com as 4 variações já montadas e o nó do Outlook enviando para a caixa de quem rodar.
  - O Lucas importa o fluxo, roda uma vez e desativa. Ninguém cria nem altera fluxo pela API.
  - Assim o HTML chega intacto, sem passar pelo editor do Outlook (colar no Outlook desktop reescreve o HTML).
  - O JSON não fica no repositório, porque leva o endereço da caixa. Os prints vêm do Lucas.
- **O piloto não faz parte da fase 1.** A fase 1 termina no PR da skill. O piloto (fase 2) é o fluxo "Alertas Treinamentos NR - Todas as Filiais" passando pelo roteiro de 4.7 até a comparação aprovada:
  - o HTML atual vem da leitura do fluxo pela API do N8N, ou do JSON exportado pelo Lucas;
  - os dados vêm de uma execução manual dos nós de leitura, sem o nó de envio.

## 6. Decisões do Lucas (09/11/2026)

- O padrão vale **só para e-mails internos**. Os de cliente e fornecedor ficam fora.
- **O remetente é livre.**
- **Os e-mails antigos também passam para o padrão,** mas cada um só depois da comparação antes × depois e da aprovação dele.
- **O modelo de referência é o "Vencimentos do varejo"** do Painel de Cotações, não o e-mail de Treinamentos NR.
- **Os selos GPTW ficam no cabeçalho, à direita do título,** e não no rodapé (sugestão de um colega).

## 7. Hospedagem dos selos

Nada em aberto. A hospedagem dos selos ficou resolvida em 09/11/2026:
- O site institucional foi descartado pelo Lucas.
- **Os selos ficam na VM `lnx-n8n`, servidos pelo `intelligence.fusopar.com.br`.** O domínio é público: abre de fora da rede, conferido com um acesso externo em 09/11/2026. Hoje ele já serve os selos da tela de login do Painel de Cotações em `/comercial/static/img/login/`.
- **Não usar o caminho do Painel de Cotações (decisão minha).** Se aquele painel mudar de prefixo ou cair, os e-mails de todos os sistemas perdem os selos.
- No lugar dele, um caminho próprio e só de arquivos estáticos, `/email/`: um `location /email/` no `intelligence.fusopar.com.br.conf` com `alias` para uma pasta da VM que contém só os PNG de `fusopar-email/assets/selos/`. O endereço final fica `https://intelligence.fusopar.com.br/email/selos/<arquivo>.png`.
- **Isso é mudança de produção (nginx).** Entra no plano como tarefa separada, executada só com pedido explícito do Lucas na hora. O builder deixa o trecho do nginx e o comando de cópia prontos. Antes disso, o teste de envio confere tudo menos os selos. O caminho do Painel de Cotações não serve para isso: 3 dos 4 selos lá são SVG, com outros nomes.

## 8. Deixado para o builder

- Nome exato dos parâmetros das funções e da variável de configuração da URL dos selos.
- Como gerar os PNG a partir dos SVG (ferramenta e script). O resultado entra no repositório; o script só se for curto.
- Texto do `SKILL.md` e de `references/anatomia.md`, seguindo este desenho.
- Formato do teste de igualdade: subprocesso `node` chamado pelo pytest, ou teste em Node chamado pela CI.

## 9. Fases

1. **Skill `fusopar-email`:** modelo, duas fontes, exemplos, selos, teste de igualdade e roteiro. Um PR neste repositório.
2. **Piloto:** Treinamentos NR pelo roteiro, até a aprovação.
3. **Fila:** os demais e-mails internos do inventário, um por vez, cada um no seu repositório ou fluxo.

## Apêndice — Inventário de 09/11/2026

Esta é a base do `references/inventario-2026-11-09.md` e do issue da fila. Mostra só o nome, o tipo e o mecanismo, sem endereços. "Fora" quer dizer que o e-mail vai para cliente ou fornecedor e não entra no padrão.

**N8N, fluxos ativos (22)**, todos pelo nó do Outlook:

| Fluxo | Tipo |
|---|---|
| Alarme: conversa parada na Triagem | aviso (texto puro) |
| Alertas Treinamentos NR - Todas as Filiais | relatório — **piloto** |
| Analise dos Itens Criticos | pedido de ação (12 nós, um por comprador) |
| Aprovação Cotação D365 | **fora** (cliente) |
| Cadastro Item Externo Cliente | aviso |
| Clientes D365 → FUSSumPayment | relatório |
| Conferência de Crédito do Serasa | aviso + pedido de ação (6 variações) |
| Contrato Gestores | pedido de ação |
| D365 F&O - Multi-Agent | erro para a equipe + **fora** (cliente) |
| Email Kanban | aviso |
| Envia Emaills: alteração de prazo e itens urgentes galvanozinco | relatório |
| Error Workflow - Notificação Geral | erro (texto puro) |
| Excel de SalesAgreementLines para Azure | erro |
| FusoBotapp - TEAMS | aviso |
| Giro kanban | relatório |
| OTs Varejo | erro |
| Planilha Cadastro Itens - Envia E-mail | relatório |
| Reanálise de crédito Serasa | aviso + pedido de ação (5 variações) |
| Relatório Clientes | relatório |
| Relatório Faturamento Mês Vendedores Externos | relatório |
| Relatórios Orçamentos | relatório (3 destinos) |
| Remover STOP - Itens com Preço | relatório + erro (texto puro) |

Os 15 fluxos inativos com envio ficam fora da fila até serem religados.

**Código na VM (produção):**

| Sistema | Mecanismo | E-mails internos |
|---|---|---|
| Painel de Cotações | Graph (Python, Jinja) | vencimentos do varejo (referência), OT P1, CT varejo, OV da NEX, falha de deploy |
| Demandas de Compras | Graph (Python) | demandas, LP 11, preços a cadastrar, relatórios mensais |
| Portal RH | Graph (TS) | desligamento, checklists, avaliação de experiência, certificados |
| Hub Financeiro | Graph (Python) | Serasa |
| Engenharia de Aplicação | Graph (TS) | relatório de IA |
| Guardião NF-e / Captura-XML | Python | avisos de nota |
| Painel de Logística | Graph (JS) | correção de OT |
| Automação Python — Desenhos OC | Graph | falhas da automação (o envio de OC ao fornecedor fica **fora**) |
| Automação Python — Coloca Stop | Graph | relatório |
| Automação Python — Cadastro | SMTP | relatório |
| Automação Python — Relatórios de faturamento (Martin) | Graph | relatório |
| Automação Python — Relatório Faturamento (Igor) | não identificado | a conferir |
