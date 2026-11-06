# Fichas dos projetos (retrato de 06/11/2026)

Retrato extraído da VM em 06/11/2026, só por leitura. Confira na VM antes de decidir porta, prefixo ou branch. Convenções desta página:

- Repositório: `suportefusopar/<nome>` no GitHub.
- "Banco" é o nome do banco, sem host. Os bancos Postgres ficam todos no mesmo servidor do parque.
- Autores por nome; `suportefusopar` é a conta compartilhada do time e aparece em todos.
- "a confirmar" = a fonte marca como incerto ou não leu.

## Resumo por assunto

- Grava no D365: engenharia_produto, painel-cotacoes, painel-demandas-compras, painel_logistica, kanban, site_hubfinanceiro, OrdensQualidade, guardiao-nfe (recibo, atrás de flag), site_automacoes.
- Lê a réplica `fusopar_bi`: kanban, faturamentos-mensais, painel-cotacoes, painel-demandas-compras, painel_logistica, OrdensQualidade, site_hubfinanceiro, queries-michael. Quem a alimenta: dashbord-Azure_Lake.
- Sefaz: guardiao-nfe (DFe e manifestação), site_faturamento e site_automacoes (MDF-e).
- TOTVS RM: site_rh e cafedirecao.
- Login Entra com MSAL: a maioria; Auth.js: site_rh e engenharia_aplicacao.
- Origem por cópia do hub (site_automacoes): site_hubfinanceiro, site_faturamento, engenharia_produto, site_controladoria. O "núcleo" (`auth/`, `db.py`, `d365/`) é cópia, não biblioteca: correção vale em todos os repositórios.

---

## 1. cafedirecao (Café com a Direção)
- **Para quê / setor:** gestão do programa Café com a Direção (elegibilidade, sorteio por setor, presença, relatórios). RH.
- **Repositório / branch:** `suportefusopar/cafecomdirecao`, `main`.
- **Execução:** systemd `cafedirecao`. Sem dev separado.
- **Banco:** Postgres próprio (nome a confirmar).
- **Fontes:** TOTVS RM (funcionários, leitura). Não toca o D365.
- **Grava no D365:** não.
- **Autenticação:** Entra com MSAL no navegador e validação pelo Graph no backend, cookie assinado; papéis visualizador, RH e administrador.
- **Testes/CI:** pytest, sem CI.
- **Autores:** só a conta suportefusopar (1 commit).

## 2. dashbord-Azure_Lake (Monitor-Sincronizacao, "Fusopar BI")
- **Para quê / setor:** replica o D365 (Synapse Link, Azure Data Lake) para o Postgres `fusopar_bi`, com dashboard de monitoramento, validação contra o OData e importadores de planilha. TI/BI; é a fonte de vários outros projetos.
- **Repositório / branch:** `suportefusopar/Monitor-Sincronizacao`, `main`.
- **Execução:** cron (`@reboot` mais watchdog a cada 5 min, mais centenas de linhas de carga por entidade). Não é systemd nem pm2. Sem dev separado.
- **Banco:** `fusopar_bi` (grava: carga completa e upsert).
- **Fontes:** Azure Blob (CSV do Synapse Link), D365 OData de produção (enriquecimento e conferência), planilhas do servidor de arquivos.
- **Grava no D365:** não.
- **Autenticação:** chave de API por cabeçalho; login Microsoft documentado via skill `fusopar-login`.
- **Testes/CI:** scripts de validação soltos, sem CI.
- **Autores:** suportefusopar, Lucas Prestes Tochetto.

## 3. engenharia_aplicacao (+ engenharia_aplicacao-dev)
- **Para quê / setor:** relatórios técnicos de visita (revisão humana, DOCX/PDF, IA que sugere redação). Engenharia de Aplicação.
- **Repositório / branch:** `suportefusopar/Engenharia_aplicacao`; `master` na VM (o CI filtra `main`); a pasta dev está em `dev-trabalhos-clientes-cadastros`.
- **Execução:** docker compose atrás do nginx (único em Docker); dev em docker/pm2.
- **Banco:** `engenharia_aplicacao`; também MinIO (arquivos) e Redis (sinal de jobs).
- **Fontes:** banco próprio e IA. D365 e BI: não citados (a confirmar).
- **Grava no D365:** não identificado (a confirmar).
- **Autenticação:** Auth.js com Entra (não é MSAL.js).
- **Testes/CI:** Vitest, ESLint, tsc, pytest e ruff; CI no GitHub.
- **Autores:** Pietro Vasconcelos Pedrozo, suportefusopar, Paulo Pedrozo.

