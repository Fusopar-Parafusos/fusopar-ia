# Checklist tecnico Fusopar

Aplicar somente ao escopo analisado. As seguintes condicoes foram observadas no piloto Painel de Cotacoes e devem inspirar verificacoes, nao ser assumidas como verdade universal.

## Ambientes e integracoes
- Garantir que DEV local usa sandbox FUSXP e bancos/schemas de DEV quando aplicavel; ausencia de `.env` nao pode cair silenciosamente em PROD.
- Analisar todos os bancos, APIs, SMTP, SQL Server e servicos reais que a mudanca usa, nao apenas conexao principal.
- Conferir controles de escrita, papeis e rotas administrativas; server-side autoriza independentemente de UI.
- D365 F&O: conferir paginação OData, entidades, empresa/site, limites, tratamento de HTTP 429/401/403, idempotencia em atualizacoes e diferenca entre TEST/XP/PROD.
- Postgres: usar queries parametrizadas, transacoes, timeout, pool, schemas e isolamento; nunca rodar migration real em review.
- Entra ID: tipos SPA/Web, redirect URI `localhost`, scopes, tokens, logout e permissao no backend.
- Tarefas cron e jobs de DEV nao devem disparar ações sobre PROD sem autorização.

## Trabalho Windows/Linux e IA
- Validar criacao de venv/node_modules localmente, nunca copiar binarios do Linux.
- Conferir `.gitattributes`, LF em `.sh`, `encoding="utf-8"` em leituras e gravacoes, paths multiplataforma.
- Checar que `localhost` nao resolve via forwarding automatico do VS Code Remote SSH para producao; selo DEV, versao/commit e origem dos dados devem confirmar o ambiente.
- Memoria e skills do Claude nao devem conter chaves, credenciais ou dados sigilosos versionados.

## Git, PR e CD
- Usar branch isolada por assunto, PR com descricao, plano de teste, impacto em dados e reversao.
- Hooks `pre-push` locais podem ser contornados e nao substituem status checks exigidos no servidor.
- Diferenciar `main` de commit efetivamente em producao. Verificar versao em execucao e healthchecks.
- Runner self-hosted na VM PROD deve ter permissao minima; PR nao confiavel nao executa codigo com credenciais privilegiadas.
- Segredos nunca interpolados diretamente em shell. Entradas de eventos GitHub em `run:` devem ser tratadas como nao confiaveis.
- `deploy.sh` com testes, backup, healthcheck e rollback; validar tambem rollback de dependencias e migrations quando aplicavel.
- Evitar dependencia de processo de PROD de sessao SSH, de runner ou de processos que herdam variaveis/descritores do job.
- Horario autorizado seg-sex 11:50-13:02 e 17:30-07:30; atencao especial a duracao dos testes antes do restart, horarios de borda e atrasos de `schedule`. Política dos fins de semana nao definida.

## Revisao de regra de negocio e retrospectiva
- Explicitar a premissa funcional da mudanca e de onde ela veio (pedido, issue, teste, documentacao, comportamento do D365).
- Investigar casos de borda de pedidos/linhas: site, deposito, liberacao parcial, mudanca concorrente e paginacao OData antes de afirmar que regra e geral.
- Se ja publicado, comparar o diff com o estado implantado somente por fontes autorizadas e observar se feature flags impedem a execucao.
- Mensagens de excecao exibidas ao usuario nao devem incluir URLs internas, filtros nem detalhes sensiveis; logar detalhes com redacao.
- Um workflow verde pode nao ter publicado. Nao afirmar sucesso operacional sem evidencia do deploy e do processo em execucao.
