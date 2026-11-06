# Sandbox × produção

Nomes de ambiente apenas; os hosts ficam na configuração de cada projeto, fora do repositório.

## Ambientes

| Nome | O que é | Uso pelos projetos |
|---|---|---|
| Produção | ambiente oficial, empresa `001` | leitura de todos; gravações liberadas por projeto |
| FUSXP (XP) | sandbox, cópia da produção com dados de datas diferentes (registro de hoje na produção não existe lá) | homologação da maioria (Painel-Qualidade, painel-cotacoes, site_controladoria, painel-demandas-compras, painel_logistica) |
| TST (fus-tst) | ambiente do parceiro | kanban (cadastro de kanban sempre no TST); site_faturamento; guardiao-nfe (recibo); estava fora do ar em 2026-11-03 (kanban) |
| fus-dev, DEV-03, DEV 01 | ambientes de desenvolvimento do parceiro | testar actions novas antes de chegarem ao FUSXP. fus-dev "acorda" devagar (1ª leitura dá timeout) e às vezes está desligado (Painel-Qualidade) |

O D365-ERP-MCP do Claude, nas sessões do Painel-Qualidade, aponta para a **produção** (Painel-Qualidade, 2026-10-19).

## O que muda de um ambiente para outro

| Item | Situação registrada | Procedência |
|---|---|---|
| Actions `FUSSalesTableActions` | chegam em ordem DEV-03 → TST → FUSXP → produção (`releaseToWarehouse`: 2026-09-14 a 2026-09-17); `cancel`/`cancelLine` em todos desde 2026-10-15 | painel-cotacoes |
| `FUSInventQualityOrderTableActions` (reabrir/status da OQ) | só fus-dev e fus-tst (2026-10-26) | Painel-Qualidade |
| `FUSWHSWaveTables` | DEV 01 (2026-09-22) → XP (2026-10-01) → produção (~2026-11-03) | painel_logistica |
| `/mcp` do D365 | só FUSXP e produção (DEV 01 e TST = 404); "Allowed MCP clients" é por ambiente | painel_logistica, 2026-09-25 |
| Extensão `FUSPrimaryContactEmailFUSSendbillingEmail` | só DEV-03 em 2026-10-19 (produção, TST e FUSXP: 400) | painel-cotacoes |
| Itens `COTACAOI`/`COTACAON` | produção desde 2026-10-09; XP desde 2026-10-15 | painel-demandas-compras |
| Status de estoque "Inspeção" | só no sandbox (criado em 2026-11-04) | Painel-Qualidade |
| Amostra da OQ | bloqueada na produção (`BlockingQuantity`, local CQ); **não** bloqueada no sandbox | Painel-Qualidade, 2026-11-05 |
| `ValidatedByWorkerRecId` | devolvido pela produção, não pelo sandbox | Painel-Qualidade |
| OQ de teste | pode ter 0 linhas de resultado no sandbox (a mesma tem 18 na produção) | Painel-Qualidade |
| Recusa por bloqueio em action de OV | com texto no TST/DEV-03; muda (204) na produção | painel-cotacoes, 2026-09-15 |
| `processWave` | no DEV 01 não liberou; na XP Created → Executing → Released | painel_logistica |
| Réplica `fusopar_bi` | só produção, inclusive quando o sistema roda em dev | painel-demandas-compras; Painel-Qualidade |

Antes de usar entidade, campo ou action custom num ambiente, sonde: 200 = tem, 400/404 = não tem; guarde só respostas conclusivas (painel-cotacoes, 2026-10-19).

Sondagem de rede: 404 na raiz do sandbox = ambiente fora do ar (a produção responde 302); não é firewall (Painel-Qualidade, 2026-09-01).

## Como cada projeto separa