## 4. engenharia_produto (+ engenharia_produto_dev)
- **Para quê / setor:** cadastro de itens no D365 (itens, estojos, hastes, kits, item modelo), catálogo CATP do Siscomex, grupos de teste, demandas com o Painel de Compras. Engenharia de Produto. Saiu do hub em 30/09/2026.
- **Repositório / branch:** `suportefusopar/engenharia-produto`, `main`. A pasta dev é um clone separado.
- **Execução:** systemd `engenharia-produto` e `engenharia-produto-dev`; `deploy.sh` com testes antes do restart e rollback.
- **Banco:** Postgres `engenharia_produto` (schema).
- **Fontes:** D365 OData e DMF, Graph, Painel de Compras.
- **Grava no D365:** sim, em produção (produtos, itens, listas de materiais via DMF).
- **Autenticação:** Entra com MSAL; acesso por lista de contas (admin/usuario) com trava contra perda de acesso do admin inicial.
- **Testes/CI:** pytest com D365, Postgres e Painel travados; sem CI.
- **Autores:** suportefusopar, Martin-Fusopar, Martin Welter.

## 5. faturamentos-mensais
- **Para quê / setor:** painéis de faturamento, clientes, cotações, ordens, TVs, Criador de Cards e Painel Vendas (com notificações por WhatsApp). Comercial/Vendas e Direção.
- **Repositório / branch:** `suportefusopar/faturamentos-mensais`, `main`; dev em pasta própria.
- **Execução:** cron `@reboot` mais watchdog (5 min) e atualização de dados 11 vezes ao dia. Sem systemd.
- **Banco:** réplica `fusopar_bi` (leitura); permissões, comissões e metas em arquivos JSON no disco.
- **Fontes:** `fusopar_bi`, D365 via coletores, histórico de 2024 fora da réplica.
- **Grava no D365:** não identificado; grava WhatsApp, e-mail e arquivos locais.
- **Autenticação:** login Microsoft com sessão no servidor; permissões em JSON; TVs sem login por lista de rotas públicas.
- **Testes/CI:** pytest e `node --test`; sem CI.
- **Autores:** suportefusopar, Martin Welter, Martin-Fusopar.

## 6. guardiao-nfe (Captura-XML, Guardião NFe)
- **Para quê / setor:** captura e acompanhamento de NF-e, NFS-e e CT-e (Sefaz), conferência e recibo no D365, manifestação automática. Fiscal/Recebimento.
- **Repositório / branch:** `suportefusopar/Captura-XML`, `main`; dev em pasta própria (branch `feat/redesign-guia-v23`).
- **Execução:** cron `@reboot` com `start.sh` e watchdog (5 min), mais várias chamadas por cron à API local (ingestão a cada 5 min, varredura, manifestação). Existe unit systemd no repositório, mas ela não está na lista de serviços.
- **Banco:** `XML_hub`. Dev e prod usam o mesmo banco, o mesmo certificado e o mesmo Graph (decisão documentada).
- **Fontes:** Sefaz (certificado A1), D365 OData, Graph (e-mail), SEFAZ de São Paulo (NFS-e).
- **Grava no D365:** sim, o recibo, atrás de feature flag (dev e prod). Grava também manifestação na Sefaz e e-mail.
- **Autenticação:** sessão validada pelo Graph e chave de API para o cron; papéis e telas por pessoa.
- **Testes/CI:** testes de acesso e isolamento; sem CI.
- **Autores:** suportefusopar, Martin Welter, Martin-Fusopar.

## 7. kanban
- **Para quê / setor:** painel Kanban (cadastro, giro, prateleira 3D, cotações, monitoramento). Logística, Compras e Comercial.
- **Repositório / branch:** `suportefusopar/kanban`, `main`.
- **Execução:** cron watchdog (5 min) e `start.sh`; jobs de sincronização só em produção. O dev novo roda no PC do Martin; o dev antigo ainda está no ar na VM.
- **Banco:** `painel_kanban` (grava; o dev usa só outro schema) e `fusopar_bi` (leitura).
- **Fontes:** D365 OData, `fusopar_bi`, histórico JSON do dashbord-Azure_Lake.
- **Grava no D365:** sim, cotações (flag de produção).
- **Autenticação:** Microsoft com MSAL e validação de tenant e aplicativo no backend.
- **Testes/CI:** nenhum teste automatizado e nenhum CI (documentado).
- **Autores:** suportefusopar, Martin Welter, Martin-Fusopar.
- **Regra:** proibido editar ou commitar direto na pasta de produção.

