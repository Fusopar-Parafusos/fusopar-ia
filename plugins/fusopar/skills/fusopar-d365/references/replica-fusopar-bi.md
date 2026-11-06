# Réplica `fusopar_bi` (PostgreSQL)

## O que é e quem mantém

- Banco Postgres com cópia das **tabelas** do D365 de **produção**, carregada pelo pipeline do projeto **dashbord-Azure_Lake** (é ele o "monitor de sincronização": páginas "Saúde do Lake" e "Queries do BI") (dashbord-Azure_Lake).
- Caminho: Synapse Link exporta tabelas (não entidades OData) para um Blob em CSV sem cabeçalho; ~100 scripts `*BI.py` fazem CSV → staging UNLOGGED → `INSERT ... ON CONFLICT`, com dedup `DISTINCT ON (PK) ORDER BY sinkmodifiedon DESC`; incremento por `MAX(sinkmodifiedon)` ou `sync_processed_folders` (dashbord-Azure_Lake).
- O servidor Postgres é de outro time; o acesso é por banco e por tabela (ver Armadilhas). Variável usada pelos projetos: `BI_DATABASE_URL` (Painel-Qualidade; painel-demandas-compras).
- Quem lê: kanban, faturamentos-mensais, painel-cotacoes, painel-demandas-compras, painel_logistica (histórico), Painel-Qualidade, site_hubfinanceiro, queries-michael, guardiao-nfe (dashbord-Azure_Lake, levantamento).
- Para conferir uma tabela da réplica contra o OData: skill `revisar-entidade` do dashbord-Azure_Lake.

## Frescor (não há SLA único)

| Medida | Procedência |
|---|---|
| Cron padrão de 2 em 2 h (00:00-22:00) por entidade; 41 entidades 1x/dia; planilhas Excel 1x/dia (TRUNCATE + recarga) | dashbord-Azure_Lake |
| `custinvoicejour` a cada 90 min, `custtable` a cada 2 h; "atraso de até 2 h" | site_hubfinanceiro |
| Cabeçalhos de OV ~3h30 atrás, linhas ~1 h | painel-cotacoes, 2026-09-24 |
| Cabeçalhos de OQ: 1 chegada em 24 h (2026-09-16); OQ criada já estava lá no mesmo minuto (2026-10-30); carga parada de 2026-10-27 ~20h a 2026-10-30 ~10h UTC | Painel-Qualidade |
| Cliente cadastrado hoje não aparece | painel-cotacoes |

Regra prática: **não trate como tempo real e não prometa atraso fixo.** Mostre ao usuário a hora da última carga (`max(sinkmodifiedon)`, UTC) (Painel-Qualidade). Coluna cheia e join que casa não provam carga viva: confira `count(*)` e `max(sinkcreatedon)`; tabelas de ETL próprio usam `synced_at`/`sync_em` (queries-michael). Divergências entre as medidas estão em `em-aberto.md`.

Retenção do Lake: buffer de ~7 dias. Falha da carga por mais de ~7 dias = perda permanente (só volta por backfill OData); lacunas de 2026-07-07 e 2026-09-04 são irrecuperáveis pelo Lake. Repescagem noturna (01:50, 03:50, 05:10) cobre quedas do D365 (dashbord-Azure_Lake).

## O que a réplica tem a mais que o OData

| Dado | Tabela | Procedência |
|---|---|---|
| `ModifiedBy` / `modifieddatetime` do cabeçalho da OQ; `ReferenceNumber` (89,6% preenchido) | `inventqualityordertable` | Painel-Qualidade |
| `createddatetime` / `modifieddatetime` / `ModifiedBy` por linha de resultado | `inventqualityorderlineresults` | Painel-Qualidade |
| Padrão/Mín/Máx por teste do grupo (`StandardValue`, `LowerLimit`, `UpperLimit`, `TestUnitId`, `TestSequence`) | `inventtestgroupmember` | Painel-Qualidade |
| `FUSOriginalInventBatchId` (lote original) | `inventbatch` | Painel-Qualidade |
| Data de criação da cotação | `salesquotationtable.createddatetime` | painel-cotacoes |
| Agregação ("última NF por cliente" em 0,7 s; pelo OData, ~5 min de varredura) | várias | site_hubfinanceiro |
| Busca por pedaço de texto (`ILIKE`) | várias | Painel-Qualidade |
| Fracionamento WHS com histórico completo (sem DELETE; exclusão vira `excluido_no_d365_em`), porque o D365 vai expurgar linhas com mais de 3 meses | 4 tabelas `fuswhsfraction*` | dashbord-Azure_Lake, 2026-10-30 |

Outras tabelas em uso: `hcmworker`, `dirpartytable`, `inventsum`, `wmslocation`, `InventDimBiEntities`, `InventTransBiEntities`, `FUSInventOnHandEntityByLPEntity` (~425 mil linhas, com `sync_em` e `data_source`), `whsloadtable`, `vendtable`, `custtable`, `fiscaldocument_br`, `salestable` (Painel-Qualidade; guardiao-nfe).

## O que a réplica não tem ou não serve

