# Entidades por assunto

L = lê, G = grava. Nome de entity set como o OData expõe. Antes de usar campo novo, confirme no `$metadata` e numa chamada real; anotação do metadata não garante gravação.

Entidades `FUS*` são customização da Fusopar e a existência varia por ambiente (ver `ambientes.md`). Das 4.583 entidades expostas na produção, nenhuma tem "Wave" no nome no padrão (painel-cotacoes, 2026-09-09).

## Compras

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `PurchaseOrderLinesV2` | OC aberta por item e site | Filtrar por saldo `FUSRemainPurchPhysical gt 0` (não por status) e sempre com item: sem item 21 s, com item 0,2-0,5 s. Escolhida entre 119 entidades "purch" por trazer item + OC + site | painel-cotacoes (L), 2026-09-10 |
| `MasterPlanningHeaders` / `MasterPlanningLines` | plano mestre, planejamento de beneficiamento, OP | `PurchId`, `TransferInvoiceId`, `CanceledDateTime`; curinga `PurchId eq '*x*'` funciona | guardiao-nfe (L); painel-demandas-compras (G) |
| `VendorsV3` / `VendorsV2` | fornecedor | `VendorAccountNumber`, `VendorSearchName`, `VendorOrganizationName`, `BrazilianCNPJOrCPF`. Conta de fornecedor (prefixo "F") aparece como `FiscalDocumentAccountNum` e não existe em CustomersV3 | site_controladoria, guardiao-nfe (L) |
| `FUSFiscalReceiptHeaders` | recibo de NF-e de entrada ("Painel de Entradas") | Enviar só `dataAreaId`, `VendAccount`, `AccessKey` (obrigatório), `InventSiteId`. Não enviar `PurchReceiptId` (D365 numera), `VendName`, `RecordCreatedDateTime`, `RecordCreatedBy`, `ReceiptStatus` (nasce "Created"); `InvoiceId` é recalculado da chave | guardiao-nfe (G, ambiente de teste), 2026-08-26 |
| `ShippingCarriers`, `ShippingCarrierServices` | transportadoras | ~490 registros numa página; busca por nome em Python | painel-demandas-compras (L) |
| `VendVendorPostalAddresses` | UF do fornecedor | | painel-demandas-compras (L) |

## Vendas, cotações e OV

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `SalesQuotationHeadersV2` + `SalesQuotationLines` | criar cotação | Cabeçalho com conta + site + depósito + referência basta; o F&O completa pagamento, endereço e impostos. Dois POST sem transação: linha falhou = DELETE do cabeçalho. Chave da linha = `InventoryLotId`; ordenar por `LineCreationSequenceNumber`. Precisa de `cross-company` para PATCH | painel-demandas-compras (G, sandbox 2026-10-02); painel-cotacoes (G); kanban (G) |
| `SalesQuotationHeaders` (V1) | leitura | Só leitura; não há data de criação da cotação em nenhuma variante (substituto: `SalesQuotationExpiryDate` = criação + 15 dias em 38.405 de 38.940; exceção CXSCD, 1 dia). Data real só na réplica | painel-cotacoes, 2026-08-27 |
| Campo `FUSConfirmQuotation` | confirmar cotação | PATCH `"Yes"` devolve 204 e a OV pode não nascer; conferir em `SalesOrderHeadersV4.QuotationNumber` | painel-cotacoes (ver `gravacao.md`) |
| `SalesOrderHeadersV4` / `SalesOrderLinesV3` | OV | Versões atuais. `SalesOrderLines` também existe. Não há peso por OV/linha | painel-cotacoes (L/G); painel_logistica (L) |
| `SalesInvoiceHeadersV4` / `SalesInvoiceV4Lines` | faturas | Casam por `InvoiceNumber`; 0,2-0,7 s com conta + `InvoiceDate ge` + `$orderby InvoiceDate desc` | painel-cotacoes (L), 2026-08-19 |
| `FUSSalesHistories` | histórico conta + item | ~1,4-2 s sem data, ~13 s com data (sandbox) | painel-cotacoes (L) |
| `SalesAgreements`, `SalesPriceAgreements` | contrato de venda; preço LP 11 | `Effective`, `CommissionSalesRepresentativeGroupId`; `PriceCustomerGroupCode eq 'LP 11'`, um preço por unidade de estoque | site_automacoes, painel-demandas-compras (L) |
| `TradeAgreementJournalHeaders` + `OpenSalesPriceJournalLines` (`PriceCustomerGroups`) | diário de preço | Cria grupo e diário; **não lança** (`Posted` AllowEdit=false, sem action). O usuário lança no D365 | painel-cotacoes (G), 2026-09-10 |
| `CustomersV3` | cliente | 318 campos, nenhum de última NF nem `MainContactWorker`. PATCH exige `dataAreaId` na chave. PATCH de `CreditLimit`, `CredManLastReviewDate`, `CredManCreditLimitExpiryDate` | site_hubfinanceiro (L/G); painel-cotacoes (L) |
| `CustomerPostalAddresses`, `PartyContactsV3`, `CustomerProductDescriptionsV2` | endereço, contato, item externo | `PartyContactsV3`: chave `PartyNumber` + `ElectronicAddressId` (auto-numerado), sem `dataAreaId`. `CustomerProductDescriptionsV2`: a chave não inclui `CustomerProductNumber`, todo POST cria linha nova | painel-cotacoes, 2026-08-19 e 2026-09-01 |
| `SalesOrderHeaderDocumentAttachmentsV2` | "Textos de notas fiscais" da OV | São anexos tipo "Nota" copiados do cadastro do cliente | painel-cotacoes (L/G), 2026-10-02 |
| `SalesKanbanTables` / `SalesKanbanLines` | kanban e etiquetas | G só no sandbox | kanban |
| `CFOPMatrixEntities`, `TaxesMatrices`, `TaxCodeValuesV2`, `TaxGroupDatas` | grupo de imposto da operação | Reproduz 11 de 12 tipos medidos. "Adivinhar do histórico" errou o fator | painel-cotacoes (L), 2026-08-19 |
| `SalesTableBiEntities` | status de liberação | `ReleaseStatus` Open → Released | painel-cotacoes (L) |
| `CredManTableBiEntities`, `TableBlockReasons` | bloqueio de crédito | `Active='Yes'` = retida; `Active` é AllowEdit=false (não se libera por PATCH; liberar = formulário via `/mcp`) | site_hubfinanceiro (L), 2026-09-09 |

