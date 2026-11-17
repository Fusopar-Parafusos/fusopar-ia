# Os 13 pilares

Cada bloco: **Aplica quando** (condição para o pilar valer), **Por quê** (incidente da casa ou evidência externa), **Como provar** (o que mostrar para dizer "pronto"), **Exemplo da casa** (onde ver o padrão funcionando), **Quando** (dia zero ou antes de produção).

Os exemplos foram conferidos em 17/11/2026. Projeto citado sem caminho: o padrão existe, o arquivo exato não foi confirmado; procure no repositório.

`PARCIAL` = existe, mas falta a parte que o "Por quê" exige (ex.: há `conftest`, mas ele não força as variáveis).

## Quando cada pilar se aplica

- **Sempre:** 1, 2, 8, 10.
- **Tem servidor web:** 9, 12.
- **Tem banco próprio:** 7 e a parte de banco do 3.
- **Fala com serviço externo** (D365, Entra, Graph, réplica): 3 e 4.
- **Tem tela:** 5.
- **Tem DEV e PROD:** 6, 11.
- **Tem rotina ou sincronização:** 13.

## Ordem de risco

Ordem: 3, 6, 2, 11, 10, 9, 7, 8, 12, 13, 5, 4, 1

Primeiro o que já tocou produção ou dado real (teste em banco real, ambiente trocado, segredo exposto, deploy sem volta); por último o que só deixa a IA mais lenta.

---

## 1. CLAUDE.md curto

**Aplica quando:** sempre.

**Por quê:** arquivo de contexto longo ou gerado automaticamente não aumenta o acerto e encarece a sessão em mais de 20% (estudo da ETH Zurich, 2026); os que funcionam trazem comandos exatos e limites "sempre / perguntar / nunca" (análise do GitHub em 2.500 repositórios). Regra do time: projeto sem CLAUDE.md começa por ele.

**Como provar:** o arquivo existe, tem menos de 200 linhas, segue `claude-md.md`, e os comandos dele rodam como escritos.

**Exemplo da casa:** fusopar-mcp (`CLAUDE.md`, curto); bi_fusopar (`CLAUDE.md`, seção "O que já derrubou o site").

**Quando:** dia zero.

## 2. Travas versionadas em `.claude/settings.json`

**Aplica quando:** sempre.

**Por quê:** regra que não pode ter exceção precisa ser trava, não texto (docs do Claude Code). Em 17/11/2026, quase nenhum repositório ativo da org versionava esse arquivo; o painel-relatórios versiona, bloqueia o D365, mas deixa o `.env` livre para leitura.

**Como provar:** o arquivo está no git e contém o bloco abaixo.

Bloco-padrão:

- `deny` fixo: `Read` e `Edit` de `**/.env` e de cada variante que o projeto usa, nomeada uma a uma (ex.: `**/.env.local`, `**/.env.dev`, `**/.env.producao`), e dos arquivos de credencial que o projeto tiver. Não use um curinga depois de `.env.`: `deny` vence `allow`, e ele bloquearia também o `.env.example`, que a IA precisa ler.
- `ask`: os comandos que publicam ou reiniciam produção **deste projeto** (o script de deploy, o `ssh` que o chama), montados a partir do fluxo escolhido.
- Escrita no D365: decisão do projeto pela `fusopar-d365`; o bloco dela se soma a este.

**Exemplo da casa:** Painel-Qualidade (`.claude/settings.json`, com `deny` do `.env` e do D365 e `ask` no publicar); queries-michael (`.claude/settings.json`, `deny` da credencial).

**Quando:** dia zero.

## 3. Testes isolados de verdade

**Aplica quando:** tem banco próprio ou fala com serviço externo.

**Por quê:** um teste gravou uma linha real em produção (painel_cotacoes, 31/08/2026). Cinco testes mudavam de resultado dentro do clone de DEV porque o carregador de configuração lia o `.env` da pasta (Painel-Qualidade). Duas regras: o setup de teste **força** as variáveis (não `setdefault`) e uma fixture automática **falha** em qualquer conexão real com banco, D365 ou pedido de token.

**Como provar:** a suíte roda sem rede e sem `.env`; um teste feito de propósito para conectar de verdade falha com mensagem clara.

**Exemplo da casa:** painel_cotacoes (`tests/conftest.py`, `postgres_do_painel_bloqueado`); Painel-Qualidade (`tests/conftest.py`, variáveis forçadas); hub-automacoes (trava de pedido de token ao D365 nos testes).

**Quando:** dia zero.

## 4. Dublês dos serviços externos

**Aplica quando:** fala com serviço externo.

**Por quê:** é o que deixa a IA testar login, tela e gravação sem o ERP nem o Entra. Sem dublê, o teste vira só unidade solta ou sai para a rede.

**Como provar:** testes de rota com login e D365 simulados passam; o dublê devolve dados no formato real (confirmado pelo MCP do D365 ou por resposta gravada).

**Exemplo da casa:** Painel-Qualidade (`tests/entra_falso.py`); fusopar-mcp (`tests/conftest.py`, `FakeJWKClient`).

**Quando:** dia zero.

## 5. Modo local sem `.env`

**Aplica quando:** tem tela.

**Por quê:** a IA sobe o app, abre a tela no navegador e confere sozinha, sem login real nem ERP. É a parte do ciclo de verificação que os testes não cobrem.

**Como provar:** um comando sobe o app com banco em memória, usuário simulado e dublês; a tela abre no navegador do app; o modo se recusa a rodar com ambiente de produção. `.claude/launch.json` tem só caminhos relativos ao repositório.

**Exemplo da casa:** Painel-Qualidade (`scripts/painel_local.py`); painel-relatórios (`src/lib/db.ts`, banco PGlite local).

