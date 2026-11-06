# Arquitetura: estudo de caso e alvo

## 1. Estudo de caso — o piloto do Painel de Cotações

Primeiro projeto Fusopar com deploy automático (out/2026). Funciona, foi validado em produção, e tem problemas conhecidos. Serve para **aprender**, não para copiar.

### Como o piloto está montado

```text
Windows: branch → publicar.ps1 → merge LOCAL na main → push
   │ hook pre-push: pytest + node --test (~3–7 min)
   ▼
GitHub: push na main (ou schedule, ou "Run workflow" com Emergência)
   ▼
deploy.yml → runs-on: [self-hosted, <label-prod>]
   │ passo "Janela de deploy": olha a hora NO INÍCIO do job
   ▼
runner na VM (serviço systemd de usuário, MESMO usuário dono da produção)
   ▼
deploy.sh (caminho absoluto da pasta de produção):
   .env é de produção? pasta limpa? → fetch → backup (data/ + .env)
   → merge --ff-only → pip se requirements mudou → pytest + node (portão)
   → kill + start.sh (waitress nasce DENTRO do job) → curl /login e /
   → falhou: git reset --hard ANTES + restart
   ▼
falha/timeout → aviso_deploy.py (SMTP, últimas 40 linhas do log)
```

### Mecanismo por mecanismo

Legenda da coluna "Reuso": **D** = reutilizável direto, **A** = exige adaptação, **S** = substituir por alternativa mais segura.

| Mecanismo | Problema que resolve | Como está | Evidência | Riscos que ficam | Reuso | Alternativa |
|---|---|---|---|---|---|---|
| `deploy.yml` só dispara; lógica no script | Duas lógicas de deploy divergindo | workflow chama `deploy.sh --yes` | run real 22/10 | caminho absoluto da prod no YAML; sem `permissions:` | A | manter o princípio; o alvo é um executor fora do repositório |
| `concurrency` sem cancelar | Dois deploys na mesma pasta | `group: deploy-producao` | não exercitado (pushes não se sobrepuseram) | só serializa dentro do Actions; deploy manual ignora | A | `flock` no executor **e** concurrency |
| Janela no início do job | Reinício em expediente | bash com `date`, margem fixa de 5 min | 19 casos simulados + runs reais | job passou a 7 min → reinício pode cair 1–2 min no expediente; regra copiada em YAML, PowerShell e README | S | checagem no ponto de não retorno com duração medida (`deploy_window.py --needs-minutes`) |
| `schedule` para pendentes | Commit segurado precisa subir depois | cron 11:50 e 17:30 (UTC) | 7/7 disparos atrasaram 2h51–5h21; almoço nunca publicou | promessa "sobe às 11:50" falsa | S | timer na VM (ver `github-actions.md` §Gatilho) |
| Emergência via `workflow_dispatch` | Bug grave sem contorno | input booleano, `::warning::` com ator | usado 29/10 | qualquer pessoa com write dispara; sem motivo registrado | A | exigir motivo + registro no histórico; environment com revisor quando o plano permitir |
| Portão de testes no deploy | Commit vermelho em produção | pytest + node na pasta de prod, antes do restart | runs reais | testes rodam **na VM de produção** com `.env` de produção (testes com rede real); atrasa a troca | S | testes no CI (runner do GitHub, sem segredos de prod); no deploy, só smoke |
| Backup `data/` + `.env` | Perda de estado local | `tar` antes do merge | presente em todo deploy | sem retenção/rotação; não cobre banco | A | backup por política do projeto; banco com ferramenta própria |
| Rollback `git reset --hard` | Versão nova não responde | volta o código e reinicia | caminho de teste vermelho exercitado | venv **não volta** se testes falham após mudar `requirements` (variável `ROLLBACK=1` nunca lida); não cobre build nem migration | S | release por diretório com venv próprio (ver `rollback-strategies.md`) |
| Healthcheck `/login` e `/` = 200 | Processo de pé mas quebrado | 5 tentativas de curl | runs reais | não prova **qual versão** está rodando | A | endpoint de versão com SHA + rota crítica |
| `RUNNER_TRACKING_ID: ""` | Runner mata processos do job ao terminar | env vazio no passo | produção viva após o job | contorno de comportamento interno do runner | S | app como serviço systemd próprio; não nasce no job |
| `KillMode=process` + `runsvc.sh` | Restart do runner derrubava a app (cgroup) / runner órfão duplicado | unit de usuário | restart com mesmo PID; 1 Listener | acoplamento runner↔app continua | S | idem: app fora do cgroup do runner |
| Runner = usuário dono da prod | (conveniência) | serviço `--user` com linger | — | **qualquer workflow de qualquer branch** que peça o label roda como dono da produção (e de outros serviços do mesmo usuário) | S | identidade dedicada sem privilégio + executor controlado (`runner-security.md`) |
| `pre-push` com os testes | Main quebrada no GitHub | hook bash, só para `main` | verde, vermelho, exceção | não é controle: `--no-verify`, botão de merge do site, outro clone sem hook | A | CI no PR + ruleset; hook só como atalho |
| Merge local via `publicar.ps1` | Hook não roda no botão do site | script PowerShell | 8 cenários em repo descartável | contorna o PR como ponto de revisão | S | merge pelo PR após CI verde; script vira auxiliar de PR |
| Aviso por e-mail | Falha silenciosa | `aviso_deploy.py` no `failure()||cancelled()` | 6 testes + envio real | passo nunca rodou dentro do Actions numa falha real; depende do `.env` e venv da prod | A | aviso emitido pelo executor (cobre também gatilho por timer) |
| Dados externos via `env:` | Injeção de shell pela mensagem de commit | `DEPLOY_COMMIT_MSG` em `env:` | revisão | — | D | regra geral; `check_workflow.py` detecta |
| `shell: bash` com pipe | `tee` escondia falha | pipefail ligado | testado (status 3) | — | D | — |
| `.gitattributes eol=lf` | `.sh` com CRLF quebra no Linux | `* text=auto eol=lf` | `git ls-files --eol` | — | D | — |
| Scripts sem caminho/porta fixos | `git pull` levava config do dev para prod | lê `.env` e `$BASH_SOURCE` | incidente evitado | `deploy.sh` mesmo assim tem caminho de backup fixo | D | config do executor por app, fora do repositório |
| Recusa se `.env` não é prod / pasta suja | Deploy no lugar errado / perda de edição | checagens no topo | uso real | — | D | — |
| Mudança no `deploy.sh` só vale no seguinte | Script se atualiza durante a execução | documentado | verificado (inode novo) | confunde diagnóstico | S | executor fora do repositório que ele publica |

