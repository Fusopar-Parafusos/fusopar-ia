# Base de projeto Fusopar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Criar a skill `fusopar-base-projeto` (modos montar e conferir, 13 pilares), ligá-la à `fusopar-novo-projeto` e fazer o hook reconhecer a org `Fusopar-Parafusos`.

**Architecture:** Skill de texto (`SKILL.md` curto + 3 arquivos em `references/`), validada por um teste estrutural novo e pelos testes existentes do repositório. O hook bash ganha a segunda org e uma linha de oferta do modo conferir. Versão 0.4.0.

**Tech Stack:** Markdown, bash, pytest, `claude plugin validate`.

**Spec:** `docs/superpowers/specs/2026-11-17-base-projeto-design.md` (ler inteiro antes de qualquer tarefa; o conteúdo dos pilares, o critério de fluxo, a ordem de risco e o bloco-padrão do pilar 2 vêm de lá, não deste plano).

## Global Constraints

- Português do Brasil em tudo (skill, testes, commits). Fim de linha LF.
- Skill nova sem IP, host do D365, GUID, e-mail nem URL fora de `github.com`/`learn.microsoft.com` (`tests/test_skills_novas.py`). Exemplos citam nome do projeto e caminho de arquivo, nunca endereço.
- Toda skill citada precisa existir; nomes de projeto que começam com `fusopar-` e não são skill vão em `NOMES_DE_PROJETO`.
- `description` do frontmatter até 300 caracteres; `name` igual ao nome da pasta.
- Não tocar nas 8 skills migradas de `P:` nem no `ORIGEM.sha256`.
- `SKILL.md` da skill nova com até ~120 linhas.
- Versão `0.4.0` no `plugin.json` e entrada `## 0.4.0` no `CHANGELOG.md`.
- Mudança só por PR para `main`; branch `feat/base-projeto`. Nada de merge.
- Ambiente: `.venv/Scripts/python.exe` (criar com `py -3.12 -m venv .venv` e `pip install -r requirements-ci.txt` se não existir).

## Review Focus

- Remoto `Fusopar-Parafusos` em todas as formas (https, ssh, alias ssh, sem `.git`, barra final, caixa diferente) → lembrete com o dono real, ex.: `Projeto Fusopar (Fusopar-Parafusos/x)`. Teste na Tarefa 1.
- Dono parecido (`Fusopar-Parafusos-x`, `notFusopar-Parafusos`, `Fusopar-Parafusos/x/y`) → nada impresso. Teste na Tarefa 1.
- Com CLAUDE.md, a linha do modo conferir aparece e não cita `fusopar-novo-projeto` (o teste existente espera essa citação só sem CLAUDE.md). Teste na Tarefa 1.
- Pilar sem "Aplica quando", "Por quê" ou "Como provar", ou ordem de risco que pula/repete pilar → o modo conferir fica inconsistente. Teste na Tarefa 2.
- Exemplo da casa apontando para arquivo que não existe → a skill manda a pessoa para lugar nenhum. Passo de conferência na Tarefa 2 (não há teste automático entre repositórios).

---

### Task 1: Hook reconhece `Fusopar-Parafusos` e oferece o modo conferir

**Files:**
- Modify: `plugins/fusopar/hooks/contexto_fusopar.sh`
- Modify: `plugins/fusopar/hooks/hooks.json` (só o campo `description`: "...só em repositórios suportefusopar/ e Fusopar-Parafusos/.")
- Test: `tests/test_hook_contexto.py`
- Commit junto: `docs/superpowers/specs/2026-11-17-base-projeto-design.md`, `docs/superpowers/plans/2026-11-17-base-projeto.md`

**Interfaces:**
- Produces: o hook imprime `Projeto Fusopar (<dono>/<repo>)` com o dono como está no remoto; com CLAUDE.md, imprime uma linha contendo `fusopar-base-projeto` e `conferir`.

- [ ] **Step 0: Branch**

Run: `git switch -c feat/base-projeto`

- [ ] **Step 1: Testes que falham**

