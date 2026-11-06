# Executor de deploy na VM Linux

## 1. Responsabilidade

```text
Gatilho (job do Actions | timer | pessoa)
   ↓  só pede
fusopar-deploy <app> [--sha X] [--pending] [--emergency --reason R]
   ↓  decide e executa, sempre na mesma ordem
releases/ + <app>.service + histórico + aviso
```

Fica **fora** do repositório que publica (o piloto mostrou que um script que se atualiza durante a execução confunde o diagnóstico). Um executor genérico serve várias apps; o que muda está em `/etc/fusopar-deploy/<app>.conf`.

## 2. Layout por app

```text
/srv/<app>/
├── repo.git/            # clone --mirror, buscado pelo executor (deploy key read-only)
├── releases/
│   ├── 20261030-1752-<sha12>/   # código + .venv|node_modules|dist próprios + VERSION
│   └── ...                      # manter N (ex.: 5)
├── current -> releases/...      # o serviço sempre roda daqui
├── shared/              # dados persistentes, uploads, logs: NUNCA dentro da release
└── state/
    ├── deploy.lock
    ├── state.json        # estado atual (último evento)
    └── history.jsonl     # um evento por linha, só acrescenta
```

`<app>.service` usa `WorkingDirectory=/srv/<app>/current` e `EnvironmentFile=/etc/<app>/app.env` (fora da release, dono `<app>`). Restart lê o symlink novo.

## 3. Config por app (`/etc/fusopar-deploy/<app>.conf`)

```bash
APP_DIR=/srv/<app>
REPO_SSH=git@github.com:<org>/<repo>.git
BRANCH=main
SERVICE=<app>.service
HEALTH_URL=http://127.0.0.1:<porta>/health        # devolve {"version":"<sha>"}
CRITICAL_URLS="http://127.0.0.1:<porta>/login"
BUILD_CMD="python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt"
SMOKE_CMD=""                                      # opcional, rápido, sem efeito externo
SWITCH_BUDGET_MIN=4        # troca + healthcheck + rollback, MEDIDO (revisar após 1 semana)
KEEP_RELEASES=5
WINDOW_ARGS="--holidays /etc/fusopar-deploy/feriados.txt"   # um YYYY-MM-DD por linha; arquivo ausente = bloqueia
NOTIFY_CMD="/usr/local/lib/fusopar-deploy/notify"  # recebe estado e JSON do evento
CI_CHECK_CMD="/usr/local/lib/fusopar-deploy/ci-status"  # imprime success|pending|failure
MIGRATE_CMD=""             # só migrations compatíveis com a versão anterior (expand)
```

## 4. Sequência (contrato)

| # | Passo | Falha → estado |
|---|---|---|
| 1 | Validar argumentos; `flock -n` em `state/deploy.lock` (ocupado → sai "em andamento", sem evento novo) | — |
| 2 | `git fetch` no mirror; `TARGET` = HEAD de `BRANCH` | `FAILED` (rede) |
| 3 | `TARGET` == release atual → "nada para publicar", **sem restart** | — |
| 4 | CI de `TARGET`: `success` segue; `pending` → `READY_FOR_DEPLOY` aguardando CI; `failure`/erro → `FAILED` | |
| 5 | Preparar release (checkout, `BUILD_CMD`, gravar `VERSION`), em diretório novo. A produção não é tocada | `FAILED` (release removida) |
| 6 | `SMOKE_CMD` na release nova | `FAILED` |
| 7 | **Ponto de não retorno:** `deploy_window.py --needs-minutes $SWITCH_BUDGET_MIN` (ou `--emergency` com motivo) | fechado → `WAITING_WINDOW` (release fica pronta para o próximo gatilho) |
| 8 | `MIGRATE_CMD` (se houver) | `MANUAL_INTERVENTION_REQUIRED` (não reverter banco) |
| 9 | `DEPLOYING`: trocar `current` atomicamente (`ln -sfn` em temp + `mv -T`); `sudo systemctl restart $SERVICE` | ver 10 |
| 10 | Healthcheck com tentativas: HTTP 200 **e** `version == TARGET`; `CRITICAL_URLS` 200 | rollback (11) |
| 11 | Rollback: `current` → release anterior, restart, healthcheck com versão anterior | ok → `ROLLED_BACK`; falhou, ou migration aplicada não compatível → `MANUAL_INTERVENTION_REQUIRED` |
| 12 | `DEPLOYED`; podar releases além de `KEEP_RELEASES` (nunca a atual nem a anterior) | — |
| 13 | Gravar evento, chamar `NOTIFY_CMD` para todo estado final que não seja "nada para publicar" | aviso falhou → registrar, não mudar o estado |

