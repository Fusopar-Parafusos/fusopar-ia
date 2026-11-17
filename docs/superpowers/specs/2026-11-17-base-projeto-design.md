# Base de projeto Fusopar (skill `fusopar-base-projeto`)

Data: 17/11/2026. Origem: conversa sobre qual projeto usar de modelo para começar um projeto novo.

## Intenção

A IA rende mais em projeto que já tem algo em andamento. Projeto novo começa vazio, e aí cada pessoa monta a base de um jeito (ou não monta). O Painel-Qualidade foi o primeiro candidato a modelo porque "funciona", mas o estudo mostrou que ele não é o melhor em tudo e tem coisas que só fazem sentido nele.

A skill nova junta, num lugar só, **os pilares que fazem um projeto Fusopar ser bom de trabalhar com a IA**, cada um com o motivo (um incidente real ou evidência externa), como provar que está pronto e qual projeto da casa é o melhor exemplo. Serve para **montar** a base de um projeto novo e para **conferir** um projeto que já existe (são mais de 30 repositórios hoje).

## De onde vieram os pilares

- **Web:** docs do Claude Code (best practices, memory, hooks), estudo da ETH Zurich sobre arquivos de contexto (arXiv 2602.11988), análise do GitHub de 2.500 AGENTS.md, Fowler (harness engineering), DORA 2025. Consenso: a IA precisa de um jeito executável de provar o próprio trabalho; o CLAUDE.md deve ser curto e só com o que não se descobre lendo o código (arquivo longo ou gerado não melhora o acerto e encarece a sessão); regra inegociável vira trava (`permissions`, hook), não texto.
- **Projetos locais:** Painel-Qualidade, painel-relatórios, bi_fusopar, fusopar-mcp, painel_cotacoes, painel do varejo, queries-michael.
- **GitHub (org `Fusopar-Parafusos`, 31 repositórios ativos) e VM de produção:** fluxo real do time, mecanismos de deploy, incidentes registrados em commits e docs.

## Objetivos

1. Projeto novo nasce com a base que deixa a IA verificar o próprio trabalho desde o primeiro dia.
2. Projeto existente recebe um relatório do que falta, por prioridade, sem nada ser alterado sem pedido.
3. Cada pilar é justificado por fato (incidente da casa ou evidência externa) e aponta um exemplo real para copiar o padrão, não o código.
4. O fluxo de branches deixa de ser uma regra única que quase ninguém segue e passa a ser escolhido por critério escrito.

## Não objetivos

- Repositório-modelo com arquivos prontos (dois stacks, envelhece rápido, copia o específico sem pensar). Reavaliar depois de 2 ou 3 projetos montados com a skill.
- Aplicar os pilares no Painel-Qualidade ou em outro projeto neste trabalho. Isso vem depois, em PR do próprio projeto, usando o modo conferir.
- Corrigir os riscos achados na VM (chave em texto no crontab, serviços em `0.0.0.0`, projetos sem git). Vão para a pessoa responsável, fora do plugin.
- Mudar as 8 skills migradas de `P:` (`fusopar-deploy-setup`, `fusopar-design-system` e outras). Mexer nelas exige regenerar o manifesto e combinar com quem cuida; a skill nova só aponta para elas.

## Antiobjetivos (falharia mesmo funcionando)

- CLAUDE.md inchado: a skill não pode empurrar seções "por via das dúvidas". O modelo dela tem limite e diz o que **não** pôr.
- Copiar o específico do Painel-Qualidade como regra: bundle React versionado, etiqueta `subir-dev`, cron de dev sem testes, `create_all` + `ALTER` à mão, regras do OData daquele projeto.
- Skill que vira manual: o `SKILL.md` fica curto (meta: até ~120 linhas); o detalhe mora em `references/`.
- Pilar sem prova: todo pilar diz como se verifica que está pronto (comando, arquivo ou resposta de endpoint).
- Conferir que altera: o modo conferir só lê e relata.

## Restrições do repositório `fusopar-ia`

- Skill nova não pode ter IP, host do D365, GUID, e-mail nem URL fora de `github.com`/`learn.microsoft.com` (teste `test_skills_novas.py`). Exemplos citam **nome do projeto e caminho do arquivo**, nunca endereço.
- Toda skill citada precisa existir (mesmo teste). Descrição até 300 caracteres.
- Skill mudou → versão nova no `plugin.json` e entrada no `CHANGELOG.md` no mesmo PR.
- O CLAUDE.md do projeto vence o plugin.

