# Em aberto: para os donos dos projetos revisarem

Cada item diz o que diverge ou falta provar, **quem confirma** (o dono do projeto que é fonte) e **por que importa**. Enquanto um item estiver aberto, o corpo da skill traz só o consenso. Ao resolver: corrija o arquivo de referência e apague o item daqui, num PR no `fusopar-ia` que siga a regra de versão do CLAUDE.md de lá (versão nova no `plugin.json` e entrada no `CHANGELOG.md`).

## A. Contradições entre projetos

| # | O que diverge | Quem confirma | Por que importa |
|---|---|---|---|
| A1 | **Busca parcial no servidor.** Painel-Qualidade: "não prometa busca parcial" (contains/startswith dão 400). painel_logistica, guardiao-nfe e engenharia_produto: curinga `campo eq '*texto*'` funciona (CustomersV3, MasterPlanningHeaders, itens `SZ.*`). Ninguém testou o curinga nas entidades de qualidade | painel_logistica, guardiao-nfe, engenharia_produto (em quais entidades e com que custo); Painel-Qualidade (testar em `QualityOrderHeaders`) | Muda a regra de ouro 2 e evita que um projeto copie a réplica só para busca por pedaço |
| A2 | **Mesmo app registration em produção e sandbox?** kanban, painel_logistica, site_faturamento, guardiao-nfe e Painel-Qualidade usam o mesmo nos dois. painel-demandas-compras diz que "a de produção não autentica" no sandbox e que cada ambiente exige app/usuário próprio | painel-demandas-compras; kanban | Define se a separação de ambientes pode depender da credencial ou precisa de trava no código |
| A3 | **`cross-company`.** painel-cotacoes: sem ele, o sandbox devolvia lista vazia para qualquer entidade e a escrita falhava ("No resources were found..."). Painel-Qualidade: com ou sem, mesmo total. O cliente dos sites nunca manda `cross-company` | painel-cotacoes; Painel-Qualidade; site_faturamento | Provavelmente depende da empresa padrão do usuário D365 de cada app; se for isso, a skill pode mandar conferir esse cadastro em vez de sempre usar `cross-company` |
| A4 | **`$top` e paginação.** Painel-Qualidade: com `$top` explícito o D365 deixa de devolver `nextLink`. guardiao-nfe: `$top=10000` + `$skip` foi aceito | Painel-Qualidade; guardiao-nfe | Decide se a recomendação é "nunca `$top` em consulta que pagina" ou "`$top`+`$skip` com `$orderby` estável" |
| A5 | **Retry de 5xx em leitura.** Painel-Qualidade repete 5xx nas leituras. painel_logistica: 500 não é transitório (é erro de X++), só 502-504 | Painel-Qualidade; painel_logistica | Retry de 500 em leitura atrasa a resposta e soma carga no D365 sem ganho |
| A6 | **Tamanho seguro do filtro.** painel-cotacoes mediu teto de 2048 caracteres (45 `or` = 404). guardiao-nfe manda 40 chaves de 44 dígitos (~3,2 KB) "bem abaixo de qualquer limite" | guardiao-nfe; painel-cotacoes | Ou o guardião envia por outro caminho (`params=`?), ou o teto varia por entidade/ambiente; a regra de ouro 4 depende disso |
| A7 | **Dois limites de URL.** site_hubfinanceiro: "Uri scheme is too long" com ~1000 caracteres e data depois do `or`. painel-cotacoes: 404 mudo acima de 2048. Nenhum cita o outro | site_hubfinanceiro; painel-cotacoes | Confirmar que são limites distintos (parser OData × IIS) para a skill orientar os dois |
| A8 | **Tamanho de lote de `or`.** Em uso: 5, 10, 15, 20, 35, 40. Painel-Qualidade mede custo por tempo (5 por consulta em campo não único); painel-cotacoes por tamanho de URL (35) | todos os donos citados | Não há número recomendado único; falta saber se o custo depende do índice do campo |
| A9 | **Frescor da réplica.** Cron de 2 em 2 h e 41 entidades 1x/dia (dashbord-Azure_Lake); `custinvoicejour` 90 min (site_hubfinanceiro); OV ~3h30 (painel-cotacoes, 2026-09-24); "alguns minutos" (guardiao-nfe); OQ 1x/dia em 2026-09-16 e minutos em 2026-10-30, com parada de 2026-10-27 a 2026-10-30 (Painel-Qualidade) | dashbord-Azure_Lake | Uma tabela "entidade → frequência" do dono da carga substituiria todas as medições soltas |
| A10 | **Carga do saldo `FUSInventOnHandEntityByLPEntity`.** Painel-Qualidade infere TRUNCATE + recarga 1 a 2 vezes por dia (59,6 mi inserções, 0 updates); dashbord-Azure_Lake diz que tabelas OData são full reload e o cron padrão é de 2 h | dashbord-Azure_Lake | Saldo lido no meio de uma recarga volta vazio; sem frequência e carga atômica, ninguém pode usar a réplica para decisão de estoque |
| A11 | **Autenticação do dashbord-Azure_Lake.** O levantamento dos projetos lê `D365_CLIENT_SECRET` em `tools/compare_pg_vs_odata.py` (client credentials); o guardiao-nfe diz que copiou dele o grant `password`; o Painel-Qualidade registra o BI e o pipeline como ROPC | dashbord-Azure_Lake | Saber quais sistemas dependem de senha de conta (rotação, bloqueio) |
| A12 | **`FUSFiscalDocumentInfos` existe em produção?** site_faturamento: só no TST. guardiao-nfe lê na produção desde 2026-08-18 (701 entradas em 5,8 s em 2026-10-26); site_controladoria usa com resource de produção | site_faturamento | O comentário do faturamento parece obsoleto; se for, o faturamento pode deixar de depender do TST, que estava fora do ar em 2026-11-03 |
| A13 | **`processWave`.** DEV 01 (2026-09-22): roda o job e não libera. XP (2026-10-14): Created → Executing → Released; não tira de Retenção | painel_logistica | Confirmar que a diferença é estado da onda (Created × Held) e não ambiente |
| A14 | **O D365-ERP-MCP do Claude é o mesmo servidor `/mcp` que os sistemas usam?** O levantamento dos projetos diz que é distinto do `mcp.py`; o Painel-Qualidade registra que o `/mcp` se identifica como "Dynamics 365 ERP MCP Server" e oferece as mesmas ferramentas `form_*`/`api_invoke_action` | site_hubfinanceiro; Painel-Qualidade | Se for o mesmo servidor, o bloqueio de escrita no Claude e o "Allowed MCP clients" valem para os dois, e o que se prova num vale no outro |
| A15 | **Reservar.** painel-cotacoes: `reservSalesOrder`/`undoReservSalesOrder` falharam em toda OV do DEV ("Nenhum registro foi selecionado"). painel-demandas-compras reserva OT por PATCH de `IsAutomaticallyReserved`. Objetos diferentes (OV × OT) | painel-cotacoes (com o parceiro) | Saber se a action de reserva de OV é usável em produção ou se há bug de X++ |
| A16 | **Liberar bloqueio de crédito.** painel-cotacoes conclui que nenhuma entidade/action gravável libera e que só a tela reavalia as regras ao salvar (hipótese dele); site_hubfinanceiro libera pela tela via `/mcp` | painel-cotacoes; site_hubfinanceiro | Compatíveis; confirmar a hipótese fecha a questão "por que não PATCH" |
| A17 | **Enum `Direction` no guardiao-nfe.** Funções novas filtram com nome qualificado no servidor (2026-10-26); funções antigas filtram em Python alegando 400 | guardiao-nfe | Limpeza: o qualificado funciona e a varredura em Python custa mais |
| A18 | **Destino das OPs no painel-demandas-compras.** Comentários dizem TST; código e `CLAUDE.md` dizem FUSXP desde 2026-10-13 | painel-demandas-compras | Comentário desatualizado engana quem copia o código |

