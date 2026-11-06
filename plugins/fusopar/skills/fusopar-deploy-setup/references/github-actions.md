# GitHub Actions: CI, gatilho de deploy e controles do servidor

## 1. Separar CI de deploy

| | `ci.yml` | `deploy.yml` |
|---|---|---|
| Quando | `pull_request` para `main` e `push` na `main` | `workflow_run` do CI concluído na `main` + `workflow_dispatch` |
| Onde | `runs-on: ubuntu-latest` (hospedado pelo GitHub) | `runs-on: [self-hosted, <label-do-app>]` |
| Segredos | nenhum de produção | nenhum: o executor na VM tem os seus |
| Permissões | `contents: read` | `contents: read` (+ `deployments: write` só se usar a API de deployments) |
| Faz | lint, testes, build, verificação de config | **pede** deploy ao executor e mostra o estado devolvido |

Por que `workflow_run` e não `push` no deploy: o workflow disparado por `workflow_run` é **sempre o arquivo da branch padrão**, então uma branch não consegue trocar a lógica do deploy; e só dispara depois do CI terminar.

### Exemplo: `ci.yml` (Python + Node; adaptar comandos do Gate 0)

```yaml
name: CI
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]
permissions:
  contents: read
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true          # CI pode cancelar; deploy não
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@<SHA-de-40-caracteres>   # fixar por SHA
      - uses: actions/setup-python@<SHA>
        with: { python-version: "3.12" }                 # = versão da produção
      - run: python -m pip install -r requirements.txt
      - run: python -m pytest -q
        env:
          APP_AMBIENTE: ci                               # testes não alcançam prod
```

Testes que fazem rede real para sistemas internos não passam no runner do GitHub (e não devem): marcar e pular no CI (`-m "not rede"`), registrando no plano quais ficaram de fora.

### Exemplo: `deploy.yml`

```yaml
name: Deploy produção
on:
  workflow_run:
    workflows: [CI]
    types: [completed]
    branches: [main]
  workflow_dispatch:
    inputs:
      emergencia:
        description: "Publicar fora da janela (exige motivo)"
        type: boolean
        default: false
      motivo:
        description: "Motivo da emergência"
        type: string
        default: ""
permissions:
  contents: read
concurrency:
  group: deploy-<app>
  cancel-in-progress: false
jobs:
  deploy:
    if: >-
      github.event_name == 'workflow_dispatch' ||
      github.event.workflow_run.conclusion == 'success'
    runs-on: [self-hosted, <label-do-app>]
    timeout-minutes: 30
    steps:
      - name: Pedir deploy ao executor
        shell: bash
        env:
          SHA: ${{ github.event.workflow_run.head_sha || github.sha }}
          ATOR: ${{ github.actor }}
          EMERGENCIA: ${{ inputs.emergencia }}
          MOTIVO: ${{ inputs.motivo }}
        run: |
          args=(--sha "$SHA" --actor "$ATOR" --trigger "$GITHUB_EVENT_NAME" --run-url "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID")
          if [ "$EMERGENCIA" = "true" ]; then args+=(--emergency --reason "$MOTIVO"); fi
          sudo -n -u deploy-<app> /usr/local/sbin/fusopar-deploy <app> "${args[@]}"
```

Sem `actions/checkout`: o job não precisa do código; quem busca a `main` é o executor.

O executor sai com códigos distintos e o passo os traduz para anotação (ver `deploy-linux.md` §Estados). **`WAITING_WINDOW` sai verde com `::notice::` explícito** ("não publicado: aguardando janela"), nunca com texto de sucesso.

## 2. Injeção e entrada não confiável

- Nunca `${{ github.event.* }}`, `${{ github.head_ref }}` ou `${{ inputs.* }}` dentro de `run:`. Passar por `env:` e usar `"$VAR"`.
- Não usar `pull_request_target` nem `workflow_run` vindo de PR para executar código do PR com segredos.
- Job self-hosted **nunca** em `pull_request`, `pull_request_target`, `issue_comment` ou `push` sem filtro de branch.
- Ações de terceiros fixadas por SHA completo; Dependabot pode atualizar.
- `scripts/check_workflow.py .github/workflows` aponta esses casos (ver regras no cabeçalho do script).