## Abordagens consideradas

| Abordagem | Troca | Decisão |
|---|---|---|
| **1. Skill nova `fusopar-base-projeto`, modos montar e conferir** | Uma skill a mais para manter; serve projeto novo e os 30+ existentes; respeita a regra da `fusopar-novo-projeto` de chamar skill em vez de copiar conteúdo | **Escolhida** |
| 2. Ampliar só a `fusopar-novo-projeto` | Menos arquivos; não serve projeto existente; o roteiro de 38 linhas vira manual | Descartada |
| 3. Repositório-modelo (template) | Mais rápido no dia zero; dois modelos para manter, envelhece, copia o específico | Descartada por ora |

Fluxo de branches: o usuário escolheu **"depende do projeto"**, com critério escrito (abaixo).

## Desenho

### Arquivos

```
plugins/fusopar/skills/fusopar-base-projeto/
  SKILL.md                      # missão, dois modos, lista curta dos pilares, regras
  references/pilares.md         # um bloco por pilar: o quê, por quê, como provar, exemplo da casa, quando
  references/fluxo.md           # critério de homologação e os dois fluxos
  references/claude-md.md       # esqueleto curto do CLAUDE.md e o que não pôr
```

### Modo montar (projeto novo)

Chamado pela `fusopar-novo-projeto` logo depois do CLAUDE.md inicial. Percorre os pilares de "dia zero" na ordem, para cada um: explica em uma linha, aplica no projeto seguindo o exemplo da casa adaptado ao stack, e prova (roda o comando de verificação). Pilar que não se aplica é pulado dizendo por quê. Os pilares "antes de produção" ficam registrados como pendência e são entregues pela `fusopar-deploy-setup` quando a pessoa pedir deploy.

### Modo conferir (projeto existente)

Só leitura. Para cada pilar: `OK`, `FALTA`, `PARCIAL` ou `NÃO SE APLICA`, com a evidência (arquivo, comando, saída). Fecha com as 3 a 5 lacunas de maior risco primeiro (as ligadas a incidente que toca produção ou dado real) e pergunta qual corrigir. Não corrige nada sem pedido.

### Quando cada pilar se aplica (decisão do desenho)

A skill vale para qualquer stack; os exemplos são FastAPI e Next.js porque são os da casa, e o padrão (não o código) é o que se copia. Cada bloco de `pilares.md` tem uma linha **"Aplica quando"**:

- **Sempre:** 1 (CLAUDE.md), 2 (travas), 8 (lockfile), 10 (CI no PR).
- **Tem servidor web:** 9 (health com versão), 12 (systemd atrás do nginx).
- **Tem banco próprio:** 7 (migrations) e a parte de banco do 3.
- **Fala com serviço externo** (D365, Entra, Graph, réplica): 3 e 4.
- **Tem tela:** 5 (modo local).
- **Tem DEV e PROD:** 6 (trava no boot), 11 (deploy).
- **Tem rotina ou sincronização:** 13 (alerta).

`NÃO SE APLICA` só com a condição acima falsa, dita no relatório.

### Ordem de risco do modo conferir (fixa, escrita em `pilares.md`)

3, 6, 2, 11, 10, 9, 7, 8, 12, 13, 5, 4, 1. Primeiro o que já tocou produção ou dado real (teste em banco real, ambiente trocado, segredo exposto, deploy sem volta), por último o que só deixa a IA mais lenta. `PARCIAL` = existe mas falta a parte que o "Por quê" do pilar exige (ex.: há `conftest`, mas não força as variáveis).

### Bloco-padrão do pilar 2

- `deny` fixo: `Read`/`Edit` de `**/.env` e de cada variante usada, nomeada uma a uma (um curinga `.env.*` bloquearia também o `.env.example`, porque `deny` vence `allow`), e dos arquivos de credencial que o projeto tiver.
- `ask`: os comandos que publicam ou reiniciam produção **daquele projeto** (nome do script de deploy, `ssh` para a VM com esse script), montados a partir do fluxo escolhido; exemplo: Painel-Qualidade.
- O bloco de escrita no D365 continua sendo decisão do passo da `fusopar-d365`; os dois se somam, não competem.

### Exemplos conferidos

