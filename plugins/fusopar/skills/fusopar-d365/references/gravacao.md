# Gravação no D365

## Princípios (consenso dos projetos)

1. **O D365 é a fonte.** Depois de gravar, releia e mostre o que ele devolveu, nunca o que foi enviado. Só diga "aprovada", "confirmada", "liberada" depois de reler esse estado (Painel-Qualidade; painel-cotacoes).
2. **204 não prova nada.** Confirmar OV, liberar para depósito, cancelar OV/linha, confirmar cotação e reservar respondem 204 para "fez", "já estava" e "não fez nada". Releia o status: `SalesOrderProcessingStatus` sai de Active; `ReleaseStatus` Open → Released; status Canceled (painel-cotacoes, 2026-08-25, 2026-09-14, 2026-10-07).
3. **Escrita não idempotente: uma chamada, sem retry; a releitura decide.** Timeout não é falha: o D365 pode ter executado (site_hubfinanceiro, 2026-10-19; painel-cotacoes; Painel-Qualidade).
4. **Idempotência por passo:** verifique se existe antes de criar (itens, BOM, linhas de rota) e confira por GET depois de timeout ou 204 (engenharia_produto; kanban; painel-cotacoes).
5. **Concorrência por ETag:** PATCH com `If-Match: <etag atual>`. `412 Precondition Failed` = alguém mudou antes: avise e recarregue, não resolva sozinho (Painel-Qualidade). `If-Match: *` só quando o estado foi conferido logo antes (painel_logistica).
6. **Falha técnica nunca vira resultado de negócio** (erro de integração não aparece como reprovação). Sem fallback silencioso para dado falso (Painel-Qualidade).
7. **Nada entra no D365 sem a pessoa conferir e confirmar** quando a gravação parte de uma sugestão do sistema (Painel-Qualidade). Lote vindo do BI: releia cada registro no ambiente de escrita e reaplique o critério antes do PATCH ("o BI propõe, o D365 decide") (site_hubfinanceiro).

## `$batch` e changeset

- Changeset é **atômico**: uma operação recusada reverte todas (kanban, testado forçando item inexistente; Painel-Qualidade).
- O envelope responde **200 mesmo com operação recusada**: o status de cada operação está na primeira linha `HTTP/1.1 xxx` da sub-resposta; inspecione o corpo multipart (kanban, 2026-09-17; Painel-Qualidade).
- Custo: 50 linhas levaram ~48 s (~1 s/linha); timeout usado 180 s (kanban). Fallback sequencial se não vier um OK por item (kanban), **só depois de reler**: se o `$batch` deu timeout, o changeset pode ter sido aplicado e o fallback duplicaria cotação ou linha.
- **A ordem das operações importa.** No Painel-Qualidade, a operação que deixa a última linha da OQ em Pass aprova a ordem no meio do changeset e todas as seguintes são recusadas ("a ordem de qualidade não está Aberta"), revertendo tudo. Regra: enviar primeiro o que não dispara a regra (2026-10-16, produção).
- DELETE que o IIS barra na URL (chave com `ValidFromDate=1900-01-01T12:00:00Z`) só passa dentro de `$batch` (engenharia_produto, 2026-10-13).
- No `$batch` só o 429 é reenviado: o D365 também usa 500 para recusa de regra de negócio, e repetir não ajuda (Painel-Qualidade).

## Padrões por operação