**Rollback fora da janela é permitido** (passo 11): restaurar a versão anterior reduz o dano. Ele está incluído no `SWITCH_BUDGET_MIN` justamente para caber na janela no caso normal.

## 5. Estados, códigos de saída e o que o job mostra

| Estado | Exit | Job do Actions | Significado |
|---|---|---|---|
| (nada a publicar) | 0 | verde, `::notice::Produção já em <sha>` | não houve troca |
| `DEPLOYED` | 0 | verde, `::notice::Publicado <ant> → <novo>` | versão confirmada pelo healthcheck |
| `WAITING_WINDOW` | 10 → passo converte em 0 | verde, `::notice::NÃO publicado: fora da janela; próxima: <início>` | pendente |
| `READY_FOR_DEPLOY` (CI pendente) | 11 → 0 | verde, `::notice::NÃO publicado: CI ainda rodando` | pendente |
| `FAILED` | 1 | vermelho | produção intocada |
| `ROLLED_BACK` | 3 | vermelho | produção na versão anterior, confirmada |
| `MANUAL_INTERVENTION_REQUIRED` | 4 | vermelho | estado incerto: pessoa precisa olhar |

Mapeamento no passo do workflow:

```bash
set +e; sudo -n -u deploy-<app> /usr/local/sbin/fusopar-deploy <app> "${args[@]}"; rc=$?; set -e
case $rc in
  0) ;;
  10) echo "::notice::NÃO publicado: fora da janela de deploy (pendente)";;
  11) echo "::notice::NÃO publicado: CI deste commit ainda não concluiu";;
  *) exit $rc;;
esac
```

`PENDING_REVIEW` não é estado do executor: é o PR aberto (o GitHub já mostra).

## 6. Evento de histórico (uma linha JSON)

```json
{"ts":"2026-10-30T17:52:10-03:00","app":"<app>","state":"DEPLOYED","from":"<sha>","to":"<sha>",
 "trigger":"workflow_run|timer|manual","actor":"<login|systemd>","run_url":"...","emergency":false,
 "reason":"","duration_s":94,"health":{"status":200,"version":"<sha>"},"detail":""}
```

Nada de segredo, corpo de resposta ou variável de ambiente no evento. Rotação: `logrotate` sem apagar o último ano.

## 7. Aviso

Enviar em `DEPLOYED`, `FAILED`, `ROLLED_BACK`, `MANUAL_INTERVENTION_REQUIRED` (e em `WAITING_WINDOW` só se o pendente tiver mais de 24 h). Conteúdo: estado, app, SHAs, ator, gatilho, link do run, fim do log **sanitizado**. Se o envio falhar, o estado não muda e o erro vai para o histórico. Canal (SMTP, Teams webhook, e-mail do Graph) é decisão do Gate 1.

## 8. Esqueleto do executor (referência para o Gate 2)

Ponto de partida, não produto pronto: adaptar, revisar com `fusopar-code-review` e simular em pasta descartável (Gate 3) antes de qualquer instalação.