Em `tests/test_hook_contexto.py`:
- `test_org_fusopar_parafusos_imprime_lembrete`, parametrizado com `https://github.com/Fusopar-Parafusos/x.git`, `git@github.com:Fusopar-Parafusos/x.git`, `git@github-fusopar:Fusopar-Parafusos/x.git`, `https://github.com/Fusopar-Parafusos/x`, `https://github.com/Fusopar-Parafusos/x/`, `https://github.com/fusopar-parafusos/x.git`: `returncode == 0`, `"CLAUDE.md deste projeto vence" in stdout`, e `"/x)" in stdout` e `"Projeto Fusopar (" in stdout`.
- `test_dono_real_aparece_no_lembrete`: remoto `https://github.com/Fusopar-Parafusos/x.git` → `"Projeto Fusopar (Fusopar-Parafusos/x)" in stdout`.
- Acrescentar ao parametrize de `test_dono_parecido_nao_imprime_nada`: `https://github.com/notFusopar-Parafusos/x.git`, `https://github.com/Fusopar-Parafusos-x/x.git`, `https://github.com/Fusopar-Parafusos/x/y.git`.
- `test_com_claude_md_oferece_conferir`: remoto suportefusopar, com CLAUDE.md → existe exatamente uma linha com `fusopar-base-projeto`, ela contém `conferir`, e `"fusopar-novo-projeto" not in stdout`.
- `test_sem_claude_md_nao_oferece_conferir`: sem CLAUDE.md → `"fusopar-base-projeto" not in stdout`.

- [ ] **Step 2: Rodar e ver falhar**

Run: `.venv/Scripts/python.exe -m pytest -q tests/test_hook_contexto.py`
Expected: falham os testes novos de `Fusopar-Parafusos` e de `conferir`; os antigos passam.

- [ ] **Step 3: Implementar no `contexto_fusopar.sh`**

Regex com os dois donos, capturando o dono: `[:/](suportefusopar|fusopar-parafusos)/([^/]+)$` com `nocasematch`; `dono=${BASH_REMATCH[1]}`, `repo=${BASH_REMATCH[2]%.git}`; cabeçalho `Projeto Fusopar ($dono/$repo)`. No ramo com CLAUDE.md (o `if` atual vira `if/else`), a linha: `- Para ver o que falta na base do projeto (testes isolados, travas, versão no ar...), ofereça a skill fusopar-base-projeto no modo conferir (só ofereça).` Atualizar o comentário do topo para citar as duas orgs. Total de linhas impressas continua ≤ 15.

- [ ] **Step 4: Rodar e ver passar**

Run: `.venv/Scripts/python.exe -m pytest -q tests/test_hook_contexto.py`
Expected: todos passam.

Nota: `tests/test_skills_novas.py::test_skills_citadas_existem` vai acusar `fusopar-base-projeto` no hook até a Tarefa 2 criar a pasta. Esperado; não criar exceção.

- [ ] **Step 5: Commit**

```bash
git add plugins/fusopar/hooks tests/test_hook_contexto.py docs/superpowers/specs/2026-11-17-base-projeto-design.md docs/superpowers/plans/2026-11-17-base-projeto.md
git commit -m "feat(hook): reconhece a org Fusopar-Parafusos e oferece o modo conferir da base"
```

---

### Task 2: Skill `fusopar-base-projeto`

**Files:**
- Create: `plugins/fusopar/skills/fusopar-base-projeto/SKILL.md`
- Create: `plugins/fusopar/skills/fusopar-base-projeto/references/pilares.md`
- Create: `plugins/fusopar/skills/fusopar-base-projeto/references/fluxo.md`
- Create: `plugins/fusopar/skills/fusopar-base-projeto/references/claude-md.md`
- Modify: `tests/test_skills_novas.py` (`SKILLS_NOVAS` ganha `"fusopar-base-projeto"`; se algum nome de projeto `fusopar-*` citado não for skill, entra em `NOMES_DE_PROJETO`)
- Test: `tests/test_base_projeto.py`

