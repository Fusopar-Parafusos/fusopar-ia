# Limites do OData deste ambiente

Raiz: `<resource>/data`; empresa `001` em produção e no sandbox (Painel-Qualidade). Teste qualquer viabilidade **pelo cliente que a aplicação usa**; o MCP do Claude usa outra API e aceita coisas que o OData recusa (Painel-Qualidade, 2026-09-15).

## Filtros de texto

| Construção | Resultado | Procedência |
|---|---|---|
| `contains()`, `startswith()`, `endswith()`, `tolower()` | 400 "The type 'System.String' for the query operator is not Queryable!" (tradutor LINQ→AX; não há configuração que habilite) | Painel-Qualidade, 2026-09-04/15; painel-demandas-compras; site_hubfinanceiro; painel_logistica; painel-cotacoes; guardiao-nfe; EssWorkers `tolower()` em 2026-11-05 |
| Intervalo em texto (`ge 'QG2' and lt 'QG3'`) | 400 "not supported" | Painel-Qualidade, 2026-09-04 |
| Curinga no `eq`: `campo eq '*texto*'`, `ItemNumber eq 'SZ.*'` | funcionou em CustomersV3 (`OrganizationName`, 3,5 s), MasterPlanningHeaders (`PurchId`) e itens | painel_logistica, 2026-10-15; guardiao-nfe; engenharia_produto. Não testado no Painel-Qualidade (ver em-aberto) |
| `eq` em localização | case-insensitive (`eq 'NC01'` traz `nc01`) | Painel-Qualidade, 2026-10-06 |
| `eq` em EssWorkers por e-mail | compara sem caixa | painel-cotacoes/guardiao-nfe, 2026-11-05 |
| Campo memo (`Cancel ne null` em FUSFiscalDocumentInfos) | 400 NullReferenceException | guardiao-nfe |
| Filtro por `RecId` / `dataAreaId` | `SalesOrderHeadersV2` pede RecId (400); algumas entidades recusam filtro por `dataAreaId` (400) | dashbord-Azure_Lake; painel_logistica |

Sem filtro de texto parcial no servidor, os projetos usam: `eq` em lotes de `or`; pós-filtro em Python; ou a réplica com `ILIKE` (Painel-Qualidade, `replica_search.py`). Busca por nome de pessoa: traduzir nome → códigos no próprio banco ("silva" casa 79 pessoas) (painel-cotacoes).

## Enum

- Comparar com string dá 400 "A binary operator with incompatible types" (`NoYes`, `SalesType`, `PurchStatus`, `WHSWorkStatus`, `FiscalDocDirection_BR`, `InventTestOrderStatus`...).
- Forma certa: `QualityOrderStatus eq Microsoft.Dynamics.DataEntities.InventTestOrderStatus'Open'`; `Direction eq Microsoft.Dynamics.DataEntities.FiscalDocDirection_BR'Incoming'` (Painel-Qualidade; guardiao-nfe, 2026-10-26). Helper: `app/utils/odata_filter.py` (`odata_enum_eq`) no Painel-Qualidade.
- Armadilha: em coluna acessória o 400 é engolido e a coluna fica vazia em silêncio (painel-cotacoes).

## Intervalos, `or` e tamanho da URL