**Quando:** dia zero.

## 6. Ambiente declarado e trava no boot

**Aplica quando:** tem DEV e PROD.

**Por quê:** produção já subiu com o prefixo do DEV; um UPDATE "do DEV" rodou na produção (bi_fusopar, 05/10/2026). Uma variável de ambiente com valores fechados (ex.: `producao`, `dev`) decide o ambiente; o app recusa subir com ela vazia, desconhecida, ou com credencial de produção no DEV. O DEV mostra uma tarja visível.

**Como provar:** subir com a variável vazia falha; o DEV mostra a tarja; SQL "só do DEV" confere o nome do banco antes de rodar.

**Exemplo da casa:** Painel-Qualidade (`APP_ENV` declarado na unit do systemd, não no `.env`); kanban e painel_cipa (trava no boot).

**Quando:** dia zero.

## 7. Migrations versionadas desde a primeira tabela

**Aplica quando:** tem banco próprio.

**Por quê:** `create_all` mais `ALTER TABLE` à mão não tem histórico nem volta; adotar migrations com o banco cheio é caro. Alembic, Prisma Migrate ou SQL numerado com tabela de controle.

**Como provar:** existe a pasta de migrations, um comando aplica, e o deploy recusa publicar com migration pendente.

**Exemplo da casa:** painel-relatórios (`sql/001_inicial.sql` em diante); site-rh (`deploy/deploy.sh` confere a migration aplicada antes de publicar).

**Quando:** dia zero.

## 8. Dependências travadas

**Aplica quando:** sempre.

**Por quê:** instalação reproduzível na CI e na VM. Lock gerado no Windows sem marcador de plataforma não instalava na CI nem na VM Linux (fusopar-mcp).

**Como provar:** instalação limpa a partir do lockfile passa na CI; com hash quando o gerenciador permite.

**Exemplo da casa:** fusopar-mcp (`requirements.in` e `requirements.lock` com hash, mais `pip-audit`); projetos Node com `package-lock.json` e `npm ci`.

**Quando:** dia zero.

## 9. Health com a versão

**Aplica quando:** tem servidor web.

**Por quê:** "publicado" precisa de prova. O endpoint de saúde devolve o SHA do commit em execução, e o deploy confere esse SHA. Sem isso, a prova vira ler log.

**Como provar:** uma chamada ao endpoint mostra o SHA igual ao do commit publicado.

**Exemplo da casa:** painel-relatórios (`src/app/api/versao/route.ts`).

**Quando:** dia zero.

## 10. CI no PR

**Aplica quando:** sempre.

**Por quê:** merge pelo botão do GitHub pula hook local; uma `main` vermelha fez todo deploy seguinte falhar (painel_cotacoes). Lint mais testes em todo PR; Actions fixadas por SHA, `permissions: contents: read`, `concurrency` e `timeout-minutes`.

**Como provar:** o PR mostra a CI rodando e verde; os `uses:` apontam para SHA.

**Exemplo da casa:** hub-financeiro (`.github/workflows/ci.yml`); Fusopar-Learn (`deploy/ci/check_workflow.py`, linter de segurança dos workflows).

**Quando:** dia zero.

## 11. Deploy versionado com rollback

**Aplica quando:** tem DEV e PROD.

**Por quê:** o rollback pegou o backup de outro painel (Painel-Qualidade, até 30/09/2026); script com valor do DEV reescreveria a produção (painel_cotacoes); vários projetos não têm script nenhum. O deploy é versionado e repetível, sem valor de ambiente fixo, com backup em pasta exclusiva do projeto, conferência da versão no ar (pilar 9) e rollback.

Duas formas valem:

- **Executor da `fusopar-deploy-setup`** (o caminho da casa para projeto novo): o executor e a configuração por app ficam **fora do repositório**, na VM; no repositório ficam o workflow que pede o deploy e a documentação da configuração.
- **Script no repositório** (`deploy/`), em projeto que ainda não migrou para o executor.

**Como provar:** com o executor, o histórico de estados mostra `DEPLOYED` com o SHA conferido; com script, `deploy/` existe no git, um ensaio mostra os passos e o último deploy registra o SHA.

**Exemplo da casa:** Demandas-Compras (`deploy/fusopar-deploy.sh`, executor na VM); site-rh (`deploy/deploy.sh`, build lado a lado); painel-relatórios (`deploy/`). Entregue pela `fusopar-deploy-setup`.

**Quando:** antes de produção.

## 12. Serviço systemd atrás do nginx

**Aplica quando:** tem servidor web.

**Por quê:** vários serviços da VM escutam em todas as interfaces, sem passar pelo nginx; `pkill` por padrão amplo já derrubou o processo errado (painel do varejo, bi_fusopar). Unit systemd própria, escutando só em loopback, `Restart=on-failure`, logs no journald. Nada de `@reboot` com `nohup` e watchdog por `pgrep`.

**Como provar:** a unit existe (versionada no repositório, como modelo); a porta escuta só em loopback; o log aparece no `journalctl`.

**Exemplo da casa:** Painel-Qualidade (unit por ambiente, descrita em `docs/deployment.md`).

**Quando:** antes de produção.

## 13. Alerta de rotina parada

**Aplica quando:** tem rotina ou sincronização.

**Por quê:** uma captura ficou parada 11 dias sem ninguém notar (Captura-XML). Rotina que falha em silêncio é dado velho na tela.

**Como provar:** parar a rotina de propósito no DEV gera aviso (e-mail ou mensagem) dentro do prazo combinado.

**Exemplo da casa:** nenhum completo ainda; o painel_cotacoes avisa por e-mail quando o deploy falha, e a `fusopar-email` tem o modelo de aviso de erro técnico.

**Quando:** antes de produção.