Número de NF não é único (existe 3 vezes por estabelecimento/série): exija conta no cabeçalho e data nas linhas (painel-cotacoes, 2026-08-25).

## Produção e OP

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `ProductionOrderHeaders` | dados da OP | `ProductionOrderNumber`, `ItemNumber`, `ProductionOrderName`, `ScheduledQuantity`, `ItemBatchNumber`; tem `FUSCreatedBy`/`FUSCreatedDateTime`. **POST direto foi caminho errado** (removido em 2026-09-30): OP nasce do plano mestre | Painel-Qualidade (L); painel-demandas-compras |
| `ProductionOrderBillOfMaterialLines` | consumo da OP | `LineType` `Item` = material, `Vendor` = serviço (prefixos `SZ.`/`SS.` = zincagem). Item e lote mudam a cada etapa (`...010I` → `...020I`). Em kits `ItemBatchNumber` vem vazio: lote via `InventoryLotId` → `InventTransOriginCDSEntities` → `InventTransCDSEntities` → `InventDimCDSEntities.inventBatchId` | Painel-Qualidade (L), 2026-10-08 |
| `RouteVersionsV2` | rota "Multicomponentes" e roteiro "RECEBIMENTO" | Filiais de produção = `ProductionSiteId` 01-10 numa única empresa `001`; RECEBIMENTO em 13 sites. Linha duplicada não sai pelo OData: checar antes de criar | engenharia_produto (G), 2026-10-20 |