- Não há operador `in`: `campo eq 'a' or campo eq 'b'` (site_hubfinanceiro).
- **Teto da query string ~2048 caracteres (IIS).** Passou: 404 de **corpo vazio**, igual a ambiente fora do ar. 40 cláusulas `eq ... or` passaram (1.710 caracteres), 45 deram 404 (1.900). Medir antes de enviar e avisar em 90% (painel-cotacoes, 2026-08-11 e 2026-08-31).
- **"Uri scheme is too long" (400):** data **depois** de cadeia longa de `or` (acima de ~1000 caracteres o `:` de `12:00:00Z` é lido como esquema). Com a data no começo do filtro, 100 chaves passam (site_hubfinanceiro, 2026-11-03, sandbox e produção).
- **Custo do `or`**: num campo indexado, 25 números = 2,3 s; `or` entre campos diferentes = 167 s. Um `or` único de 20 termos levou 106 s; lotes de 5 em sequência ~0,1 s por lote extra (Painel-Qualidade, 2026-09-04 e 2026-09-09). Regra dele: até 5 valores por consulta em campo não único, 50 em campo único.
- Tamanhos de lote em uso: 5 (Painel-Qualidade), 10 (site_hubfinanceiro limites/bloqueios), 15 (painel-demandas-compras, kanban), 20 (painel-cotacoes totais, guardiao-nfe XML), 35 (painel-cotacoes), 40 (dashbord-Azure_Lake, guardiao-nfe chaves, site_hubfinanceiro devoluções). Não há número único: ver em-aberto.
- Intervalo em data e número funciona, com custo muito diferente por campo: `InventoryQuantity ge/le` 0,6 s; `ValidatedDateTime ge/le` 52 s (Painel-Qualidade, 2026-09-04).
- Filtro com item reduz muito o custo: `PurchaseOrderLinesV2` sem item 21 s, com item 0,2-0,5 s (painel-cotacoes, 2026-09-10).
- Consulta de saldo em blocos de `wMSLocationId` varre o saldo inteiro a cada bloco (custo, não lock) (Painel-Qualidade, 2026-10-21).

## Paginação e ordenação

- O D365 pagina em blocos de 10.000 linhas mesmo sem `$top`; siga `@odata.nextLink` até o fim (site_faturamento; painel-cotacoes; guardiao-nfe, 2026-08-18). Cliente dos sites tem teto de segurança de 500 páginas.
- `$top` explícito: no Painel-Qualidade o D365 deixou de devolver o `nextLink` (2026-10-06); `$top=10000` com `$skip` foi aceito em `FUSFiscalDocumentInfos` (guardiao-nfe). Ver em-aberto.
- Para forçar página pequena em teste: cabeçalho `Prefer: odata.maxpagesize=N` (mesmo conjunto, sem duplicadas) (Painel-Qualidade, 2026-10-06).
- Sem `$orderby` estável a ordem entre páginas não é garantida; ao juntar lotes disjuntos, use chave única de desempate. Bug real: três cotações nas páginas 1 e 2 (painel-cotacoes, 2026-09-17).

## Outros recursos de consulta

| Recurso | Situação | Procedência |
|---|---|---|
| `$count=true` | funciona, mas caro: 7,4 s no sandbox, 2,4 s na produção (grade normal ~0,9 s) | Painel-Qualidade, 2026-09-08 |
| `$apply` (groupby/aggregate) | **ignorado em silêncio**: devolve as linhas cruas, sem erro | site_hubfinanceiro |
| `$select` | não alivia o SQL do D365: a view inteira é lida (CustomersV3 = 364 colunas, ~20 tabelas); o peso é por linha devolvida | site_hubfinanceiro, 2026-11-03 |
| `$select` de campo inexistente | 400 "Could not find a property" derruba a consulta inteira; extensões chegam em datas diferentes por ambiente | painel-cotacoes, 2026-10-19 |
| `$expand` | sem registro de uso ou teste em nenhum projeto; o Painel-Qualidade junta entidades no cliente | a confirmar |
| Deep insert | não suportado pelo MCP; pelo OData nenhum projeto registrou teste | a confirmar |
| Agregado das linhas no filtro do cabeçalho | impossível; filtrar depois, sobre a página (página pode vir vazia com resultados nas seguintes) | Painel-Qualidade |
| `$metadata` pelo cliente da app | exige `Accept: application/xml` (sem ele, 400) e timeout longo (~53 MB, ~450-470 actions; 240 s usado) | Painel-Qualidade, 2026-10-19 |

## `cross-company`

- Sem `cross-company=true` a leitura é recortada pela empresa padrão do usuário de serviço: no sandbox voltava lista vazia para qualquer entidade; com ele, CustomersV3 trouxe 17.330 contas, todas `001` (painel-cotacoes, 2026-09-19).
- Escrita sofre o mesmo, de outro jeito: PATCH/DELETE/action respondem "No resources were found when selecting for update" mesmo com a chave certa (PATCH em SalesQuotationHeadersV2: 400 sem, 204 com). GET e escrita são recortes independentes (painel-cotacoes, 2026-09-19; painel-demandas-compras, 2026-10-15).
- `Workers` exige `cross-company=true` (painel_logistica).
- No Painel-Qualidade, `cross-company=true` deu o mesmo total que sem (2026-10-06). Ver em-aberto.