Todo caminho de arquivo citado como exemplo é conferido (local ou `gh api`) na implementação. O que não for confirmado é citado só pelo nome do projeto, sem caminho.

### Pilares

**Dia zero** (baratos agora, caros depois):

| # | Pilar | Por quê | Como provar | Exemplo da casa |
|---|---|---|---|---|
| 1 | **CLAUDE.md curto** (meta < 200 linhas): comandos exatos, regras "sempre / perguntar / nunca", tabela DEV × PROD, fluxo escolhido, o que já quebrou. Sem visão geral do código | estudo ETH; docs do Claude Code; regra global do time | arquivo existe e cabe no limite; comandos dele rodam | fusopar-mcp (curto), bi_fusopar ("o que já derrubou o site") |
| 2 | **Travas versionadas em `.claude/settings.json`**: `deny` de `.env` e credenciais; `ask` em comando que publica em produção; escrita no D365 decidida via `fusopar-d365` | quase nenhum repositório do GitHub versiona esse arquivo; painel-relatórios versiona, mas deixa `.env` livre | o arquivo está no git e tem as regras | Painel-Qualidade, queries-michael |
| 3 | **Testes isolados de verdade**: o setup de teste **força** as variáveis (não depende do `.env` da pasta) e uma fixture automática **falha** em qualquer conexão real com banco, D365 ou pedido de token | teste gravou linha real em produção (painel_cotacoes, 31/08/2026); 5 testes mudavam de resultado dentro do clone de DEV (Painel-Qualidade) | suíte roda sem rede e sem `.env`; teste de propósito tentando conectar falha | painel_cotacoes (trava de banco), hub-automacoes (trava de token), Painel-Qualidade (variáveis forçadas) |
| 4 | **Dublês dos serviços externos** (Entra, D365, Graph) com dados de exemplo | é o que deixa a IA testar fluxo de tela e gravação sem o ERP | testes de rota com login e D365 simulados passam | Painel-Qualidade (`tests/entra_falso.py`), fusopar-mcp (JWK falso) |
| 5 | **Modo local sem `.env`**: um comando sobe o app com banco em memória, usuário simulado e dublês; recusa rodar em produção; `.claude/launch.json` só com caminho relativo | a IA abre a tela e confere sozinha | o comando sobe e a tela abre no navegador do app | Painel-Qualidade (`scripts/painel_local.py`), painel-relatórios (PGlite + login de dev) |
| 6 | **Ambiente declarado e trava no boot**: variável de ambiente com valores fechados; o app recusa subir com ela vazia, desconhecida, ou com credencial de produção no DEV; tarja visível no DEV | produção subiu com prefixo do DEV; SQL "do DEV" rodou na produção (bi_fusopar, 05/10/2026) | subir com a variável vazia falha; DEV mostra a tarja | kanban, painel_cipa, Painel-Qualidade (`APP_ENV` na unit) |
| 7 | **Migrations versionadas desde a primeira tabela** (Alembic, Prisma Migrate ou SQL numerado com tabela de controle) | `create_all` + `ALTER` à mão não tem histórico nem volta; adotar com banco cheio é caro | existe a pasta de migrations e o comando que aplica | painel-relatórios (SQL numerado), site-rh (trava de migration no deploy) |
| 8 | **Dependências travadas** com lockfile (hash quando o gerenciador permitir; marcador de plataforma no `pip-compile` feito no Windows) | `pip-compile` no Windows gerou lock que a CI e a VM não instalavam (fusopar-mcp) | instalação limpa a partir do lock passa na CI | fusopar-mcp (`requirements.lock` com hash + `pip-audit`) |
| 9 | **Health com a versão**: o endpoint devolve o SHA do commit em execução | "publicado" sem prova; o deploy precisa conferir a versão no ar | `curl` no health mostra o SHA | painel-relatórios (`/api/versao`), site_hubfinanceiro |
| 10 | **CI no PR**: lint + testes; Actions fixadas por SHA, `permissions: contents: read`, `concurrency`, `timeout-minutes` | merge pelo botão do GitHub pula hook local; `main` vermelha quebrou todo deploy seguinte (painel_cotacoes) | o PR mostra a CI rodando | hub-financeiro, Demandas-Compras, Fusopar-Learn (linter de workflow) |

**Antes de produção** (entregues pela `fusopar-deploy-setup`; a skill nova só lista e confere):