- Em `inventqualityordertable`, `ItemBatchNumber`, `LicensePlateNumber`, `WarehouseId`, `InventoryLotId`, `ProductionOrderNumber` estão vazios em 100% das 411.548 linhas; não há tabela de dimensões para recuperar lote/placa (Painel-Qualidade, 2026-09-16).
- Ordens de devolução (a `salestable` só tem `salestype=3`) (site_hubfinanceiro).
- O Synapse Link exporta um subconjunto **fixo** de colunas: confirme o campo no `model.json` da entidade e, se faltar, enriqueça por OData depois da carga (lotes de ~40, `CAP_POR_EXECUCAO`) (dashbord-Azure_Lake).
- **Não tem o sandbox.** No dev, a réplica continua sendo a de produção: item criado só no FUSXP aparece no OData e não nas funções que usam a réplica; número de OQ da réplica pode coincidir com outra ordem no sandbox (painel-demandas-compras; Painel-Qualidade).
- Saldo para decisão atômica: a carga do saldo parece ser TRUNCATE + recarga, e uma leitura no meio veria vazio (Painel-Qualidade, hipótese; ver em-aberto).

## Quando usar a réplica em vez do OData

| Use a réplica para | Use o OData para |
|---|---|
| Histórico e leitura em massa | Dado que a tela mostra para decidir ou gravar em seguida |
| Agregação (o OData ignora `$apply`) | Registro recém-criado (cliente de hoje, OQ aberta agora) |
| Busca por pedaço de texto | Lote, placa e depósito da OQ |
| Campos que o OData não expõe (tabela acima) | Saldo para decisão atômica |
| Cadastro e busca de número, desde que o registro seja relido no D365 antes de mostrar ou gravar | Qualquer coisa no sandbox |

Leitura em massa do D365 deveria ir pelo Lake, não pelo OData (recomendação de 2026-11-04, adiada; Painel-Qualidade). A reconciliação do InventTrans do dashbord-Azure_Lake faz ~1.937 chamadas OData por dia.

## Armadilhas de SQL

- **`dataAreaId` é `'1'`**, não `'001'` (o ETL tratou como número). Errar devolve zero linhas sem erro. Exceção: `fuswhsfractionlinesload` vem `'001'`. No OData e em qualquer escrita, sempre `'001'` (painel-cotacoes; site_hubfinanceiro; dashbord-Azure_Lake).
- **Enum chega como número em texto:** `QualityOrderStatus` '0'=Open, '1'=Fail, '2'=Pass; `QualityOrderPolicyType` '0'=Inventory, '3'=Production. Converta para os nomes (Painel-Qualidade).
- **Colunas em PascalCase são case-sensitive:** use aspas duplas (`"FUSOriginalInventBatchId"`) (Painel-Qualidade).
- **Coluna com nome de entidade OData costuma estar vazia** (padrão `CustomersV3`); use as da tabela crua (`CreditMax`, `CnpjCpfNum`, `PaymentTermId`, `FUSExternalSalesGroup`). Nomes diferem entre fontes (BI `PaymentMode`/`PaymentTermId`; OData `PaymentMethod`/`PaymentTerms`). O BI falha em silêncio (nulo); o OData falha alto (400) (site_hubfinanceiro, 2026-09-09).
- **Zeros à esquerda:** documento/conta com `LTRIM(x,'0')` nos dois lados (nunca LPAD: existe conta `00001-CD`); site é o inverso (formato certo "05", mas a carga gravou "5" e "5.0"); `AccountNum` na `custtrans` vem sem zeros (ligar por `Voucher` + `Invoice`) (queries-michael, 2026-09-18).
- **Site:** `InventSiteId` é a coluna preenchida (`SiteId` vazia em 100%), enquanto no OData o campo é `SiteId` (painel-cotacoes).
- **Datas:** datas de crédito são texto; a sentinela 1900-01-01 chega como NULL; `sinkmodifiedon`/`sinkcreatedon` são UTC sem fuso; `sinkcreatedon` é data de exportação, nunca de criação do registro (dashbord-Azure_Lake; queries-michael).
- **Equivalência com o OData exige filtro de negócio:** ex.: `LedgerJournalHeaders journalname == '100'`; `SalesOrderHeadersV2`/`SalesTableBI salestype != '4'`; `custinvoicejour` só com `SalesId` (dashbord-Azure_Lake).
- **Chave do plano de teste** precisa de sequência + teste: 3.502 combinações (empresa, grupo, teste) têm mais de uma linha; `TestSequence` casa com `QualityOrderSequenceNumber` (Painel-Qualidade).
- **Dado sujo** em `inventbatch`: `ProdDate = 1900-01-01`, `original = 0`, lote concatenado com data (Painel-Qualidade).
- **Permissão por tabela:** papel de leitura sem superusuário precisa de `GRANT SELECT` tabela a tabela; o Painel-Qualidade caiu nisso várias vezes. Confira com `has_table_privilege` antes de subir (Painel-Qualidade).
- **Erro de conexão mascarado:** chega como `UnicodeDecodeError: byte 0xe1` (mensagens do servidor em português, latin1). Senha com caractere especial: não use `urlsplit().password` (não decodifica percent-encoding) (Painel-Qualidade).
- `ALTER TABLE` pede `AccessExclusiveLock` e travou os sites por 3 min em 2026-10-01 (dashbord-Azure_Lake).