## Respostas que enganam

| Resposta | Significado provável | Procedência |
|---|---|---|
| 404 de corpo vazio | URL acima do teto do IIS **ou** ambiente fora do ar (quando o D365 cai, todo `/data/*` dá 404) | painel-cotacoes; dashbord-Azure_Lake |
| 404 em entidade | entidade inexistente naquele ambiente | Painel-Qualidade |
| 400 em campo | campo inexistente, enum sem qualificar, ou função não suportada | Painel-Qualidade; vários |
| 200 com lista vazia | empresa/localização inexistente; falta `cross-company`; ou throttle por IP em consulta grande (~6.700 linhas voltaram vazias da VM e cheias no navegador; solução: fatiar em 24 blocos horários e não sobrescrever com zero) | Painel-Qualidade; painel-cotacoes; painel_logistica |
| Data `1900-01-01` (às vezes `T12:00:00Z`) | data vazia: o F&O nunca devolve nulo | site_hubfinanceiro; painel-cotacoes |
| Erro aninhado | a mensagem útil está em `innererror.internalexception...message`; em action vem prefixada "Exception occurred while executing action X on Entity Y:"; às vezes só `TargetInvocationException` | site_faturamento; painel-cotacoes; kanban |

## Throttling (429) e retry

- O 429 existe em produção. O limite é por **usuário + aplicativo + servidor**, somando todas as entidades (painel-cotacoes, 2026-10-09). Uma varredura de ~935 chamadas a cada 30 min gerou 35 e 90 respostas 429 em 2026-10-07/08 e derrubou duas gravações de inspetor (Painel-Qualidade).
- Carga em lote gera 429 "system experiencing high resource utilization": limite por rodada (`CAP_POR_EXECUCAO`, ex.: 3000) (dashbord-Azure_Lake).
- Políticas em uso:
  - painel-cotacoes: máx. 16 chamadas simultâneas (`BoundedSemaphore`); 429 de leitura espera `Retry-After` (0,5 a 10 s, 3 tentativas); escrita não repete.
  - Painel-Qualidade: tenacity, até 5 tentativas com backoff exponencial e jitter (1 a 20 s) em 429, 5xx e erro de transporte nas leituras; no `$batch` só o 429 é reenviado; action não idempotente e PATCH sem retry.
  - sites: repetem quando a mensagem contém `aka.ms/FinOpsAPIThrottling` (2, 5, 10 s), em qualquer status ≥ 400. Throttling na criação de produto derrubou em cascata item, vínculo e BOM (2026-08-17).
  - painel_logistica: transitório = rede/timeout, 429, 502-504; 500 não é transitório (erro de X++); espera `Retry-After` ou 2/4/8/16 s, até 4 vezes.
  - painel-demandas-compras: `AsyncHTTPTransport(retries=1)`, só quando a requisição nem saiu.
- Consenso: retry automático em leitura e em 429; nunca em escrita não idempotente. Se 5xx de leitura merece retry, ver em-aberto.

## Timeouts medidos

| Projeto | Leitura | Escrita / pesado |
|---|---|---|
| painel-cotacoes | 60 s (acessória 20 s) | 300 s; o nginx corta em 300 s, então o painel desiste antes e vai conferir se a OV nasceu |
| Painel-Qualidade | 30 s | `$batch` 30 s; `/mcp` 180 s |
| sites | 120 s (connect 30 s) | DMF: polling 5 s, teto 600 s |
| painel-demandas-compras | 30 s | cotação 120 s; plano mestre 300 s ("AOS do TST hiberna") |
| kanban | n/d | `$batch` 180 s |

Ambiente "frio" estoura 60 s e devolve 504 (painel-cotacoes, 2026-09-19); fus-dev dá timeout na primeira leitura (Painel-Qualidade).