## 8. OrdensQualidade (+ OrdensQualidade-dev) = Painel de Qualidade
- **Para quê / setor:** consulta de Ordens de Qualidade do D365 e lançamento de medições; Contenção, Bloqueios, status automático do estoque, cópia de resultados, fotos. Inspetores e analistas de Qualidade.
- **Repositório / branch:** `suportefusopar/painel-ordens-qualidade`; produção em `main`, dev em `develop`.
- **Execução:** systemd `ordens-qualidade` e `ordens-qualidade-dev`; o dev publica sozinho por cron a cada 2 min; produção pela skill `deploy`.
- **Banco:** Postgres próprio e réplica `fusopar_bi` (leitura).
- **Fontes:** D365 OData com token de aplicativo, MCP oficial de formulários, `fusopar_bi`.
- **Grava no D365:** sim (medições na ordem). O Claude é bloqueado de gravar por `settings.json`.
- **Autenticação:** Entra com MSAL e papéis; matriz de rotas documentada.
- **Testes/CI:** pytest com Playwright, ruff, vitest, typecheck e build; CI em main e develop.
- **Autores:** Lucas Prestes Tochetto, suportefusopar.

## 9. painel-cotacoes (prefixo /comercial/)
- **Para quê / setor:** cotações, ordens de venda e cadastro de clientes no D365, ordens de transferência, consultor de fixadores, documentos e e-mails. Comercial/Vendas.
- **Repositório / branch:** `suportefusopar/painel_cotacoes`, `main`; dev em pasta própria.
- **Execução:** cron `@reboot` com `start.sh` e watchdog, servidor Waitress; jobs por cron. Deploy automático por runner self-hosted dentro de uma janela de deploy, com hook de testes antes do push.
- **Banco:** `comercial` (próprio) e réplica `fusopar_bi` (leitura).
- **Fontes:** D365 OData, `fusopar_bi`, Graph/SMTP; consome o Guardião NFe.
- **Grava no D365:** sim (cotações, OVs, clientes, OTs).
- **Autenticação:** Entra com MSAL, validação pelo Graph e perfis de acesso.
- **Testes/CI:** pytest e `node --test`; só o workflow de deploy.
- **Autores:** só suportefusopar.

## 10. painel-demandas-compras (dev) e painel-demandas-compras-prod
- **Para quê / setor:** Vendas pede cotação ao Compras, que responde preços e prazos por e-mail; também item externo, hastes, frete, sync de OPs, cotação inox. Vendas, Compras e administrador.
- **Repositório / branch:** `suportefusopar/Demandas-Compras`; dev em `develop`, produção em `main`.
- **Execução:** sem systemd nem pm2: scripts de início e watchdogs por cron. Deploy da produção automático por runner self-hosted; dev manual.
- **Banco:** `painel_cotacoes`; dev e prod compartilham as tabelas de referência (5 tabelas têm sufixo de produção). Também `fusopar_bi`.
- **Fontes:** D365 OData, `fusopar_bi`, Graph (e-mail), sincronizações por shell.
- **Grava no D365:** sim (ordens de produção).
- **Autenticação:** Entra com MSAL; todo pedido valida o token e consulta a tabela de solicitantes (administrador, vendedor, comprador).
- **Testes/CI:** CI com build do frontend e testes do backend.
- **Autores:** suportefusopar, Martin Welter, Martin-Fusopar.
- **Nota:** o CLAUDE.md é longo (diário de decisões, em inglês).

## 11. painel_logistica
- **Para quê / setor:** painel de TV/kiosk de logística (pedidos a expedir, atrasos, remessas), liberação de onda, OTs automáticas, etiquetas ZPL. Logística/Expedição.
- **Repositório / branch:** `suportefusopar/painel_logistica`, `main`; dev em pasta própria.
- **Execução:** pm2 (estático e refresh) mais cerca de 15 linhas de cron (PowerShell e Node); `deploy.sh` com testes e rollback.
- **Banco:** `fusopar_bi` (histórico, leitura); feeds em JSON no disco.
- **Fontes:** D365 OData (leitura na maioria), `fusopar_bi`.
- **Grava no D365:** sim (liberar onda e OTs automáticas). Trava de ambiente por arquivo de configuração.
- **Autenticação:** Entra por popup MSAL; `usuarios.json` fora do git; TV por link sem login.
- **Testes/CI:** `node --test`; sem CI.
- **Autores:** suportefusopar, Ana Carolina Peliciolli.