**Limite do linter:** ele vê os workflows da branch analisada. Em repositório onde qualquer colaborador com write pode criar uma branch com um workflow novo pedindo o label do runner de produção, **nenhuma análise estática impede isso**. Mitigações, em ordem de força:
1. Runner sem privilégio + executor que só publica a `main` verde (sempre — vale em qualquer plano).
2. Runner group restrito a workflows/branches específicos (depende do plano: verificar no Gate 0).
3. Ruleset impedindo criação de branches/edição de `.github/workflows` por quem não é mantenedor (depende do plano).

## 3. Proteção da `main` por plano (verificar no Gate 0)

| Recurso | Como verificar (só leitura) | Se indisponível |
|---|---|---|
| Branch protection / rulesets | `gh api repos/<o>/<r>/branches/main/protection` e `gh api repos/<o>/<r>/rulesets` — 403 "Upgrade to GitHub Pro" = indisponível | executor recusa SHA sem CI verde (controle server-side efetivo); hook local só como atalho |
| Environments com revisores | `gh api repos/<o>/<r>/environments` | aprovação humana fica no PR; emergência exige motivo e é auditada no histórico |
| Runner groups com restrição | Settings → Actions → Runner groups (org) | só mitigação 1 |

Registrar no relatório qual caminho foi possível. Hook `pre-push` **nunca** é declarado equivalente a proteção de servidor.

## 4. Gatilho para deploys pendentes

Commit integrado fora da janela fica `WAITING_WINDOW`. Algo precisa tentar de novo quando a janela abrir.

| Opção | Como | A favor | Contra / risco |
|---|---|---|---|
| A) `schedule` do Actions | `cron:` em UTC | nada fora do GitHub | atraso de horas e disparos descartáveis (documentado pelo GitHub; medido no piloto: 2h51–5h21). **Não usar** para horário operacional |
| B) Timer na VM → `gh workflow run` | systemd timer chama `workflow_dispatch` | histórico continua no Actions | token com `actions:write` guardado na VM; fila do Actions ainda pode atrasar minutos |
| C) Timer na VM → executor `--pending` | systemd timer a cada 5 min chama o executor | horário previsível; nenhum token de escrita na VM; mesmo caminho e mesmas checagens | histórico do disparo fica no JSONL da VM (o aviso informa); precisa de leitura do status de CI |
| D) Orquestrador externo (n8n, Logic Apps) → dispatch | HTTP para a API do GitHub | painel central | mais uma peça e um token fora da VM |

**Recomendado: C**, com o executor emitindo aviso em `DEPLOYED`/`FAILED`/`ROLLED_BACK`/`MANUAL_INTERVENTION_REQUIRED` e opcionalmente criando um GitHub Deployment com token só de `deployments:write`. B é aceitável se a equipe quiser todo histórico no Actions e aceitar o token.

Timer a cada 5 minutos, o tempo todo; quem decide é `deploy_window.py` dentro do executor. Fora da janela (ou sem nada novo na `main`) a execução sai em segundos, sem trocar nada. Não copiar os horários da janela para o `OnCalendar`: seria uma segunda cópia da regra, e feriados não caberiam nela.

```ini
# /etc/systemd/system/fusopar-deploy-<app>.timer
[Timer]
OnCalendar=*:0/5
Persistent=false
```

Conferir com `systemd-analyze calendar '*:0/5'` antes de instalar. Com o almoço de 30 minutos (12:30–13:00), um timer de 5 em 5 dá até 6 tentativas; a última que cabe é a que começa antes de `13:00 − SWITCH_BUDGET_MIN`.

## 5. Emergência

- Só com autorização explícita do **autor/responsável do projeto** (definido no Gate 1), com motivo; ele mesmo pode disparar. Registrado com ator, motivo e SHA.
- Continua exigindo CI verde e healthcheck; só ignora a janela.
- Claude nunca propõe emergência para "pressa comum".

## 6. Observação de runs (balanço da primeira semana)

```bash
gh run list -w "Deploy produção" -L 50 --json event,createdAt,updatedAt,conclusion,headSha \
  --jq '.[] | "\(.createdAt) \(.event) \(.conclusion) \(.headSha[0:7])"'
```

Comparar com o histórico JSONL do executor: run verde sem `DEPLOYED` correspondente é deploy **não** realizado.