| Projeto | Variáveis | Separação |
|---|---|---|
| 5 sites | `D365_RESOURCE` + resources por setor; `HUB_AMBIENTE` (producao/dev) | resource por setor vazio cai no global; `HUB_AMBIENTE` diz quem é a instância, não para qual D365 aponta |
| site_hubfinanceiro | acima + `PERMITIR_LIBERAR_EM_PRODUCAO`, `PERMITIR_REANALISE_EM_PRODUCAO`, `PERMITIR_VENCER_LIMITE_EM_PRODUCAO` (padrão false) | `eh_sandbox(url)` = a URL contém "sandbox"; `HUB_AMBIENTE` obrigatório desde 2026-10-30; tabelas de log com sufixo `_teste` fora de produção |
| site_controladoria | `D365_RESOURCE` | produção × FUSXP; os dois usam o mesmo Postgres |
| site_faturamento | `D365_FATURAMENTO_RESOURCE` | aponta para o TST |
| painel-cotacoes | `D365_ENV_URL`, `PAINEL_AMBIENTE` | dev = FUSXP sempre; `em_producao` compara a URL com a de produção; réplica só vale em produção |
| painel-demandas-compras | `D365_BASE_URL` + credenciais; `D365_OPS_AMBIENTE` (padrão "sandbox") e `D365_OPS_SANDBOX_*`; `PRODUCAO_LANCAMENTO_HABILITADO` | OPs só aceitam host do TST ou do FUSXP, **nunca produção** |
| kanban | `D365_RESOURCE`, `D365_SANDBOX_RESOURCE`, `D365_COTACAO_PRODUCAO` (padrão false) | recusa subir com `PAINEL_AMBIENTE` diferente de producao se `D365_COTACAO_PRODUCAO` estiver ligado |
| guardiao-nfe | `D365_RESOURCE`, `D365_RECEIPT_RESOURCE` | leitura sempre em produção; escrita (recibo) em ambiente de teste, atrás de flag desligada por padrão |
| painel_logistica | `tools/config.json`, `ambiente.json` | desde 2026-10-30, pasta com `ambiente.json` diferente de producao só aceita hosts de sandbox ou dos ambientes de dev do parceiro; arquivo ausente = produção |
| dashbord-Azure_Lake | `D365_RESOURCE` | só produção |
| Painel-Qualidade | `DYNAMICS_BASE_URL`; `APP_ENV` na unit do systemd (não no `.env`) | **sem trava automática** contra host de produção no dev; a defesa é o log de boot com o host. Gravação automática de estoque atrás da chave `STATUS_AUTOMATICO` (padrão false) |

## Riscos

- **Mesma credencial nos dois ambientes.** Vários projetos usam o mesmo app registration em produção e sandbox (kanban, painel_logistica, site_faturamento, guardiao-nfe, Painel-Qualidade). Um `.env` trocado faz o dev gravar na produção sem nenhum erro de autenticação. Se o mesmo app registration funciona nos dois ambientes é ponto em aberto (painel-demandas-compras diz que não).
- **Usuário D365 de serviço compartilhado** entre sistemas: mudança de usuário, papel ou trabalhador para um afeta os outros (Painel-Qualidade).
- **Réplica de produção no dev:** o dev mistura dados de produção (réplica) com dados do sandbox (OData); "não existe no Dynamics" no dev pode ser só isso (Painel-Qualidade).
- **Recusas mudas na produção** que no sandbox vêm com texto: o teste no sandbox não prova a mensagem de erro da produção (painel-cotacoes).

## Regra recomendada

1. Variável explícita de ambiente da instância (`HUB_AMBIENTE`, `PAINEL_AMBIENTE`, `APP_ENV`), definida fora do `.env` quando possível (Painel-Qualidade) e sem padrão (site_hubfinanceiro).
2. **Trava no código:** instância que não é produção recusa host de produção para escrita, por lista de hosts permitidos (painel_logistica; painel-demandas-compras) e recusa subir com combinação incoerente (kanban).
3. Gravação em produção atrás de flag explícita, desligada por padrão (`PERMITIR_*_EM_PRODUCAO` do site_hubfinanceiro, `D365_COTACAO_PRODUCAO` do kanban, `d365_recibo_habilitado` do guardiao-nfe).
4. Log de boot com o host do D365 em uso (Painel-Qualidade).
5. App registration e usuário D365 próprios por sistema (recomendação de 2026-11-04, adiada; Painel-Qualidade).