| Operação | Como funciona | Procedência |
|---|---|---|
| Linhas de resultado da OQ | `PATCH QualityOrderLineResults(<chave composta>)` com `If-Match`; todas as linhas num `$batch`; descartar linhas sem mudança; reler | Painel-Qualidade |
| Vencimento do lote | `PATCH ItemBatches(...)` de `BatchExpirationDate` com `If-Match`, token do usuário; o D365 não recalcula validade nem aviso. `VendorBatchDate` + `IsManufacturingDateVendorBatchDate=Yes` é aceito mas `ManufacturingDate` fica vazia | Painel-Qualidade, sandbox 2026-10-27 |
| Cotação | POST cabeçalho → POST linhas (sem transação; linha falhou = DELETE do cabeçalho). Kanban usa `$batch` atômico | painel-demandas-compras; painel-cotacoes; kanban |
| Linha de cotação com desconto | Preço + % num item sem acordo de preço dá "Attempted to divide by zero"; mandar só `LineAmount` (preço × qtd com desconto), como a tela faz | painel-demandas-compras |
| Item inexistente na cotação | Não é aceito; usar item genérico `COTACAOI`/`COTACAON` e o nº da demanda em `ExternalItemNumber` | painel-demandas-compras, 2026-10-02 |
| Cabeçalho criado com timeout | Achar a "cotação órfã" (mais recente do cliente, sem linha) e completar em vez de recriar | kanban, 2026-09-03 |
| Linha "Já existe" em cotação recém-criada | Colisão de numeração entre threads: uma linha por vez e repetir com atraso aleatório | kanban |
| Confirmar cotação → OV | PATCH `FUSConfirmQuotation="Yes"` → 204; a OV pode não nascer (1.341 cotações Confirmed sem OV em produção, 2026-08-27) ou nascer 22 s a 1h13 depois. Conferir `SalesOrderHeadersV4.QuotationNumber` com esperas (1,2,3,5,8,10,15 s). O D365 não reconfirma | painel-cotacoes |
| Cancelar cotação | `reasonId` não é texto livre ("Efetivada" e "Perdida" passam; outros dão 400 "Motivo <x> não existe"); mandar motivo fixo e guardar o real localmente | painel-cotacoes, TST 2026-08-28 |
| OV | Não há criação direta: a OV nasce da cotação confirmada | painel-cotacoes |
| OT planejada | POST por item em `FUSPlannedTransferOrders` guardando os `RecordId` → action `ProcessTransferOrders` na coleção (sem corpo, processa a fila inteira) → GET pelos `RecordId` para ler o `TransferId`. O D365 separa por rota e fatia em até 5 linhas por OT. `DeliveryModeCode` e `AreLinesAutomaticallyReservedByDefault` por PATCH depois. Conclusão pode levar mais de 3 min: "ainda não terminou" não é falha | painel-cotacoes, 2026-08-26; painel_logistica, XP 2026-10-23 |
| Reserva da OT | Sem action: PATCH `IsAutomaticallyReserved=Yes` na linha (depois no cabeçalho). Estoque insuficiente = 204 e reserva parcial silenciosa; o PATCH sobe a quantidade ao múltiplo de estoque | painel-demandas-compras, 2026-10-23 |
| OP via plano mestre | POST `MasterPlanningHeaders` (nasce `Created`) → POST `MasterPlanningLines` → POST `.../MasterPlanningHeaders/Microsoft.Dynamics.DataEntities.planningProcess?$filter=PlanId...` → Released (+`ProdId`, `TransferId`) ou Error. Guardar o PlanId na hora; `planningProcess` pode dar ReadTimeout e o D365 terminar depois (43 OPs pendentes em 2026-10-15/19): reconciliar | painel-demandas-compras, 2026-09-25 e 2026-10-22 |
| Cadastro de itens | SZ → produtos → itens C → vínculo `AlternativeItemNumber` (I↔N) → BOM. Produto novo = cópia do item-modelo. Exclusão em cadeia, de dentro para fora (versão da BOM → linha → header → SZ) | engenharia_produto, sandbox 2026-10-13 |
| Rotas | Checar antes de criar versão (duplicada não sai pelo OData); uma customização criava versões sozinha | engenharia_produto, 2026-10-20 |
| Limite de crédito | Ler, comparar em **centavos** (float gera "conflito fantasma"), auditar, PATCH, confirmar. Lote grava um retrato em arquivo antes do primeiro PATCH | site_hubfinanceiro |
| Diário de cartões (CIELO/800) | Cadastrar o diário por OData; as linhas só podem nascer da função "Transações de transição selecionadas" (formulário); OData troca a data (uma linha por comprovante; duas do mesmo dão "update-conflict" 400); marcar notas pelo formulário; lançar pelo menu | site_hubfinanceiro, XP 2026-10-19/20 |

## Erros reais e contorno