## B. Divergências internas do Painel-Qualidade (documentos desatualizados)

| # | O que diverge | Quem confirma | Por que importa |
|---|---|---|---|
| B1 | `docs/authentication.md`, `docs/dynamics-odata.md`, `PRODUCT.md` e `app/config.py` dizem que o acesso ao D365 é só app-only; a gravação usa token do usuário desde 2026-09-30 | Painel-Qualidade | Quem copia o padrão a partir desses docs não vê o fluxo delegado |
| B2 | `docs/testes-qualitativos-e-validacao.md` diz que fechar a OQ pelo painel não tem caminho; caiu em 2026-09-29/30 (token do usuário) | Painel-Qualidade | Idem |
| B3 | Ordem já validada × nunca validada (2026-09-17 × 2026-09-25/28); a causa raiz de 2026-09-29 (trabalhador do usuário da sessão) resolve | Painel-Qualidade | Resolvido na fonte; falta corrigir o texto antigo |
| B4 | `PRODUCT.md` e `app/config.py`: réplica "atualiza 1x por dia"; medição de 2026-10-30: minutos, com paradas | Painel-Qualidade; dashbord-Azure_Lake | Ver A9 |
| B5 | `PRODUCT.md`: réplica "nunca serve para ordens"; o uso real busca número de OQ e autoria nela (o que a tela mostra continua vindo do D365) | Painel-Qualidade | Texto mais restrito que o uso |
| B6 | `FUSOriginalInventBatchId`: hipótese "lote-pai de fracionamento" refutada para o lote da OQ, mas a cadeia funciona partindo do lote consumido (conferido em 2026-09-24) | Painel-Qualidade | Resolvido na fonte |
| B7 | Exemplos de payload em `docs/dynamics-odata.md` usam valores fictícios (`Pending`, `Item`, `QO-...`); reais são Open/Fail/Pass, Inventory/Production, `OQ-0290...` | Painel-Qualidade | Exemplo copiado gera 400 |
| B8 | Contagem de actions no `$metadata` varia (447 a 473) por data e ambiente | Painel-Qualidade | Não é contradição; o estável é "nenhuma action de qualidade fora de fus-dev/fus-tst" |
| B9 | `docs/limitacoes-da-grid.md` cita linha antiga do timeout em `client.py` | Painel-Qualidade | Referência de linha; comportamento igual |
| B10 | Custo do `or`: 20 termos num `or` = 106 s (2026-09-04) × lotes de 5 = ~0,1 s por lote (2026-09-09) | Painel-Qualidade | Medem coisas diferentes; ver A8 |
| B11 | Reprovada ia para NC até 2026-11-05; desde então vai para Bloqueado. `docs/deployment.md` e `docs/controles-da-qualidade.md` ainda dizem NC | Painel-Qualidade | Texto de configuração (`STATUS_AUTOMATICO`) engana quem lê |

