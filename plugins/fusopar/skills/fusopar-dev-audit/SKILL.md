---
name: fusopar-dev-audit
description: Auditar com Claude Code um projeto Fusopar hoje desenvolvido na VM Linux e preparar sua migração para desenvolvimento local Windows. Usar antes de clonar, configurar credenciais, editar scripts ou desativar qualquer ambiente, identificando Git, serviços, dependências, riscos DEV/PROD e plano verificável de migração.
---

# Auditoria pré-migração Fusopar (fase 1)

## Objetivo e limite
Produzir um diagnóstico factual e um contrato de migração por projeto. Esta skill NÃO migra, NÃO corrige automaticamente o servidor, NÃO publica e NÃO manipula segredos. Solicitar somente nome/caminho do projeto e acesso já concedido; descobrir o resto por inspeção. Se faltar acesso, marcar `NOT_VERIFIED`.

## Regras mandatórias
1. Começar com inventário somente leitura e declarar host, usuário, data, ambiente, projeto e comandos executados.
2. Não executar `git pull`, `fetch`, `checkout`, `reset`, `clean`, `stash`, push ou alterações do sistema na VM. Usar `git --no-optional-locks` nas consultas que o suportarem. Não abrir arquivos `.env` para exibir valores; examinar somente nomes das chaves, flags e destinos sanitizados, quando autorizado.
3. Proibir edição direta, testes mutáveis ou comandos destrutivos em PROD. Não encerrar SSH, serviços, crons, processos, containers, nem alterar firewall, banco, Entra, runner ou permissões.
4. Não presumir que `~/projeto` é PROD e `~/dev/projeto` é DEV: verificar portas, serviços, nginx, branch, configuração e dependências. Não presumir que `main` reflete o processo em execução.
5. Distinguir `CONFIRMADO`, `PROVÁVEL`, `NÃO VERIFICADO`; nunca afirmar que Git acompanha arquivos ignorados, que swap alto sozinho comprova incidente, ou que autenticação no navegador prova conectividade à base de DEV.
6. Não copiar credenciais PROD para o PC; planejar credenciais DEV individuais com privilégio mínimo. Nunca registrar segredos no relatório, Git ou logs.
7. Qualquer possível correção deve virar proposta isolada com risco, rollback e aprovação humana explícita. Não executá-la nesta fase.

## Etapas da auditoria
### A. Delimitar escopo
- Identificar código-fonte PROD, DEV, homologação compartilhada e repositório GitHub; dono e URLs sem dados sensíveis.
- Identificar se há código apenas na VM: worktree suja, arquivos untracked, stash, commits à frente da referência remota *local* (esta referência pode estar desatualizada).
- Se houver qualquer trabalho não preservado, marcar `BLOCKER` antes de qualquer migração e solicitar plano de salvamento em branch/backup após revisão humana.

### B. Mapear execução e dependências
- Descobrir tecnologia e versões (Python, Node, PowerShell, Docker); scripts e testes; `requirements`, lockfiles, `.gitattributes`, `.gitignore`, `CLAUDE.md`, `.claude/skills`, MCP e memória por caminho.
- Identificar processos via systemd sistema/usuário, Docker Compose, PM2, cron/watchdogs e SSH; portas, proxy, jobs e triggers de DEV que poderiam afetar D365, banco ou PROD.
- Identificar fontes de configuração por **nome de variável**: bancos, schemas, endpoints D365, Azure/Entra, SMTP, arquivos não versionados, cache e storage. Nunca publicar valores de segredos.
- Verificar isolamento de dados, credenciais e conta de deploy. Investigar VPN, TLS, `pg_hba`, redirect URI localhost e dependências de serviços internos.

### C. Testar hipóteses sem contaminar a evidência
- Planejar testes futuros que distingam túnel VS Code de processo local (`Get-NetTCPConnection`), sandbox de PROD (badge/endpoint/canário seguro), conectividade TCP de autenticação DB, commit em disco de commit em execução.
- Identificar incompatibilidades Linux/Windows: LF/CRLF, `encoding`, paths, bibliotecas nativas, shell, permissões, Py/Node version, binários e navegador.
- Verificar status de CI, revisão por PR, hooks, runners, deploy/rollback, janelas e observabilidade. Não copiar automaticamente o pipeline existente para novo projeto.

## Saída obrigatória
Criar **`docs/migracao/<projeto>-preflight.md` apenas no workspace local autorizado**; se a sessão está somente na VM, apresentar o relatório no chat sem criar arquivo lá. Estrutura:
1. Escopo e evidências (comandos, momento, ambiente)
2. Inventário DEV / homologação / PROD
3. Estado Git: commits não publicados, alteração não versionada, dependências ignoradas
4. Matriz de serviços e dados (nomes de variáveis; valores ocultos)
5. Compatibilidade Windows e pré-requisitos locais
6. Riscos de acesso indevido a PROD
7. Arquivos e configuração a recriar (sem valores)
8. Plano por fases e rollback, com `STOP/GO` e responsáveis
9. Critérios de aceite e testes end-to-end obrigatórios
10. Pendências, bloqueadores e o que não foi comprovado

## Handoff
Entregar um checklist `READY_FOR_MIGRATION` apenas se PROD está identificado, código preservado, DEV isolável, dependências mapeadas e nenhum bloqueador crítico sem plano. Mesmo com READY, **parar** e solicitar aprovação explícita para executar a fase 2 `fusopar-dev-migrate`.