## Estoque, lote, ondas e OT

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `FUSInventOnHandEntityByLPEntity` | saldo por placa (LP) | Chave `dataAreaId + ItemId + InventDimId`; `PhysicalInvent`, `AvailPhysical` (já tira o reservado), `ReservPhysical`, `OnOrder`, `Ordered`, `wMSLocationId`, `InventStatusId`, `LicensePlateId`. Sem unidade (vem de `ReleasedProductsV2.InventoryUnitSymbol`). Item real tem sufixo I/N; código base dá 0 linhas | painel-demandas-compras (L); Painel-Qualidade (L), 2026-10-06 |
| `WarehousesOnHandV2` | saldo por depósito | **Não** mostra a reserva de linha de OT (conferir em `InventTransBiEntities`) | painel-demandas-compras (TST) |
| `ItemCoverageSettingsV2` | estoque de segurança | `MinimumOnHandInventoryQuantity` por (variante, site); I e N têm o mesmo valor | painel-demandas-compras, 2026-10-14 |
| `ItemBatches` | lote | Chave `dataAreaId + ItemNumber + BatchNumber` (número de lote não é único sozinho). Graváveis: `BatchExpirationDate`, `VendorBatchNumber`, `VendorBatchDate`, `VendorExpirationDate`. Somente leitura: `ManufacturingDate`, `BestBeforeDate`, `ShelfLifeAdviceDate`. Não tem `FUSOriginalInventBatchId` (só na réplica) | Painel-Qualidade (L/G), 2026-10-27 |
| `InventTransCDSEntities` (+ `InventTransOriginCDSEntities`, `InventDimCDSEntities`) | transações de estoque | `DatePhysical` só dia, sem hora; `inventDimId` já inclui localização e status | Painel-Qualidade (L) |
| `InventTransOriginBiEntities` → `InventTransBiEntities` → `FUSFiscalDocumentTaxes` | OT → NF de remessa | pelo Voucher da expedição (`ReferenceId` = OT) | painel-demandas-compras, 2026-10-14 |
| `InventoryTransferJournalHeaders` / `InventoryTransferJournalEntries` | diário de transferência | Dá para criar; **não dá para lançar** pelo OData | Painel-Qualidade, 2026-10-14 |
| `TransferOrderHeaders` / `TransferOrderLinesV2` | OT | Fluxo antigo, mantido como referência | painel-cotacoes |
| `FUSPlannedTransferOrders` | OT planejada | Uma linha por item, chave `dataAreaId + RecordId`, status `Created/Completed/Error/InProcess`, `TransferId` depois de processar (ver `gravacao.md`) | painel-cotacoes (G, produção); painel_logistica (G, dev) |
| `FUSWHSWaveTables` | ondas | Chave `dataAreaId, DemandWaveId, WaveId`; enum `WHSWaveStatus` (Held = Retenção, Released, Picked, Executing, Created, Shipped). Sem "% concluída" (calcular pelas linhas de trabalho) | painel_logistica (L/G) |
| `WHSLoadLineBiEntities` → `WHShipmentTableBiEntities` | onda da OV no padrão | OrderNum + ItemId → ShipmentId → WaveId | painel-cotacoes, 2026-09-09 |
| `WHSWorkTableBiEntities`, `WarehouseWorkHeaders`, `WarehouseWorkLines`, `FUSWHSReplenWorkLinks` | trabalho de armazém | Alguns campos não filtram no servidor (pós-filtro). `FUSWorkCreatedBy` vem vazio | painel_logistica; Painel-Qualidade |
| `ReleasedProductsV2`, `ProductDefaultOrderSettings` | produto liberado, múltiplo | `InventoryUnitSymbol`; `InventoryQuantityMultiples` governa o múltiplo de estoque | painel-demandas-compras, 2026-10-23 |
| `OperationalSitesV2` | sites | `SiteId`, `SiteName` | Painel-Qualidade |

Status de estoque em uso: Liberado, Logística, Bloqueado, NC, POA_NC, e Inspeção (só no sandbox, criado em 2026-11-04). O D365 não guarda quem trocou o status de estoque (Painel-Qualidade, 2026-10-14).

## Qualidade (OQ)

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `QualityOrderHeaders` | cabeçalho da OQ | Chave `dataAreaId + QualityOrderNumber`. `QualityOrderStatus` (Open/Fail/Pass), `ValidatedDateTime`, `ValidatingPersonnelNumber` são somente leitura. Não expõe `CreatedBy`, `ModifiedBy`, `RecId` (só a réplica tem `ModifiedBy`). "Trabalhador" da lista do D365 é o atribuído (`QMSAssignedToPersonnelNumber`) | Painel-Qualidade (L) |
| `QualityOrderLineResults` | linhas de resultado | Chave `dataAreaId + QualityOrderNumber + QualityOrderSequenceNumber + QualityTestId + ResultLineNumber` (decimal). `ResultValue` = mínimo, `FUSTestResultMaxValueReal` = máximo, `QualityTestVariableOutcomeId` (qualitativo), `TestResult`, `FUSTestDescription`. A OQ nasce com todas as linhas (0/0, `Fail`); gravar nunca cria linha. `QMSTestResultsExist` não serve para linha numérica. O D365 recalcula `TestResult` no PATCH | Painel-Qualidade (L/G) |
| `QualityTestVariableOutcomes` | opções do teste qualitativo | `QualityTestVariableId`, `OutcomeId`, `OutcomeDescription`, `OutcomeStatus` | Painel-Qualidade (L) |
| `QualityTestGroups` | grupo de teste | CER-XXXXXX, `FUSTestGroupId`. As linhas Mín/Máx/Padrão (`InventQualityTestGroupTestAssignmentEntity`) só por DMF; para ler, a réplica | engenharia_produto (L/G); site_faturamento (L) |

