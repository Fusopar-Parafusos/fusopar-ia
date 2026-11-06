# Runner e identidades

## 1. O risco central

Um runner self-hosted executa **qualquer job que peça o seu label**, vindo de qualquer workflow que o GitHub aceite rodar no repositório. Se o runner roda como o usuário dono da produção (modelo do piloto), quem consegue fazer push de uma branch com um workflow novo consegue, na prática, executar comandos como produção — e como todos os outros serviços desse mesmo usuário na VM.

Portanto: **o runner não pode ser a identidade que tem poder sobre a produção.**

## 2. Três identidades

| Identidade | Pode | Não pode |
|---|---|---|
| `gh-runner-<app>` (runner) | rodar o serviço do runner; `sudo -n -u deploy-<app> /usr/local/sbin/fusopar-deploy` | ler `.env`/releases/dados da app; reiniciar serviços; ler a chave Git de deploy |
| `deploy-<app>` (executor) | ler `origin` com deploy key **read-only**; escrever em `/srv/<app>/releases`; `sudo systemctl restart <app>.service` (comando exato); gravar histórico | editar o executor; acessar outras apps |
| `<app>` (processo) | rodar a aplicação; ler sua config; escrever nos seus dados | mexer em releases e no executor |

Um runner por app (ou por grupo de apps de um mesmo dono) limita o raio de dano. Usuários e grupos são criados no Gate 4, com "sim" explícito.

### sudoers (exemplo, validar com `visudo -cf`)

```text
# /etc/sudoers.d/fusopar-deploy-<app>   (0440 root:root)
gh-runner-<app> ALL=(deploy-<app>) NOPASSWD: /usr/local/sbin/fusopar-deploy <app> *
deploy-<app>    ALL=(root)         NOPASSWD: /usr/bin/systemctl restart <app>.service, /usr/bin/systemctl is-active <app>.service
```

O `*` permite argumentos: o executor **valida cada um** (SHA = 40 hex, ator/URL sem caracteres de controle, motivo com tamanho máximo) e nunca os passa para `eval`/shell. `sudo` limpa o ambiente, então nada chega por variável.

O executor e o `deploy_window.py` ficam `root:root 0755` em `/usr/local/sbin` e `/usr/local/lib/fusopar-deploy/`: nenhuma das três identidades consegue alterá-los. A configuração por app (`/etc/fusopar-deploy/<app>.conf`, `root:deploy-<app> 0640`) diz caminho, serviço, healthcheck, comando de build e duração de troca.

## 3. Defesa em profundidade do executor

O executor não confia no pedido:

1. ignora o SHA recebido como ordem; publica o **HEAD atual da `main`** que ele mesmo buscou (o SHA recebido só entra no histórico; se diferente, registra "superado");
2. exige status de CI `success` nesse SHA (API do GitHub com token **somente leitura**: fine-grained, `contents:read` + `checks:read`/`statuses:read`, só este repositório); sem conseguir consultar → `FAILED` (fecha, não abre);
3. aplica a janela no ponto de não retorno;
4. serializa com `flock` por app.

Resultado: um runner comprometido consegue, no máximo, antecipar o deploy de uma `main` verde dentro da janela.

## 4. Ciclo de vida: a aplicação não pertence ao runner

| Problema no piloto | Causa | Regra |
|---|---|---|
| Runner matava a app ao fim do job | processos herdam `RUNNER_TRACKING_ID` e são limpos | a app é um serviço systemd próprio; o executor só chama `systemctl restart` |
| Restart/atualização do runner derrubava a app | app nascia no cgroup do serviço do runner | idem: cgroup da app é o do `<app>.service` |
| Dois runners pegando o mesmo job | unit com `run.sh` + `KillMode=process` deixava Listener órfão | instalar com `./svc.sh install <usuário>` (usa `runsvc.sh`); não escrever a unit à mão |
| Produção dependia de cron `@reboot` + watchdog | não havia serviço | `<app>.service` com `Restart=on-failure`, `WantedBy=multi-user.target` |

Validação obrigatória no Gate 4 (registrar números):

```bash
systemctl show -p MainPID <app>.service          # anotar PID
sudo systemctl restart actions.runner.<...>.service
sleep 15
systemctl show -p MainPID <app>.service          # mesmo PID
pgrep -fc 'bin/Runner.Listener'                  # exatamente 1 por runner
```

## 5. Instalação do runner (Gate 4, cada passo com "sim")

1. Baixar o release oficial e conferir o SHA-256 publicado **antes** de descompactar.
2. Registro: o **usuário** gera o token (uso único, 1 h) e roda `config.sh` com `--labels <label-do-app>` e `--name` descritivo. Claude não manipula o token.
3. `sudo ./svc.sh install gh-runner-<app>` → `sudo ./svc.sh start`.
4. Atualização automática do runner continua ligada; a validação da seção 4 prova que ela não derruba a app.
5. Remover runner: `sudo ./svc.sh stop && sudo ./svc.sh uninstall` + `./config.sh remove` com token gerado pelo usuário.

## 6. Credenciais

| Credencial | Onde | Escopo |
|---|---|---|
| Deploy key Git | `~deploy-<app>/.ssh/`, 0600 | **read-only**, só o repositório |
| Token de status de CI | `/etc/fusopar-deploy/<app>.token`, `root:deploy-<app> 0640` | fine-grained, leitura, só o repositório, com expiração |
| Segredos da app | `.env`/EnvironmentFile da app, dono `<app>` | não passam pelo GitHub nem pelo runner |
| SMTP/aviso | config do executor | conta de envio, não pessoal |

Nenhuma credencial de produção vai para GitHub Secrets se o job self-hosted não precisa dela.

## 7. Checklist de revisão do runner

- [ ] Usuário do runner sem shell interativo necessário, sem grupos `sudo`/`docker`/`adm`.
- [ ] Usuário do runner **sem** grupo `docker` (grupo docker = root).
- [ ] Label exclusivo por app; nenhum workflow de PR usa esse label (`check_workflow.py`).
- [ ] `sudo -l -U gh-runner-<app>` mostra só o executor.
- [ ] Executor e libs `root:root`, não graváveis pelas três identidades.
- [ ] App sobrevive a restart do runner (PID igual) e há 1 Listener.
- [ ] Repositório do runner em `_work` não contém segredos após o job.