**Interfaces:**
- Consumes: linha do hook da Tarefa 1 (cita `fusopar-base-projeto`).
- Produces: skill `fusopar-base-projeto` com modos "montar" e "conferir"; a Tarefa 3 a chama pelo nome e cita `references/claude-md.md`.

Formato fixo de `pilares.md` (o teste depende dele): um título `## <n>. <nome>` por pilar, `n` de 1 a 13 na numeração do spec; cada bloco tem as linhas que começam com `**Aplica quando:**`, `**Por quê:**`, `**Como provar:**`, `**Exemplo da casa:**` e `**Quando:**` (`dia zero` ou `antes de produção`). Uma seção `## Ordem de risco` com uma linha `Ordem: 3, 6, 2, 11, 10, 9, 7, 8, 12, 13, 5, 4, 1`.

- [ ] **Step 1: Teste que falha** — `tests/test_base_projeto.py`

```python
PILARES = SKILL / "references" / "pilares.md"

def test_treze_pilares_numerados_em_ordem():
    assert numeros_dos_titulos(PILARES) == list(range(1, 14))

@pytest.mark.parametrize("campo", ["**Aplica quando:**", "**Por quê:**", "**Como provar:**", "**Exemplo da casa:**", "**Quando:**"])
def test_todo_pilar_tem_o_campo(campo):
    assert pilares_sem(campo) == []

def test_ordem_de_risco_cobre_cada_pilar_uma_vez():
    assert sorted(ordem_de_risco()) == list(range(1, 14))
    assert ordem_de_risco()[:3] == [3, 6, 2]

def test_skill_md_cabe_no_limite():
    assert len((SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines()) <= 130

def test_skill_md_cita_as_tres_referencias():
    texto = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert all(r in texto for r in ("references/pilares.md", "references/fluxo.md", "references/claude-md.md"))
```

Helpers no próprio arquivo (`numeros_dos_titulos`, `pilares_sem`, `ordem_de_risco`) leem o markdown com regex sobre `^## (\d+)\. ` e a linha `Ordem:`; `pilares_sem` devolve os números dos blocos que não contêm o campo.

- [ ] **Step 2: Rodar e ver falhar**

Run: `.venv/Scripts/python.exe -m pytest -q tests/test_base_projeto.py`
Expected: FAIL (arquivo não existe).

- [ ] **Step 3: Conferir os exemplos da casa**

Para cada caminho de arquivo citado na tabela de pilares do spec, confirmar que existe: local em `C:\Users\ltochetto\Documents\<projeto>` ou `gh api repos/Fusopar-Parafusos/<repo>/contents/<caminho>`. Não abrir `.env`. O que não for confirmado entra só com o nome do projeto. Registrar a lista conferida na mensagem do commit (corpo).

- [ ] **Step 4: Escrever a skill**

- `SKILL.md`: frontmatter (`name: fusopar-base-projeto`; `description` ≤ 300 caracteres, em português, citando: base de projeto para a IA verificar o próprio trabalho, montar em projeto novo, conferir o que falta em projeto existente, testes isolados, travas, versão no ar). Corpo: missão; quando usar cada modo; os dois modos como no spec ("Modo montar", "Modo conferir", incluindo o formato `OK | FALTA | PARCIAL | NÃO SE APLICA` com evidência e "não corrige sem pedido"); lista de uma linha por pilar; regras (CLAUDE.md do projeto vence; pilares "antes de produção" são entregues pela `fusopar-deploy-setup`; escrita no D365 é decisão da `fusopar-d365`; nunca abrir `.env`; copiar o padrão, não o código; o que é específico do Painel-Qualidade não vira regra — listar os itens do antiobjetivo do spec); tabela de referências.
- `references/pilares.md`: os 13 blocos no formato fixo acima, com o conteúdo das tabelas do spec, a seção "Quando cada pilar se aplica", o bloco-padrão do pilar 2 dentro do pilar 2, a definição de `PARCIAL` e a `## Ordem de risco`.
- `references/fluxo.md`: o critério e os dois fluxos do spec, e que a decisão e o motivo vão para o CLAUDE.md do projeto.
- `references/claude-md.md`: esqueleto curto (seções: o que é em 2 linhas, comandos exatos, DEV × PROD, fluxo escolhido, sempre / perguntar / nunca, o que já quebrou) com meta de < 200 linhas; lista do que **não** pôr (visão geral do código, o que se descobre lendo, regra que deveria ser trava); os quatro hábitos do spec.

