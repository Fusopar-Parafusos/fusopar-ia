# Inventário dos e-mails de aviso — retrato de 09/11/2026

Retrato de 09/11/2026; conferir antes de usar (fluxos e sistemas mudam). Levantamento só leitura do N8N da VM, das pastas de projeto da VM e da busca de código no GitHub. Sem endereços nem IDs. "Fora" = vai para cliente ou fornecedor e não entra no padrão.

Não medido: volume diário (o N8N apaga o histórico de execuções) e o remetente real de cada sistema (fica no `.env` de produção).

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
