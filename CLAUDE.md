# fusopar-ia

Marketplace e plugin `fusopar` do Claude Code: skills e regras comuns da TI/IA da Fusopar. Desenho em `docs/superpowers/specs/2026-11-06-plugin-fusopar-design.md`; planos em `docs/superpowers/plans/`.

## Comandos

- Ambiente: `py -3.12 -m venv .venv` e `.venv/Scripts/python.exe -m pip install -r requirements-ci.txt`
- Testes: `.venv/Scripts/python.exe -m pytest -q tests` (inclui o hook em `tests/test_hook_contexto.py`, que precisa de `bash` e `git` no PATH; no Windows, o Git Bash)
- Testes que vêm nas skills: `python -m unittest discover -s plugins/fusopar/skills/fusopar-deploy-setup/scripts/tests` e `python -m unittest discover -s plugins/fusopar/skills/preparing-git-repositories/tests`
- Segredo: `python scripts/varrer_segredos.py .`
- Plugin: `claude plugin validate .` e `claude plugin validate plugins/fusopar`

## Regras que não se negociam

- Mudança só por PR, lido por um colega antes do merge (conta do GitHub compartilhada: é combinado, não proteção).
- Qualquer skill mudou → no mesmo PR: versão nova no `plugin.json` e entrada no `CHANGELOG.md`.
- Uma das 8 skills migradas de `P:` mudou → também regenere o `ORIGEM.sha256` (`python scripts/gerar_manifesto_origem.py plugins/fusopar/skills plugins/fusopar/skills/ORIGEM.sha256`; regenerado no lugar, ele só cobre as 8 migradas). As skills escritas aqui (`fusopar-base-projeto`, `fusopar-d365`, `fusopar-email`, `fusopar-mapa-projetos`, `fusopar-megafone`, `fusopar-novo-projeto`) não entram no manifesto.
- A varredura acusou algo numa skill? Pare e mostre ao usuário. Nunca crie exceção na varredura para a CI passar.
- `P:\TI\IA\skills` só se lê; não se escreve nem se apaga.
- Nada de segredo, chave, senha, connection string ou e-mail pessoal no repositório.
- O plugin nunca contradiz o CLAUDE.md de um projeto; o do projeto vence.
- Português do Brasil em documentação, mensagens de teste e commits.
- Fim de linha LF (`.gitattributes`); binários marcados como `binary`.