| Erro | Causa | Contorno | Procedência |
|---|---|---|---|
| "insert not allowed for field X" / "update not allowed for field X" | campo calculado ou derivado; vale mesmo com o `$metadata` sem anotação | remover o campo e repetir; descobrir campo a campo | guardiao-nfe; engenharia_produto; Painel-Qualidade (403 em `ValidatingPersonnelNumber`) |
| "No resources were found when selecting for update" | falta `cross-company`, ou o registro já foi apagado junto | `cross-company=true`; reler | painel-cotacoes; site_hubfinanceiro |
| 500 com Infolog | regra de X++ (ex.: "item não existe") | não repetir; mostrar a mensagem útil | painel_logistica |
| 500 "Validado por não está especificado... Aprovação cancelada" | aprovar a OQ exige trabalhador do usuário da sessão | gravar com token do usuário | Painel-Qualidade, 2026-09-29 |
| "a ordem de qualidade não está Aberta" | a OQ fechou no meio do changeset | reordenar o changeset | Painel-Qualidade, 2026-10-16 |
| "Attempted to divide by zero" | item padrão incompleto ou preço + % sem acordo | ver padrões acima | painel-demandas-compras |
| 403 ao criar linha de diário | `LineNumber` enviado | mandar sem | site_hubfinanceiro |
| 504 do nginx na confirmação | o D365 continuou e criou a OV | conferir antes de repetir | painel-cotacoes, 2026-09-19 |
| Timeout de 30 s no `$batch` que fecharia a OQ | sandbox lento | conferido: nada gravado | Painel-Qualidade, 2026-09-28 |

Traduza só os erros conhecidos para mensagem amigável; reescrever todo 500 esconde a causa do próximo problema. Guarde o Infolog completo na auditoria do sistema (Painel-Qualidade).

## Actions publicadas (customização FUS e outras)

Bound action: `POST <entidade>/Microsoft.Dynamics.DataEntities.<ação>` com parâmetros no corpo. **Action ligada à coleção sem `$filter` processa tudo do ambiente** (painel-demandas-compras). Entidade só de actions dá erro no GET; é normal (painel-cotacoes).

| Action | Onde | Comportamento medido | Procedência |
|---|---|---|---|
| `FUSSalesTableActions`: `confirmSalesOrder`, `reservSalesOrder`, `undoReservSalesOrder`, `postSalesOrderPackingSlip`, `releaseToWarehouse`, `cancel`, `cancelLine(_salesId, _lineNum)`; recebem `_salesId` | `releaseToWarehouse` em produção desde 2026-09-17; `cancel`/`cancelLine` em todos desde 2026-10-15 | `releaseToWarehouse` responde 204 nos três casos. `reservSalesOrder` falhou em toda OV testada no DEV. Recusa por bloqueio vem com texto no TST/DEV-03 e **muda (204) na produção**. OV com item duplicado: só pela tela | painel-cotacoes |
| `FUSWHSWaveTables.processWave` (coleção, `{"_waveId": ...}`) | XP; produção desde ~2026-11-03 | 200 em ~1 s e enfileira "Executar Onda"; não tira onda de Retenção (liberar pela tela) | painel_logistica |
| `FUSPlannedTransferOrders.ProcessTransferOrders` (coleção) | produção (painel-cotacoes) e XP | ver OT planejada | painel-cotacoes; painel_logistica |
| `MasterPlanningHeaders.planningProcess` (coleção, com `$filter` por PlanId, lotes de 10) | XP/TST | ver OP via plano mestre | painel-demandas-compras |
| `FUSFiscalReceiptHeader.processProductReceipt` | sem registro de ambiente | citada como existente | Painel-Qualidade (levantamento do `$metadata`) |
| `FUSInventQualityOrderTableActions`: `reopen(_qualityOrderId)`, `changeStatus(_qualityOrderId, _newStatus)` | **só fus-dev e fus-tst**; não no FUSXP nem na produção (2026-10-26) | `changeStatus Fail` não preenche "Validado em/por" e não libera o bloqueio, e o `reopen` seguinte dá 400; `reopen` de OQ Fail sem estoque é no-op silencioso. Parceiro disse que vai corrigir. Atrás da flag `ACOES_DE_STATUS_DA_OQ` (desligada) | Painel-Qualidade |
| Botão "Copy results" (`FUSQualityOrderCopyResults`) | produção | procura OQ aprovada do mesmo item + lote; **não clicar pelo MCP (grava)** | Painel-Qualidade |

**Não existe action** (2026-10 e 2026-11) para: validar/reprovar/reabrir OQ fora dos ambientes do parceiro; trocar status ou localização de estoque e lançar diário de estoque; lançar diário de preço; liberar bloqueio de crédito; gravar fabricação/validade/aviso do lote; ler se uma OV está reservada (Painel-Qualidade; painel-cotacoes; site_hubfinanceiro). `api_find_actions` do MCP do Claude volta vazio até para `SalesOrder`: a prova é o `$metadata` e o `/api/services` (Painel-Qualidade).

