# Quem já resolveu o quê

Caminhos relativos à raiz do repositório de cada projeto. Abra o arquivo antes de escrever o seu: copie o comportamento (retry, paginação, releitura), não necessariamente o código. Números de linha mudam; procure pelo nome da função.

## Base: token e cliente

| Capacidade | Projeto | Arquivo | Observação |
|---|---|---|---|
| Token client credentials v2 com cache por resource | site_faturamento (idêntico nos outros 4 sites) | `backend/app/d365/auth.py` | `async`, renova 60 s antes |
| Token client credentials com lock e um cache por ambiente | painel-cotacoes | `d365/auth.py` | síncrono |
| Token app-only via MSAL | Painel-Qualidade | `app/services/dynamics/client.py` (`_acquire_access_token`, `token_app_only`) | MSAL cuida do cache |
| Token delegado do usuário para gravar | Painel-Qualidade | `app/auth/token_do_inspetor.py`, `app/static/js/token-dynamics.js`, `app/templates_env.py` (`dynamics_escopo`) | servidor confere conta = sessão |
| Cliente OData assíncrono com retry de throttling e paginação | site_faturamento (cópia nos sites) | `backend/app/d365/client.py` | teto de 500 páginas |
| Cliente OData com `delete` e `$batch` (DELETE via batch) | engenharia_produto | `backend/app/d365/client.py` | `delete_via_batch` |
| Cliente OData síncrono: semáforo de concorrência, 429 com `Retry-After`, `cross-company`, teto de URL | painel-cotacoes | `d365/odata.py` (início do arquivo, `_get`, `_conferir_tamanho_da_consulta`) | mais completo para leitura |
| Cliente OData com tenacity, `$batch` com sub-resposta, mapa de erros | Painel-Qualidade | `app/services/dynamics/client.py`, `app/services/dynamics/errors.py`; teste `tests/test_batch_429.py` | só 429 no `$batch` |
| Cliente Node com trava de ambiente | painel_logistica | `tools/d365.js` | lista de hosts permitidos |
| Filtro de enum qualificado | Painel-Qualidade | `app/utils/odata_filter.py` (`odata_enum_eq`) | |
| Paginação por `nextLink` até o fim | Painel-Qualidade | `app/services/dynamics/estoque_contencao.py` (`_todas_as_paginas`) | sem `$top` |

## Leitura por assunto

| Capacidade | Projeto | Arquivo | Observação |
|---|---|---|---|
| Saldo/on-hand por placa | painel-demandas-compras | `backend/app/d365.py` (seção de saldo) | também Painel-Qualidade `app/services/dynamics/estoque_contencao.py` |
| OQ, linhas de resultado, opções qualitativas | Painel-Qualidade | `app/services/dynamics/quality_orders_service.py`, `app/services/dynamics/mappers.py`, `app/models/dynamics_dto.py` | |
| Consumo da OP e lote de kit | Painel-Qualidade | `app/services/dynamics/ordens_de_producao.py`, `app/services/copia_de_kit.py` | cadeia CDS para kits |
| NF-e / `FUSFiscalDocumentInfos` (NF-e, NFS-e, NFC-e, saída) | guardiao-nfe | `app/d365_client.py` | |
| Impostos por documento | site_controladoria | `.../ir_fornecedor.py` (caminho completo a confirmar) | |
| Matriz fiscal de cotação | painel-cotacoes | `d365/odata.py` (matriz CFOP/impostos) | |
| Preço LP 11 vigente | painel-demandas-compras | `backend/app/d365.py` (`obter_preco_lp11`); `CLAUDE.md` | |
| Devoluções, títulos em aberto, bloqueios (leitura) | site_hubfinanceiro | `financeiro/devolucoes_d365.py`, `financeiro/bloqueios_titulos.py`, `financeiro/bloqueios_d365.py` | |
| Trabalhador por e-mail/nome | painel-cotacoes; guardiao-nfe; Painel-Qualidade | `d365/odata.py`; `app/d365_client.py` | `Workers`/`EssWorkers` |

