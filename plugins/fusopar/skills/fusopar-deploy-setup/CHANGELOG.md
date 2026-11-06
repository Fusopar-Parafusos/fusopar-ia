# Changelog

## 1.0.0 — 2026-10-30
- Versão inicial, a partir do estudo do piloto de deploy automático do Painel de Cotações (out/2026).
- Gates 0–6 com autorização por ação para infraestrutura e primeiro deploy.
- Arquitetura-alvo: CI em runner do GitHub, runner self-hosted sem privilégio, executor de deploy controlado fora do repositório, app como serviço systemd próprio.
- Janela Fusopar (seg–sex 12:30–13:00 e 17:30–07:30; feriados o dia inteiro; fim de semana bloqueado) conferida no ponto de não retorno: `scripts/deploy_window.py` com testes.
- Gatilho de pendentes por timer na VM (a cada 5 min) em vez de `schedule` do Actions.
- Políticas decididas: merge pelo Pull Request; emergência autorizada pelo autor/responsável do projeto.
- Estados de deploy, histórico JSONL e classificação PREPARADO / VALIDADO / IMPLANTADO.
- Rollback por stack (releases por diretório, imagens por SHA); migrations nunca revertidas automaticamente.
- `scripts/check_workflow.py`: linter de segurança de workflows (permissões, injeção, runner self-hosted em PR, pinagem por SHA).
- `deploy-windows.md` e `release-windows.md` do esboço inicial unificados em `windows-workflow.md` (a produção não roda no Windows; os dois cobririam o mesmo caminho do desenvolvedor).