### Lições que viram regra nesta skill

1. **Agendamento é "não antes de", não "exatamente às".** Quem dispara em horário operacional é um relógio que a Fusopar controla.
2. **A janela vale para a troca, não para o início.** E a margem vem de duração **medida**, revista após a primeira semana.
3. **O processo de produção não pode pertencer ao runner.** Nem por ambiente (`RUNNER_TRACKING_ID`), nem por cgroup.
4. **Runner self-hosted com o dono da produção = produção aberta a qualquer branch.**
5. **Testar no CI, não na VM de produção.** No deploy, só smoke test e healthcheck.
6. **Rollback precisa levar dependências junto.** Diretório de release ou imagem.
7. **Uma regra, uma fonte.** Janela implementada uma vez; YAML/PowerShell/README só exibem.
8. **Balanço periódico.** Comparar horário pedido × `createdAt` e duração dos runs após uma semana.

## 2. Arquitetura-alvo

```text
┌──────────── Windows (dev) ────────────┐
│ main atualizada → ci|feat|fix/<nome>  │
│ testes locais → commit → push branch  │
└──────────────────┬────────────────────┘
                   ▼
┌──────────────────────── GitHub ─────────────────────────┐
│ PR → ci.yml (runner HOSPEDADO pelo GitHub, sem segredos │
│       de prod, permissions: contents: read)             │
│    → fusopar-code-review → aprovação humana → merge     │
│ push main → deploy.yml (self-hosted, só main)           │
│    → "pedido de deploy do SHA X"                        │
└──────────────────┬──────────────────────────────────────┘
                   ▼ (conexão de saída do runner)
┌──────────────────────── VM Linux ───────────────────────┐
│ runner: usuário gh-runner-<app>, SEM acesso à prod      │
│   └─ sudo -n /usr/local/sbin/fusopar-deploy <app> <SHA> │
│ timer systemd (a cada 5 min): fusopar-deploy <app> --pending
│                                                         │
│ fusopar-deploy (root-owned, fora do repo) como deploy-<app>:
│   lock por app → resolve origin/main com chave read-only│
│   → SHA pedido == HEAD da main? CI verde nesse SHA?     │
│   → prepara release (checkout, deps, build)  [a qualquer hora]
│   → deploy_window.py --needs-minutes N       [ponto de não retorno]
│       fechado → WAITING_WINDOW (release fica pronta)    │
│   → migrations compatíveis → troca symlink/imagem       │
│   → systemctl restart <app>.service → healthcheck+versão│
│   → DEPLOYED | ROLLED_BACK | MANUAL_INTERVENTION_REQUIRED
│   → histórico JSONL + aviso                             │
│ <app>.service: usuário <app>, independente do runner    │
└─────────────────────────────────────────────────────────┘
```

### Decisões e trade-offs

| Decisão | Alternativas | Escolha | Por quê | Custo |
|---|---|---|---|---|
| Onde roda o CI | VM / runner do GitHub | runner do GitHub | código de PR não toca a VM; sem segredos de prod | minutos de Actions (privado no plano gratuito tem cota mensal) |
| Quem executa o deploy | runner direto / executor controlado | executor controlado | runner comprometido só consegue pedir deploy da `main` verde, na janela | um script a mais, fora do repo, para manter |
| Gatilho de pendentes | `schedule` / timer → dispatch / timer → executor | timer → executor | horário previsível, sem token de escrita na VM | histórico fica no JSONL da VM (+ aviso), não só no Actions |
| Rollback | `git reset` / release por diretório / imagem | por stack (`rollback-strategies.md`) | dependências e build voltam juntos | disco para N releases |
| Fonte da regra de janela | YAML / script do executor | executor | vale para qualquer gatilho, inclusive manual | YAML só informa |

**Arquitetura proporcional:** projeto pequeno, sem banco próprio e com um único mantenedor pode usar o executor sem timer (só disparo por push + `workflow_dispatch` dentro da janela) — documentar a escolha no plano. O que **não** é opcional: runner sem privilégio, app fora do ciclo de vida do runner, janela no ponto de não retorno, estados distintos.