## Gravação

| Capacidade | Projeto | Arquivo | Observação |
|---|---|---|---|
| Criar cotação (cabeçalho + linhas, V2, textos de NF, cancelamento) | painel-cotacoes | `d365/odata.py` (cotação) | |
| Criar cotação com `$batch` atômico e fallback | kanban | `backend/app/d365.py` | também "cotação órfã" |
| Cotação com item genérico e `LineAmount` | painel-demandas-compras | `backend/app/d365.py`; `CLAUDE.md` | |
| Confirmar cotação e conferir a OV | painel-cotacoes | `d365/odata.py` (confirmação) | OV não tem criação direta |
| Confirmar/reservar/liberar para depósito/cancelar OV (`FUSSalesTableActions`) | painel-cotacoes | `d365/odata.py`; `config.py` (ambientes de cada action) | |
| OT planejada em lote | painel-cotacoes (varejo, produção); painel_logistica (dev) | `d365/odata.py`; `tools/ots-auto.js` | |
| OP via plano mestre e reconciliação | painel-demandas-compras | `backend/app/d365.py` (plano mestre, `reconciliar_planos`); `CLAUDE.md` | |
| Reserva de OT por PATCH | painel-demandas-compras | `backend/app/d365.py` | |
| Ondas (criar, liberar, monitorar) | painel_logistica | `tools/liberar-ondas.ps1`, `tools/mcp-d365.ps1`; `MANUTENCAO.md` §58 | |
| Recibo de NF-e de entrada | guardiao-nfe | `app/d365_client.py` (recibo) | |
| Cadastro de itens, BOM, rotas, conversões | engenharia_produto | `backend/app/services/registrar.py` | idempotente por passo |
| Diário CIELO / "800" | site_hubfinanceiro | `backend/app/financeiro/cartoes/lancamento.py`, `diario_erros.py` | OData + formulário |
| Liberar bloqueio de crédito, reanalisar, alterar limite | site_hubfinanceiro | `financeiro/bloqueios_liberar.py`, `financeiro/alteracao_limite.py`, `financeiro/inatividade_lote.py` | |
| Linhas de resultado da OQ (`$batch`, ETag, ordem do changeset, mensagens de Infolog) | Painel-Qualidade | `app/services/dynamics/quality_orders_service.py` (`save_result_lines`) | |
| PATCH com token do usuário (vencimento do lote) | Painel-Qualidade | `app/services/vencimento_do_lote.py`; `client.patch_como_usuario` | |
| Actions de status da OQ (parceiro) | Painel-Qualidade | `app/services/status_da_oq.py` | flag desligada |
| DMF (importação em lote) | site_faturamento; engenharia_produto (cópia) | `backend/app/d365/dmf_client.py`, `backend/app/d365/qualidade.py` | status terminais a confirmar |
| Cliente do `/mcp` (formulário) | site_hubfinanceiro (cópia em site_automacoes) | `backend/app/d365/mcp.py` | sessão por sequência |
| Troca de status de estoque pela tela via `/mcp`, com salvaguardas | Painel-Qualidade | `app/services/dynamics/mcp_d365.py`, `app/services/status_automatico.py` | provado no sandbox |

## Réplica

| Capacidade | Projeto | Arquivo | Observação |
|---|---|---|---|
| Carga, retenção, monitor de sincronização | dashbord-Azure_Lake | `CLAUDE.md`, `api.py` | dono da carga |
| Conferir tabela da réplica contra o OData | dashbord-Azure_Lake | `.claude/skills/revisar-entidade/SKILL.md` | |
| Regras de SQL na réplica (zeros, site, frescor) | queries-michael | `queries-vba.txt`, `CLAUDE.md` | |
| Leitura da réplica num app (conexão, autoria, plano de teste, busca, lote base) | Painel-Qualidade | `app/services/bi.py`, `app/services/replica_autoria.py`, `app/services/test_plan.py`, `app/services/replica_search.py`, `app/services/lote_base.py` | |
