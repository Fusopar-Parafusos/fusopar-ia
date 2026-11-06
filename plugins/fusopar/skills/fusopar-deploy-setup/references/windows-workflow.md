# Lado do desenvolvedor (Windows)

A produção nunca roda no Windows. Este arquivo cobre o caminho de uma mudança da máquina do desenvolvedor até o merge. Recriar o ambiente DEV é `fusopar-dev-migrate`; revisar o diff é `fusopar-code-review`.

## 1. Fluxo padrão Fusopar

```powershell
git switch main
git pull --ff-only                       # main local = GitHub
git switch -c feat/descricao-curta       # feat/ fix/ chore/ ci/ — sempre a partir da main
# editar, testar localmente (app DEV, testes)
git add <arquivos>; git commit           # mensagem descritiva, uma branch por assunto
git push -u origin feat/descricao-curta
gh pr create --base main --fill          # PR = ponto de revisão
```

Depois: CI verde no PR → `fusopar-code-review` → aprovação humana → **merge pelo PR**.

**Merge na `main` ≠ implantado.** Após o merge, o estado do deploy é `READY_FOR_DEPLOY` ou `WAITING_WINDOW` até o executor registrar `DEPLOYED`. Conferir antes de dizer que "está no ar":

```powershell
gh run list -w "Deploy produção" -L 5     # o run terminou?
# e o estado do executor / endpoint de versão (ver deploy-linux.md)
```

## 2. Por que merge pelo PR (e não merge local + push)

O piloto fazia merge local para que o hook `pre-push` rodasse os testes, porque o plano do GitHub não oferecia branch protection. Com CI no PR e o executor recusando SHA sem CI verde, o motivo desaparece:

| | Merge local + hook | Merge pelo PR + CI |
|---|---|---|
| Testes antes da `main` | só se o hook estiver ativo e não for pulado | sempre, no runner do GitHub |
| Revisão | opcional | o PR é o lugar dela |
| Identidade | quem fez o push | registrada no PR |
| Funciona sem a máquina do autor | não | sim |

Hooks locais continuam úteis para **feedback rápido** (lint, testes curtos), nunca como controle.

## 3. Hook local opcional

- Versionar em `.githooks/` e ativar por clone: `git config core.hooksPath .githooks`.
- Rodar no Git Bash (vem com o Git for Windows): procurar `venv/Scripts/python.exe` e `venv/bin/python`.
- Não rodar a suíte inteira se ela passar de ~1–2 min: o CI faz isso.

## 4. Script auxiliar de publicação (opcional)

Se o projeto quiser um comando único no Windows, ele **abre o PR e mostra o estado**, em vez de fazer merge local:

```text
publicar.ps1 <branch>
  1. pasta limpa? branch existe e tem commits além da main?
  2. git push -u origin <branch>
  3. gh pr create (ou mostra o PR existente) e gh pr checks --watch
  4. imprime o link do PR e: "merge depende de revisão; deploy acontece na próxima janela"
```

Não reimplementar a regra da janela no PowerShell. Se quiser informar "quando vai ao ar", chamar `deploy_window.py --now <agora> --json` e mostrar `next_window_start`.

Pegadinhas de PowerShell que o piloto encontrou: função chamada `Git` recursa em `& git` (o PowerShell ignora maiúsculas); no 5.1 o git escreve mensagens normais no stderr, então `ErrorActionPreference='Stop'` quebra o script — conferir `$LASTEXITCODE` a cada chamada; salvar `.ps1` com acentos em UTF-8 **com BOM**.

## 5. Fim de linha e encoding

- `.gitattributes` com `* text=auto eol=lf` (scripts `.sh` executados no Linux quebram com CRLF). Conferir com `git ls-files --eol`.
- Python no Windows: `open()`/`read_text()` sem `encoding="utf-8"` usa cp1252 e quebra testes que passam no Linux.
- `zoneinfo` no Windows **não tem** base de fusos: instalar `tzdata` no venv se algum código local usar `ZoneInfo("America/Sao_Paulo")`. Na VM Linux a base vem do sistema.
