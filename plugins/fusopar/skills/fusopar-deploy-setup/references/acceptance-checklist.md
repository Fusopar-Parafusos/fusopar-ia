# Inventário e critérios de aceite

Cada linha recebe `CONFIRMADO` (com a evidência: arquivo, comando, saída resumida), `INFERIDO` (com o raciocínio) ou `NOT_VERIFIED`. Itens marcados **(obrigatório)** em `NOT_VERIFIED` bloqueiam o Gate 2 até o usuário definir.

## Inventário (Gate 0)

| Item | Onde procurar | Estado |
|---|---|---|
| Repositório, dono, branch principal **(obrigatório)** | `git remote -v`, `gh repo view --json` | |
| Plano do GitHub: branch protection / rulesets / environments disponíveis | `gh api .../branches/main/protection`, `.../rulesets`, `.../environments` (403 = indisponível) | |
| Runtimes e versões em produção **(obrigatório)** | `.python-version`, `pyproject`, `package.json#engines`, `Dockerfile`; VM: versão em uso (só leitura) | |
| Gerenciador e lockfile | `requirements*.txt`, `poetry.lock`, `package-lock.json`, `pnpm-lock.yaml` | |
| Comando de testes **(obrigatório)** e quais saem para a rede | `pytest.ini`, `package.json#scripts`, `conftest.py`, mocks | |
| Comando de build | `package.json`, `vite.config`, `next.config`, `Dockerfile` | |
| Processo de produção **(obrigatório)** | systemd (sistema/usuário), cron `@reboot`, watchdog, Compose, PM2 | |
| Porta e proxy | config da app, nginx (só leitura) | |
| Healthcheck **(obrigatório)** e se devolve a versão | rotas da app | |
| Publicação atual | scripts `deploy*`, workflows, runbooks | |
| Runners existentes, labels, usuário de execução | `gh api .../actions/runners`, `ps`/systemd na VM | |
| Migrations | Alembic, Django, Prisma, SQL versionado | |
| Dados persistentes fora do Git | `.gitignore`, pastas `data/`, uploads, SQLite | |
| Dependências externas tocadas em start/deploy | config por **nome de variável** | |
| Rollback possível hoje | script atual; dependências voltam junto? | |
| Duração medida de testes/build/troca | logs de runs, cronometragem local | |
| Horários de uso / janela local diferente do padrão | usuário | |

## Critérios por gate

| Gate | Aceite |
|---|---|
| 0 | inventário completo; nenhum comando de escrita executado; lista de `NOT_VERIFIED` com pergunta ao usuário |
| 1 | plano com diagrama, alternativas e trade-offs, riscos, arquivos, decisões do usuário; aprovação registrada no chat |
| 2 | arquivos só na branch `ci/<assunto>`; nenhum valor de segredo; nenhum caminho/IP/usuário do piloto como padrão |
| 3 | `check_workflow.py` sem BLOCKER/HIGH (ou justificativa aceita); `deploy_window.py --self-test` OK; simulação do executor com os 6 estados observados; `bash -n`/`shellcheck`; `git status` antes/depois |
| 4 | cada recurso com "sim" próprio; runner com identidade dedicada; `sudo -l` conferido; restart do runner sem mudar PID da app; 1 Listener; timer conferido com `systemd-analyze calendar` |
| 5 | horário aprovado dentro da janela; acompanhado até o fim; **depois** do job: versão em execução = SHA, rotas críticas 200, processo pertence ao `<app>.service`; evento `DEPLOYED` no histórico |
| 6 | runbook (operar, pausar, emergência, rollback manual, reinstalar runner), evidências, pendências, data do balanço da 1ª semana |

## Mapa dos critérios da skill

| Critério | Onde é garantido |
|---|---|
| Separada das outras três skills | SKILL.md §Missão (tabela de responsabilidades) |
| Auditoria não modifica produção | Regra 2; Gate 0 somente leitura |
| Nada do Painel obrigatório | Regra 4; exemplos com `<app>`, `<porta>`, `<label-do-app>` |
| Janela modelada | `deploy_window.py` + `--self-test`; ponto de não retorno |
| Riscos do runner | `runner-security.md` |
| Controles com evidência | Gate 3/4/5 acima |
| Rollback sem suposições | `rollback-strategies.md`; migrations nunca revertidas automaticamente |
| Produção só com autorização | Regra 1; Gates 4–5 |
| Preparado × validado × implantado | SKILL.md §Classificação |
| Legível para iniciante | fluxo em diagramas, tabelas "por quê", erros comuns |

## Modelo de relatório final

```text
## Resumo
Projeto, stack, decisão de arquitetura em 2 linhas.

## Estado por gate
| Gate | PASS/FAIL/NOT_VERIFIED | Evidência |

## Entregue
PREPARADO: ...
VALIDADO: ... (como)
IMPLANTADO: ... (observado como)

## Riscos residuais e decisões pendentes do usuário

## Próximo passo (exige autorização: sim/não)
```
