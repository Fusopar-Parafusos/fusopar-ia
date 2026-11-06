---
name: fusopar-dev-migrate
description: Executar com Claude Code, de forma controlada, a migração de um projeto Fusopar da VM Ubuntu para desenvolvimento local Windows a partir de auditoria prévia aprovada. Recriar clone Git, dependências, configuração segura DEV, validações de banco, Entra, D365 sandbox e testes, sem tocar em produção; preparar handoff e desativação posterior do DEV remoto mediante aprovação.
---

# Migração DEV para Windows Fusopar (fase 2)

## Pré-condição inegociável
Exigir relatório `fusopar-dev-audit` do projeto, revisado por responsável humano, com `READY_FOR_MIGRATION`, repositório correto, commits preservados, mapeamento de variáveis e teste de diferenciação DEV/PROD. Caso contrário, **STOP** e executar apenas preflight. Nunca assumir permissão para alterar PROD, banco, Entra, DNS, runner, políticas do GitHub ou VM.

## Regra de execução
- A máquina Windows local é o destino de edição/Claude/compilação. GitHub é o remoto. VM atual continua PROD. Homologação compartilhada deve ter local próprio; não a converter em notebook pessoal.
- A cada etapa produzir evidência `PASS/FAIL/NOT_VERIFIED` e parar diante de risco de escrever em PROD. Solicitar confirmação antes de qualquer mudança fora do clone local: grants, `pg_hba.conf`, app registration, cron, firewall, deploy, secret distribution, branch rules.
- NÃO copiar `.env` de PROD, certificados privados, tokens, bancos vivos, `.git` da VM, `venv`, `node_modules` ou caches. Segredos DEV devem ser entregues por canal/cofre aprovado, com acesso mínimo; preferir criar `.env` local a partir de `.env.example`, nunca imprimir valores.
- Nunca executar `git push origin main`, merge na `main` ou deploy sem autorização explícita. Nunca desligar DEV VM antes de testes de uso real, monitoramento e aprovação. Um `git clone` local não valida isolamento.

## Execução por gates
### Gate 0: preservar e autorizar
- Confirmar relatório aprovado, backup do estado não versionado, `origin`, branch de referência e permissão de clone.
- Se VM contiver código único ou alterações desconhecidas, **STOP**. Normalizar preservação em branch com decisão humana; não sobrescrever.

### Gate 1: clone e ferramentas locais
- Verificar `git`, `gh`, VS Code/Claude Code, runtime exato do projeto, Docker/WSL quando aplicável, PowerShell, VPN.
- Fazer `git clone` em `C:\\dev\\<projeto>` (ou pasta aprovada). Usar credenciais GitHub **individuais** e `git status -sb`, `git log -1`, `git remote -v` para registrar SHA/identidade.
- Conferir `.gitattributes`; garantir scripts Linux com LF após revisão do impacto; checar `git ls-files --eol`. Não renormalizar centenas de arquivos sem PR próprio.
- Recriar `venv`/`node_modules` a partir de manifests e lockfiles, sem copiar ambiente Linux. Validar versões e imports.

### Gate 2: dados, rede e identidade DEV
- Configurar `.env` DEV por provedor de segredos aprovado; validar apenas nomes/booleanos/aliases não sensíveis. Conferir ambiente e schema **antes de ligar qualquer app**.
- Testar TCP e autenticação separadamente para **todos** os bancos/APIs/SMTP; sem transações de escrita em PROD. Se Postgres negar IP, documentar exceção necessária e pedir aprovação do DBA (TLS requerido quando aplicável); não replicar indiscriminadamente regra da VM.
- Validar credenciais D365 de sandbox, app registration Entra e redirect URI `localhost` correta para tipo de autenticação. Nunca reaproveitar client secret de PROD por conveniência.
- Neutralizar job/agendador local perigoso: rotinas de conciliação, envios, D365 OData e automatismos externos em modo dry-run/desativado até homologação.

### Gate 3: garantir identidade do processo
- Desativar encaminhamento automático de portas remoto apenas com aprovação na configuração local apropriada. Antes de abrir a aplicação, mapear listener da porta via `Get-NetTCPConnection`, processo dono e janela VS Code correspondente.
- Abrir app em `localhost`, checar selo DEV, commit, URL alvo e dados-canário de sandbox seguros; não usar mutação para descobrir se está em PROD. Se túnel/ambiente não for inequívoco, **STOP**.
- Rodar testes unitários/integrados com alvos DEV e testes end-to-end seguros; testar PDF/Excel, auth, todas as dependências e reinício/hot reload. Guardar duração e logs sanitizados.

### Gate 4: Git e colaboração
- Fluxo: atualizar `main` com `git pull --ff-only`, criar branch `feat/`, `fix/` ou `chore/` a partir de `main`, trabalhar, `git diff`, testes, commit, `git push -u origin <branch>`, PR de revisão, CI, merge autorizado.
- Priorizar PR + CI e revisão Claude como segunda opinião; aprovação IA **não é** substituto de teste, análise humana mínima e permissão de merge. Evitar merge local direto como política padrão. Não executar merge/publicação nesta skill sem autorização.
- Proibir editar direto em PROD. Nenhum segredo, `.env` ou logs com dados privados em commit.

### Gate 5: transição e pós-migração
- Preparar relatório `DEV_LOCAL_VALIDATED` com cada gate, SHA, evidências, tempo de testes, pendências, plano de rollback e risco residual. Não afirmar migrado se um banco ou fluxo crítico não foi testado.
- Fazer um ciclo de trabalho real e observar consumo/erros antes de pedir aprovação para desativar ambiente DEV antigo. Homologação compartilhada precisa de plano independente.
- Desativar serviços, cron e rota nginx antigos somente em janela aprovada, com backup, inventário de consumidores e rollback testado; esta skill **não** faz a desativação automaticamente.

## Contrato de entrega
Tabela por gate: `PASS/FAIL/NOT_VERIFIED`, comando/teste e evidência sanitizada; matriz de conexão DEV/PROD; SHA do clone; lista de segredos não copiados; alterações realizadas e pendências; próximo passo explícito. Se falhar, não mascarar nem seguir adiante.