```bash
#!/usr/bin/env bash
# /usr/local/sbin/fusopar-deploy <app> [--sha S] [--actor A] [--trigger T] [--run-url U]
#                                      [--pending] [--emergency --reason R]
set -euo pipefail
umask 027
APP="${1:?app}"; shift
[[ "$APP" =~ ^[a-z0-9][a-z0-9-]{0,40}$ ]] || { echo "app inválido" >&2; exit 2; }
CONF="/etc/fusopar-deploy/$APP.conf"; [ -r "$CONF" ] || { echo "sem $CONF" >&2; exit 2; }
# shellcheck source=/dev/null
. "$CONF"
LIB=/usr/local/lib/fusopar-deploy

REQ_SHA=""; ACTOR="systemd"; TRIGGER="manual"; RUN_URL=""; EMERG=0; REASON=""
while [ $# -gt 0 ]; do
  case "$1" in
    --sha) REQ_SHA="$2"; [[ "$REQ_SHA" =~ ^[0-9a-f]{40}$ ]] || exit 2; shift 2;;
    --actor) ACTOR="$2"; [[ "$ACTOR" =~ ^[A-Za-z0-9._-]{1,64}$ ]] || exit 2; shift 2;;
    --trigger) TRIGGER="$2"; [[ "$TRIGGER" =~ ^[a-z_]{1,32}$ ]] || exit 2; shift 2;;
    --run-url) RUN_URL="$2"; [[ "$RUN_URL" =~ ^https://[A-Za-z0-9./_-]{1,200}$ ]] || exit 2; shift 2;;
    --pending) TRIGGER="timer"; shift;;
    --emergency) EMERG=1; shift;;
    --reason) REASON="$2"; [ "${#REASON}" -le 200 ] || exit 2; shift 2;;
    *) echo "opção desconhecida" >&2; exit 2;;
  esac
done
[ "$EMERG" = 0 ] || [ -n "$REASON" ] || { echo "emergência exige --reason" >&2; exit 2; }

STATE="$APP_DIR/state"; REL="$APP_DIR/releases"; CUR="$APP_DIR/current"
exec 9>"$STATE/deploy.lock"
flock -n 9 || { echo "deploy de $APP já em andamento"; exit 0; }

T0=$(date +%s); FROM="$(cat "$CUR/VERSION" 2>/dev/null || echo none)"; TO=""
evento() {  # estado detalhe [exit]
  python3 "$LIB/event.py" --app "$APP" --state "$1" --from "$FROM" --to "$TO" \
    --trigger "$TRIGGER" --actor "$ACTOR" --run-url "$RUN_URL" --emergency "$EMERG" \
    --reason "$REASON" --duration "$(( $(date +%s) - T0 ))" --detail "$2" \
    >> "$STATE/history.jsonl"
  tail -1 "$STATE/history.jsonl" > "$STATE/state.json"
  case "$1" in DEPLOYED|FAILED|ROLLED_BACK|MANUAL_INTERVENTION_REQUIRED)
    "$NOTIFY_CMD" "$STATE/state.json" || echo "aviso falhou" >&2;; esac
  [ -n "${3:-}" ] && exit "$3"
  return 0
}

git -C "$APP_DIR/repo.git" fetch --prune origin || evento FAILED "fetch falhou" 1
TO="$(git -C "$APP_DIR/repo.git" rev-parse "refs/heads/$BRANCH")"
[ "$TO" != "$FROM" ] || { echo "Produção já em ${TO:0:7}: nada para publicar."; exit 0; }
[ -z "$REQ_SHA" ] || [ "$REQ_SHA" = "$TO" ] || echo "pedido ${REQ_SHA:0:7} superado por ${TO:0:7}"

case "$("$CI_CHECK_CMD" "$TO")" in
  success) ;;
  pending) evento READY_FOR_DEPLOY "CI pendente" 11;;
  *)       evento FAILED "CI sem sucesso em ${TO:0:7}" 1;;
esac

# Release já preparada por uma tentativa em WAITING_WINDOW é reaproveitada.
NEW="$(find "$REL" -mindepth 1 -maxdepth 1 -type d -name "*-${TO:0:12}" | sort | tail -1)"
[ -n "$NEW" ] && [ -f "$NEW/VERSION" ] || { [ -z "$NEW" ] || rm -rf "$NEW"; NEW="$REL/$(date +%Y%m%d-%H%M%S)-${TO:0:12}"; }
if [ ! -f "$NEW/VERSION" ]; then
  mkdir -p "$NEW"
  git -C "$APP_DIR/repo.git" archive "$TO" | tar -x -C "$NEW"
  ( cd "$NEW" && bash -c "$BUILD_CMD" ) || { rm -rf "$NEW"; evento FAILED "build falhou" 1; }
  [ -z "$SMOKE_CMD" ] || ( cd "$NEW" && bash -c "$SMOKE_CMD" ) || { rm -rf "$NEW"; evento FAILED "smoke falhou" 1; }
  echo "$TO" > "$NEW/VERSION"
fi

if [ "$EMERG" = 0 ]; then
  rc=0
  # shellcheck disable=SC2086
  python3 "$LIB/deploy_window.py" --needs-minutes "$SWITCH_BUDGET_MIN" $WINDOW_ARGS || rc=$?
  case $rc in
    0) ;;
    10) evento WAITING_WINDOW "fora da janela; release ${NEW##*/} pronta" 10;;
    *) evento FAILED "janela indeterminada (deploy_window.py saiu $rc): bloqueado" 1;;
  esac
fi

if [ -n "$MIGRATE_CMD" ]; then
  ( cd "$NEW" && bash -c "$MIGRATE_CMD" ) || evento MANUAL_INTERVENTION_REQUIRED "migration falhou" 4
fi

PREV="$(readlink -f "$CUR" || true)"
troca() { ln -sfn "$1" "$CUR.tmp" && mv -Tf "$CUR.tmp" "$CUR" && sudo -n systemctl restart "$SERVICE"; }
saude() { python3 "$LIB/health.py" --url "$HEALTH_URL" --version "$1" --also "$CRITICAL_URLS"; }
podar_releases() {  # mantém as KEEP_RELEASES mais novas e sempre $1 e $2
  find "$REL" -mindepth 1 -maxdepth 1 -type d | sort -r | tail -n +"$((KEEP_RELEASES + 1))" |
    while read -r d; do [ "$d" = "$1" ] || [ "$d" = "$2" ] || rm -rf -- "$d"; done
}

evento DEPLOYING "trocando ${FROM:0:7} -> ${TO:0:7}"
if troca "$NEW" && saude "$TO"; then
  evento DEPLOYED "ok"
  podar_releases "$NEW" "$PREV"   # mantém KEEP_RELEASES; nunca a atual nem a anterior
  exit 0
fi
[ -n "$PREV" ] || evento MANUAL_INTERVENTION_REQUIRED "sem release anterior" 4
[ -z "$MIGRATE_CMD" ] || evento MANUAL_INTERVENTION_REQUIRED "healthcheck falhou após migration" 4
if troca "$PREV" && saude "$FROM"; then evento ROLLED_BACK "healthcheck da nova falhou" 3; fi
evento MANUAL_INTERVENTION_REQUIRED "rollback não respondeu" 4
```