- [ ] **Step 5: Rodar e ver passar**

Run: `.venv/Scripts/python.exe -m pytest -q tests`
Expected: tudo passa, inclusive `test_skills_novas.py` (sem endereço interno, skills citadas existem) e `test_estrutura.py` (descrição ≤ 300).

- [ ] **Step 6: Commit**

```bash
git add plugins/fusopar/skills/fusopar-base-projeto tests/test_base_projeto.py tests/test_skills_novas.py
git commit -m "feat(fusopar-base-projeto): pilares da base de projeto, modos montar e conferir"
```

---

### Task 3: Ligar à `fusopar-novo-projeto`, versão e validação completa

**Files:**
- Modify: `plugins/fusopar/skills/fusopar-novo-projeto/SKILL.md`
- Modify: `plugins/fusopar/.claude-plugin/plugin.json` (`"version": "0.4.0"`)
- Modify: `plugins/fusopar/CHANGELOG.md`
- Modify: `CLAUDE.md` (na regra do manifesto, a lista das skills escritas aqui passa a incluir `fusopar-base-projeto` e `fusopar-email`)

**Interfaces:**
- Consumes: skill `fusopar-base-projeto` (Tarefa 2) e `references/claude-md.md`.

- [ ] **Step 1: `fusopar-novo-projeto`**

- "Antes de começar": acrescentar as perguntas que decidem o fluxo (grava no D365 ou em sistema de origem? quantos setores usam? mexe em dado que não se refaz?).
- Passo 2 (CLAUDE.md): seguir o esqueleto de `fusopar-base-projeto` (`references/claude-md.md`), registrando o fluxo escolhido pelo critério da mesma skill.
- Novo passo logo depois do 3, "Base que prova que funciona": `fusopar-base-projeto` no modo montar (pilares de dia zero). Renumerar os seguintes.
- Passo de deploy: os pilares "antes de produção" da `fusopar-base-projeto` são o checklist de saída da `fusopar-deploy-setup`.
- Seção "Repositório que já existe": acrescentar que, além dos passos 2 e 3, oferecer o modo conferir.

- [ ] **Step 2: Versão e CHANGELOG**

`## 0.4.0` no topo do `CHANGELOG.md`, no estilo das entradas existentes: skill nova `fusopar-base-projeto` (o que é, os dois modos, de onde vieram os pilares); `fusopar-novo-projeto` chama a base e escolhe o fluxo por critério; hook reconhece `Fusopar-Parafusos` e oferece o modo conferir.

- [ ] **Step 3: Validação completa**

Run, um por um, e todos devem terminar sem erro:
- `.venv/Scripts/python.exe -m pytest -q tests`
- `.venv/Scripts/python.exe -m unittest discover -s plugins/fusopar/skills/fusopar-deploy-setup/scripts/tests`
- `.venv/Scripts/python.exe -m unittest discover -s plugins/fusopar/skills/preparing-git-repositories/tests`
- `.venv/Scripts/python.exe scripts/varrer_segredos.py .` (acusou algo: parar e mostrar ao usuário)
- `claude plugin validate .` e `claude plugin validate plugins/fusopar`

- [ ] **Step 4: Commit**

```bash
git add plugins/fusopar/skills/fusopar-novo-projeto/SKILL.md plugins/fusopar/.claude-plugin/plugin.json plugins/fusopar/CHANGELOG.md CLAUDE.md
git commit -m "feat(fusopar-novo-projeto): base que prova que funciona e fluxo por critério; versão 0.4.0"
```

- [ ] **Step 5: PR**

`git push -u origin feat/base-projeto` e `gh pr create --base main` com resumo, como foi testado e a lembrança de que precisa ser lido por um colega antes do merge. Não fazer merge.