Definição do teste na ordem (Skip test, Include results, limites) não tem entidade OData (Painel-Qualidade, 2026-10-06). Validar, reprovar e reabrir a OQ não existem no OData de produção e do FUSXP (ver `gravacao.md`).

## Fiscal e NF-e

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `FUSFiscalDocumentInfos` | documentos fiscais | `AccessKey`, `Model` ('55' NF-e, '65' NFC-e, 'SE' serviço), `Direction` (enum, qualificar), `FiscalDocumentRecId` (cresce na ordem do lançamento: "o que entrou desde a última vez" em ~0,4 s), `Submission` (XML). NFS-e sem `AccessKey` e número não único: casar por número + `TotalAmount` em centavos. Existência por ambiente: ver em-aberto | guardiao-nfe (L, produção); site_faturamento; site_controladoria |
| `FUSFiscalDocumentTaxes` | impostos por documento | Uma linha por `TaxType_BR`; junta por `Voucher` | site_controladoria (L) |
| `FUSCustInvoiceJourBIs` / `CustInvoiceJourBiEntities` | faturas | A BI entity só expõe faturas com `SalesId`; a FUS traz estabelecimento fiscal. Devoluções: `SalesType` `ReturnItem` + `CustTransactions` | site_hubfinanceiro (L), 2026-11-03 |

## Financeiro

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `CustTransOpens` + `CustTransactions` | títulos em aberto | `CustTransOpens` não tem número da fatura (está em `CustTransactions` via RefRecId → SysRecId); `FUSCustTransOpenInstallments` não cruza com nenhuma chave | site_hubfinanceiro, 2026-08-27 |
| `LedgerJournalHeaders` + `LedgerJournalLines` | diário geral (taxas CIELO) | Linha por OData não encerra a transição; ver `gravacao.md` | site_hubfinanceiro (G, XP 2026-10-20) |
| `CustomerPaymentJournalHeaders` + `CustomerPaymentJournalLines` | diário de pagamento ("800") | Não enviar `LineNumber` (403) | site_hubfinanceiro (G) |
| `CustomerPaymentMethods` | métodos de pagamento | | site_hubfinanceiro (L) |

## Itens e BOM

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `ReleasedProductCreationsV2` | criar produto | Aceita só os campos de cópia; o resto por PATCH em `ReleasedProductsV2` (~20 s por criação) | engenharia_produto (G, sandbox) |
| `ReleasedProductsV2` | produto liberado | `FUSIsItemTemplate=Yes` = item-modelo `{FAMILIA}-I` ou `{FAMILIA}-N`; `FUSSupplyItemId` liga produto ↔ ITEM C. PATCH de campo derivado (`IsBatchNumberActive`) dá "update not allowed" | engenharia_produto, 2026-10-19 |
| `ProductsV2`, `ProductTranslations` | produto compartilhado; nome | O nome do produto fica em `ProductTranslations` | engenharia_produto |
| `ProductSpecificUnitOfMeasureConversions` | conversão {UN} ↔ KG | | engenharia_produto (G) |
| `BillOfMaterialsHeaders`, `BillOfMaterialsLinesV2`, `BillOfMaterialsVersionsV2` | BOM | Header + linhas + versão, cada passo idempotente; versão `IsActive=Yes` aceita no POST | engenharia_produto (G) |

## Trabalhadores

| Entidade | Para quê | Campos-chave e armadilhas | Projeto |
|---|---|---|---|
| `Workers` | e-mail/login → matrícula | `cross-company=true` obrigatório; `User` = login do coletor, `PersonnelNumber`, `Name`. E-mail pelo `IdentityEmail` (não `PrimaryContactEmail`, que vem vazio) | painel_logistica; Painel-Qualidade, 2026-09-22 |
| `EssWorkers` | por e-mail principal | `eq` compara sem caixa; `tolower()` dá 400 | guardiao-nfe; painel-cotacoes, 2026-11-05 |
| `EmployeesV2`, `EmploymentsPerCompany`, `RetailStaffs`, `WorkerContactsV3` | dados de RH | Busca por nome não existe no servidor | painel-cotacoes |

`WHSWorkUser` não é exposta; `WHSMobileWorkLogins`/`WHSMobileWorkSessions` vêm vazias (painel_logistica). Cadeia usuário → trabalhador no D365: usuário → `PersonUsers` → party → `HcmWorker` (Painel-Qualidade).