## 12. promocoes-varejo (+ promocoes-varejo-poa)
- **Para quê / setor:** TV do balcão com promoções e vídeos, mais administrativo. Varejo de Caxias e de Porto Alegre (mesmo repositório, duas instâncias).
- **Repositório / branch:** `suportefusopar/fusopar-painel-varejo`, `main`.
- **Execução:** cron `@reboot` com watchdog; sem systemd porque o usuário do parque não tem sudo sem senha. Sem dev.
- **Banco:** nenhum; dados em arquivos JSON.
- **Fontes:** só arquivos locais. Não lê D365 nem BI.
- **Grava no D365:** não.
- **Autenticação:** Entra; o administrativo exige o setor (varejo, varejo-poa ou ti) pelo departamento do Entra; a TV é pública.
- **Testes/CI:** não identificados.
- **Autores:** Lucas Prestes Tochetto, suportefusopar.

## 13. queries-michael
- **Para quê / setor:** migração das queries VBA do Excel de BI do Michael para o Postgres `fusopar_bi`. BI/Controladoria.
- **Repositório / branch:** `suportefusopar/queries-michael`, `main`.
- **Execução:** não roda; só repositório (cron busca as tags de hora em hora; a tela "Queries do BI" do monitor lê a tag de entrega mais nova).
- **Banco:** `fusopar_bi`, somente leitura.
- **Fontes:** `fusopar_bi`.
- **Grava no D365:** não (escrita do MCP bloqueada em `settings.json`).
- **Autenticação:** não se aplica.
- **Testes/CI:** script de conferência; sem CI.
- **Autores:** Lucas Prestes Tochetto.

## 14. site_automacoes (hub-automacoes / Portal Fusopar)
- **Para quê / setor:** hub de automações de vários setores (Compras, Faturamento, Controladoria, Financeiro, RH, Vendas, TI). Origem por cópia de engenharia_produto, site_faturamento, site_controladoria e site_hubfinanceiro.
- **Repositório / branch:** `suportefusopar/hub-automacoes`, branch `producao` (não `main`); dev em pasta própria.
- **Execução:** systemd `site-engenharia` (nome legado) e `site-hub-dev`; `deploy.sh` com testes e rollback.
- **Banco:** `Sites`.
- **Fontes:** D365 OData e MCP, planilhas, Sefaz (MDF-e), Serasa.
- **Grava no D365:** sim; grava também na Sefaz.
- **Autenticação:** Entra com MSAL; acesso por departamento do Entra mapeado em setor, mais exceções por conta.
- **Testes/CI:** pytest com Postgres e D365 travados; sem CI.
- **Autores:** Pietro Vasconcelos Pedrozo, suportefusopar, trabalhadorspader-hub.

## 15. site_controladoria
- **Para quê / setor:** NFS-e e retenções, I.R. fornecedor, FCI (padrão e casos de OV), histórico. Controladoria. Saiu do hub em 28/10/2026.
- **Repositório / branch:** `suportefusopar/site_controladoria`, `main`.
- **Execução:** systemd `site-controladoria` e `site-controladoria-dev`; `deploy/instalar.sh` instala unit e nginx.
- **Banco:** `Sites`, compartilhado entre dev e prod (liberar acesso no dev libera na prod).
- **Fontes:** D365 OData (leitura).
- **Grava no D365:** não; grava só o histórico no Postgres.
- **Autenticação:** Entra com MSAL; lista de contas (usuario/admin) com trava do admin inicial.
- **Testes/CI:** pytest; sem CI.
- **Autores:** só suportefusopar (repositório novo).

## 16. site_faturamento
- **Para quê / setor:** manifesto de carga a partir das NF-e de saída, emissão e encerramento de MDF-e, DANFE/DAMDFE, cadastro de frota. Faturamento/Expedição fiscal. Saiu do hub em 10/09/2026.
- **Repositório / branch:** `suportefusopar/site-faturamento`, `main`.
- **Execução:** systemd `site-faturamento` e `site-faturamento-dev`; `deploy.sh`.
- **Banco:** `Sites`.
- **Fontes:** D365 OData e DMF, Sefaz (certificado A1).
- **Grava no D365:** não identificado; grava MDF-e na Sefaz e e-mails.
- **Autenticação:** Entra com MSAL; lista de contas (usuario/admin).
- **Testes/CI:** pytest; sem CI.
- **Autores:** Pietro Vasconcelos Pedrozo, suportefusopar.