| # | Pilar | Por quê | Exemplo da casa |
|---|---|---|---|
| 11 | **Deploy versionado e repetível** (executor da `fusopar-deploy-setup`, fora do repositório, ou script em `deploy/`), sem valor de ambiente fixo, com backup em pasta exclusiva do projeto, rollback e conferência da versão no ar | rollback pegou backup de outro painel (Painel-Qualidade); script com valor do DEV reescreveria a produção (painel_cotacoes); 4 projetos sem script nenhum | Fusopar-Learn e Demandas-Compras (executor na VM), site-rh (build lado a lado), painel-relatórios (`deploy/`) |
| 12 | **Serviço systemd** escutando só em `127.0.0.1`, atrás do nginx, logs no journald; nunca `@reboot` + `nohup` + `pkill` por padrão amplo | serviços abertos em `0.0.0.0`; `pkill` que matava o processo errado (painel do varejo, bi_fusopar) | Painel-Qualidade, site_hubfinanceiro |
| 13 | **Alerta de rotina parada** quando o projeto tem job ou sincronização | captura parada 11 dias sem ninguém notar (Captura-XML) | — (lacuna da casa; a skill pede, não dá exemplo) |

**Hábitos** (vão no CLAUDE.md pelo modelo, não são pilares a montar):

- Funcionalidade nova visível ao usuário: esboço antes do código (coluna mergeada e revertida no mesmo dia, Painel-Qualidade).
- Branch de trabalho em worktree dentro do repositório; removido depois do PR.
- Nunca editar código na VM (cafedirecao e kanban tinham código só na VM).
- PR com base na branch de destino; depois do merge, conferir que chegou (PR empilhado que não chegou à `main`: hub-financeiro, site-rh, Captura-XML).

### Fluxo de branches por critério (`references/fluxo.md`)

**Com homologação** (`feat/`/`fix/` → PR para `develop` → DEV publicado sozinho e conferido pela versão → PR `develop` → `main` → produção) quando **qualquer** um vale:

- grava no D365 ou em outro sistema de origem;
- é usado por mais de um setor ou no dia a dia de produção/expedição;
- mexe em dado que não se refaz (financeiro, fiscal, cadastro).

**Direto** (`feat/`/`fix/` → PR para `main` → produção, DEV no PC) nos demais (painel só de leitura, uso de um setor).

A decisão e o motivo vão para o CLAUDE.md do projeto. Mudou o critério (o painel passou a gravar), muda o fluxo. Em ambos: PR obrigatório, CI verde antes do merge, produção só com pedido explícito.

### Mudanças fora da skill nova

- **`fusopar-novo-projeto`:** passo novo logo depois do CLAUDE.md, "Base que prova que funciona", chamando a `fusopar-base-projeto` no modo montar; no passo 2, apontar o modelo de CLAUDE.md da skill nova; no "Antes de começar", as perguntas que decidem o fluxo (grava no D365? quem usa?).
- **Hook `contexto_fusopar.sh`:** reconhecer também o dono `Fusopar-Parafusos` (hoje só `suportefusopar/`, e os 31 repositórios ativos estão na org) e imprimir o dono real no lembrete. Com CLAUDE.md presente, uma linha a mais: "para ver o que falta na base do projeto, `fusopar-base-projeto` (modo conferir)"; essa linha não cita `fusopar-novo-projeto` (o teste atual espera essa citação numa linha só). Continua só oferecendo.
- **Testes:** `fusopar-base-projeto` entra em `SKILLS_NOVAS`; teste do hook para remoto `Fusopar-Parafusos`.
- **Versão:** `0.4.0` e entrada no `CHANGELOG.md`.

## Deixado para quem implementar

- Redação de cada bloco de `pilares.md` e do esqueleto do CLAUDE.md, dentro dos limites acima.
- Como o modo montar adapta cada pilar a FastAPI e a Next.js (exemplos curtos por stack quando ajudar).
- Ordem exata dos passos da `fusopar-novo-projeto` depois da inserção.

## Depois deste trabalho (fora do escopo)

- Rodar o modo conferir no Painel-Qualidade e abrir o PR das lacunas pequenas (health com SHA, lock completo, trava de conexão real); migrations em PR separado.
- Avisar quem cuida da VM sobre a chave em texto no crontab e os serviços em `0.0.0.0`.
- Propor aos donos da `fusopar-deploy-setup` o ambiente DEV automático com conferência de versão.