Peças auxiliares a escrever no Gate 2 (Python, sem dependências): `event.py` (monta o JSON com `json.dumps`), `health.py` (tentativas, timeout, compara `version`), `ci-status` (consulta `GET /repos/{o}/{r}/commits/{sha}/check-runs` com o token read-only e resume em `success|pending|failure`), `notify`.

Pontos que a revisão do esqueleto deve conferir: `BUILD_CMD`/`MIGRATE_CMD` vêm do `.conf` `root`-only, nunca do repositório; o diretório `state/` existe com dono `deploy-<app>`; `FROM=none` (primeira publicação) cai em `MANUAL_INTERVENTION_REQUIRED` se a nova não responder — o primeiro deploy é sempre acompanhado (Gate 5); o tempo real de `troca`+`saude`+rollback cabe em `SWITCH_BUDGET_MIN`.

## 9. Docker Compose

- Imagem construída **no CI** e publicada com tag = SHA (GHCR), ou construída pelo executor na release.
- Troca = `docker compose -p <app> up -d` com `IMAGE_TAG=<sha>`; rollback = mesma chamada com a tag anterior.
- `deploy-<app>` **não** entra no grupo `docker` (equivale a root): sudo para um wrapper fixo `/usr/local/sbin/fusopar-compose <app> up|ps` que usa o compose file do `/etc`.
- Volumes nomeados são dados persistentes: nunca `down -v` no executor.

## 10. Simulação no Gate 3 (sem tocar produção)

Em pasta descartável (`mktemp -d`), com repositório Git local de teste, `SERVICE` apontando para um stub que sobe `python -m http.server` com `/health` falso, e `deploy_window.py --now`: exercitar nada-a-publicar, `WAITING_WINDOW`, `DEPLOYED`, healthcheck falho → `ROLLED_BACK`, rollback falho → `MANUAL_INTERVENTION_REQUIRED`, lock concorrente. Registrar cada estado observado no relatório.