## 17. site_hubfinanceiro (hub-financeiro)
- **Para quê / setor:** crédito e cobrança (painel de crédito Serasa, lista de bloqueio, clientes sem faturamento, devoluções, diários de cartões, extratos). Financeiro. Extraído do hub em 03/09/2026.
- **Repositório / branch:** `suportefusopar/hub-financeiro`, `main`.
- **Execução:** systemd `site-hubfinanceiro` e `-dev`; crons de avaliação de contas novas e cobrança; `deploy.sh` próprio.
- **Banco:** `Sites`, `fusopar_bi` (leitura) e o banco do n8n (algumas tabelas escritas por workflow do n8n).
- **Fontes:** D365 OData e MCP, `fusopar_bi`, Serasa, Bradesco, Banco do Brasil (em homologação, dados fictícios), Cielo.
- **Grava no D365:** sim (liberação de crédito e diário CIELO), com guardas de ambiente desligadas por padrão.
- **Autenticação:** Entra com MSAL; departamento em setor mais exceções por conta.
- **Testes/CI:** pytest; CI no GitHub (frontend e backend).
- **Autores:** suportefusopar, trabalhadorspader-hub, LuisFelipeSpader.

## 18. site_rh (+ site_rh-dev) = Portal RH
- **Para quê / setor:** gestão de pessoas (estrutura, PLR, avaliações, metas, ponto, EPI, treinamentos, férias, avisos). RH, gestores, colaboradores; Diretoria só leitura. É a origem visual do "padrão Portal RH".
- **Repositório / branch:** `suportefusopar/site-rh`; produção em `main`, dev em `dev`.
- **Execução:** systemd `site-rh` (Next.js) e `site-rh-dev`, mais 6 timers systemd (sincronizações e avisos); `deploy/deploy.sh` com `rollback.sh`.
- **Banco:** `SiteRH` (schema `rh`); dev em `site_rh_dev`.
- **Fontes:** TOTVS RM (sincronização diária de madrugada). Não usa o D365.
- **Grava no D365:** não; grava no próprio banco e em e-mail (no dev os e-mails são desviados).
- **Autenticação:** Entra com Auth.js; papéis RH, gestor, colaborador, diretoria e admin, com escopo.
- **Testes/CI:** vitest e tsc; sem workflow no GitHub.
- **Autores:** suportefusopar, Pietro Vasconcelos Pedrozo, Pietro-fusopar.

---

## Cópias -dev e -poa (anotações)

- Dev em `/dev` ao lado da produção, mesmo repositório: faturamentos-mensais, guardiao-nfe, kanban (antigo), painel-cotacoes, painel_logistica, hub-automacoes, hub-financeiro, site-controladoria, site-faturamento, site-rh (cópia antiga).
- Dev como pasta irmã: engenharia_produto_dev, engenharia_aplicacao-dev, OrdensQualidade-dev, site_rh-dev.
- Demandas: duas pastas completas (dev e prod) no mesmo repositório.
- promocoes-varejo-poa é Porto Alegre, mesmo commit do de Caxias, outra porta e outro prefixo.
- Também há pastas de trabalho (viabilidade-paridade, painel-compras-aplicacao, engenharia-aplicacao-integracao-compras, dashbord-layout-novo), mais de 20 worktrees `wt-*` e dezenas de pacotes `backup-*.tgz` soltos na pasta do usuário.

## Também na VM, sem ficha

Citados na fonte, sem ficha por não terem sido lidos:

- painel-hub (systemd `painel-hub`, Node, porta 4001, prefixo `/painel-hub/`).
- painel_cipa (porta 8780, prefixo `/cipa/`).
- fusopar-api (RAG, uvicorn, porta 8002, systemd).
- Bots em pm2: bot_controladoria, bot-rh, bot-varejo; também item-externo-agendador (pm2).
- `Automacao Python/*` (scripts por cron).
- n8n, cielo-edi, bradesco-extrato.
- fusopar-design-system, fusopar-react-projeto, fusopar-mcp.
