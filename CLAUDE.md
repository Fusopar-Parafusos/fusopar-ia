# fusopar-ia

Marketplace e plugin `fusopar` do Claude Code: skills e regras comuns da TI/IA da Fusopar. Desenho em `docs/superpowers/specs/2026-11-06-plugin-fusopar-design.md`; planos em `docs/superpowers/plans/`.

Layout: `.claude-plugin/marketplace.json` (marketplace), `plugins/fusopar/{.claude-plugin/plugin.json,CHANGELOG.md,hooks/,skills/}`, `scripts/` (varredura, manifesto, exemplos de e-mail), `tests/`. A CI em `.github/workflows/ci.yml` espelha os comandos abaixo; PR vai direto para `main` (não há `develop`).

## Comandos

- Ambiente: `py -3.12 -m venv .venv` e `.venv/Scripts/python.exe -m pip install -r requirements-ci.txt`
- Testes: `.venv/Scripts/python.exe -m pytest -q tests` (o hook em `tests/test_hook_contexto.py` precisa de `bash` e `git` no PATH, no Windows o Git Bash; os testes JS do e-mail precisam de `node` no PATH e, sem ele, são pulados em silêncio: confira que não saíram como `skipped`)
- Testes que vêm nas skills: `.venv/Scripts/python.exe -m unittest discover -s plugins/fusopar/skills/fusopar-deploy-setup/scripts/tests` e `.venv/Scripts/python.exe -m unittest discover -s plugins/fusopar/skills/preparing-git-repositories/tests`
- Segredo: `.venv/Scripts/python.exe scripts/varrer_segredos.py .`
- Plugin: `claude plugin validate .` e `claude plugin validate plugins/fusopar`

## Regras que não se negociam

- Mudança só por PR, lido por um colega antes do merge (conta do GitHub compartilhada: é combinado, não proteção).
- Qualquer skill mudou → no mesmo PR: versão nova no `plugin.json` e entrada no `CHANGELOG.md`.
- `description` do SKILL.md: até 300 caracteres (entra no contexto de toda sessão), `name` igual à pasta; o título da versão no `CHANGELOG.md` é `## X.Y.Z`.
- `fusopar-email`: o modelo existe em duas versões (`assets/email-fusopar.js` e `assets/email_fusopar.html.j2`) que têm de dar a mesma saída; mudou uma, mude a outra e rode `.venv/Scripts/python.exe scripts/gerar_exemplos_email.py` (o teste falha com exemplo desatualizado).
- Uma das 8 skills migradas de `P:` mudou → também regenere o `ORIGEM.sha256` (`.venv/Scripts/python.exe scripts/gerar_manifesto_origem.py plugins/fusopar/skills plugins/fusopar/skills/ORIGEM.sha256`; regenerado no lugar, ele só cobre as 8 migradas). As skills escritas aqui (`fusopar-base-projeto`, `fusopar-d365`, `fusopar-email`, `fusopar-mapa-projetos`, `fusopar-megafone`, `fusopar-novo-projeto`, `fusopar-xpp`) não entram no manifesto.
- A varredura acusou algo numa skill? Pare e mostre ao usuário. Nunca crie exceção na varredura para a CI passar.
- `P:\TI\IA\skills` só se lê; não se escreve nem se apaga.
- Nada de segredo, chave, senha, connection string ou e-mail pessoal no repositório.
- O plugin nunca contradiz o CLAUDE.md de um projeto; o do projeto vence.
- Português do Brasil em documentação, mensagens de teste e commits.
- Fim de linha LF (`.gitattributes`); binários marcados como `binary`.