## DMF (Data Management Framework)

**Quando:** a entidade não tem OData gravável, ex.: `InventQualityTestGroupTestAssignmentEntity` (linhas Mín/Máx/Padrão do grupo de teste) e "Quality order creation policies V2" (engenharia_produto).

**Fluxo** (base `<resource>/api/services/DMFService/DMFService/`) (site_faturamento; engenharia_produto):
1. Gerar pacote zip (1 CSV ou 1 XLSX, conforme o `SourceFormat` do Data Project).
2. `GetAzureWriteUrl` → PUT no blob com `x-ms-blob-type: BlockBlob`.
3. `ImportFromPackage` com `definitionGroupId` = **nome** do Data Project (não o GUID), `legalEntityId`, `execute`, `overwrite`.
4. Polling `GetExecutionSummaryStatus` (5 s, teto 600 s) → `GetExecutionErrors`.

Regras: o Data Project (mapeamento CSV → entidade) é criado **antes** pelo time funcional; valores já no formato do D365 (datas `1900-01-01 00:00:00`/`2154-12-31 23:59:59`, decimais com 6 casas); um import por job. Status desconhecido conta como não-sucesso. Os status terminais e o formato de `GetExecutionErrors` estão a confirmar no sandbox. Um erro de validação do mapeamento (FF004) pausou "Grupos de Teste" em produção aguardando o parceiro (engenharia_produto).

## `/mcp` do D365: gravar pela tela quando não há action

O servidor MCP do próprio D365 (`POST <resource>/mcp`, JSON-RPC) opera os formulários do lado do servidor: abre, preenche, clica e salva, com a mesma regra de negócio da pessoa (site_hubfinanceiro; Painel-Qualidade, 2026-11-04).

- Protocolo: `initialize` → notificação `notifications/initialized` → `tools/call`; `Accept: application/json, text/event-stream`; enviar o `mcp-session-id` do initialize em toda chamada; o resultado útil vem em `result.content[0].text` como string de JSON; `isError` = erro. Timeout 180 s (site_hubfinanceiro).
- Aceita o token client-credentials do sistema, desde que o client esteja em "Allowed MCP clients" naquele ambiente. Existe no FUSXP e na produção; DEV 01 e TST dão 404 (painel_logistica, 2026-09-25).
- As ferramentas `form_*` agem sobre o formulário **ativo** da sessão: uma sessão por sequência e serializar as chamadas (site_hubfinanceiro).
- Armadilhas: o diálogo lembra o último filtro (clicar Redefinir); nomes de controle `FldN_1` mudam entre aberturas (achar pelo rótulo); fechar diálogo = clicar Cancel; o OK de operação em lote abre `SysOperationSandboxForm` e é preciso clicar `__TimerForAsyncTaskPolling` até concluir; os rótulos vêm no idioma da conta (mudou o idioma, a automação falha sem trocar nada); filtrar a grade de novo apaga as marcas, `LoadNextPage` mantém (Painel-Qualidade; site_hubfinanceiro).
- Salvaguarda que funciona: conferir o resumo do filtro e a estimativa de registros antes do OK, cancelar em qualquer surpresa, e reler depois. Custo: ~30 chamadas e 12 a 31 s por troca de status (Painel-Qualidade).
- Usos provados: troca de status de estoque (Painel-Qualidade, sandbox 2026-11-04); liberar bloqueio de crédito, com lançamento o 1º OK só abre a próxima tela e quem grava é o 2º (site_hubfinanceiro, XP 2026-08-27); diário CIELO e marcação de notas (site_hubfinanceiro); criar e liberar onda em Retenção (painel_logistica, 2026-10-14).
- Antes de pedir action ao parceiro para algo que uma tela já faz, teste o `/mcp` (Painel-Qualidade).

## Bloquear o Claude de gravar

Decisão de cada projeto (ver `SKILL.md`). Modelo: o `permissions.deny` do `.claude/settings.json` do Painel-Qualidade, que bloqueia as ferramentas de escrita do D365-ERP-MCP. Nesse projeto a exceção registrada é gravação de teste pelo `/mcp` no sandbox, só com ok explícito do usuário e nunca na produção (Painel-Qualidade, 2026-11-04).