## C. Hipóteses e itens sem prova

| # | O que falta provar | Quem confirma | Por que importa |
|---|---|---|---|
| C1 | Papéis que não são administrador (inspetor, conta de setor) têm permissão OData para gravar `QualityOrderLineResults` e `ItemBatches` com token delegado | Painel-Qualidade (com o administrador do D365) | Todo projeto que gravar com token do usuário cai nisso; a permissão do formulário não garante a do OData |
| C2 | Quem é o trabalhador `0000001` com que o app-only valida no sandbox, e se a produção é igual | Painel-Qualidade (pergunta ao parceiro) | Gravações app-only podem sair com autoria errada |
| C3 | Regra exata do "Validar" do D365 (aprova ordem com linhas Fail ou em branco: 4.275 linhas Fail em ordens Pass desde junho) | Painel-Qualidade (pergunta ao parceiro, X++) | Indicador de qualidade calculado pelo D365 pode não significar o que parece |
| C4 | Efeito de "Include in result" = No (182 linhas usadas à mão) no gatilho e no certificado | Painel-Qualidade (com a Qualidade) | Mesmo motivo |
| C5 | Heurística "qualitativo se alguma linha tem `QualityTestVariableOutcomeId`" (não há campo de tipo de teste) | Painel-Qualidade (com a Qualidade) | Base de qualquer tela de lançamento de resultado |
| C6 | `QualityTestGroupTestAssignmentTestPlans` pode expor o plano de teste pelo OData | Painel-Qualidade | Hoje o plano só vem da réplica ou do DMF |
| C7 | Primeira gravação real de vencimento do lote por um inspetor na produção, e leitura de `ItemBatches` pela conta do painel na produção | Painel-Qualidade | Em produção desde 2026-10-27 sem prova no journal |
| C8 | `/mcp` do D365 na produção: não testado; papel da conta do painel na produção não conferido | Painel-Qualidade; site_hubfinanceiro (já usa na produção?) | O caminho "gravar pela tela" é a saída para tudo que não tem action |
| C9 | Deep insert pelo OData: nenhum projeto testou (o MCP declara que não suporta) | qualquer dono que precise | Evitaria os dois POST sem transação da cotação |
| C10 | `$expand`: nenhum projeto registra uso ou teste | qualquer dono que precise | Hoje todos juntam entidades no cliente, com mais chamadas |
| C11 | DMF: status terminais de `GetExecutionSummaryStatus` e formato de `GetExecutionErrors` "ainda não confirmados em sandbox" | site_faturamento; engenharia_produto | Sem isso, o fail-closed pode marcar sucesso como falha ou o contrário |
| C12 | Regra de escolha "OData para entidade exposta; DMF para entidade sem OData gravável; formulário via `/mcp` para ação sem action nem entidade" é síntese do levantamento, não escrita por nenhum projeto | engenharia_produto; site_hubfinanceiro; Painel-Qualidade | Está no roteiro do `SKILL.md` |
| C13 | Quando o F&O devolve texto e quando cala (204) nas actions de OV; na produção a recusa por bloqueio é muda | painel-cotacoes | Sem regra conhecida, toda action exige releitura |
| C14 | Correção das actions de OQ pelo parceiro (`changeStatus Fail` não libera o bloqueio; `reopen` engole erro) e chegada ao FUSXP; e a pergunta de negócio "OQ reprovada deve manter o estoque bloqueado?" | Painel-Qualidade (com o parceiro) | Define se essas actions entram na tabela de actions publicadas |

## D. Decisões do time

| # | Decisão pendente | Quem decide | Por que importa |
|---|---|---|---|
| D1 | Padronizar client credentials v2 para projeto novo e migrar ROPC/v1 (hoje três fluxos convivem por razão histórica) | TI (donos de guardiao-nfe, painel-demandas-compras, painel_logistica, dashbord-Azure_Lake) | ROPC depende de senha de conta |
| D2 | Um app registration e um usuário D365 por sistema; monitorar no LCS; "Throttling priority mapping"; leitura em massa só pelo Lake (levantamento de 2026-11-04, adiado) | TI | O 429 conta por usuário + app: um sistema pesado derruba gravações de outro que compartilha a conta |
| D3 | Trava de ambiente no código como regra para todo projeto (hoje só alguns têm) | TI | Ver `ambientes.md`, Riscos |
