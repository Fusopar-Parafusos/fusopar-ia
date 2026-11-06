# Plugin Fusopar — Fase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transformar o repositório `suportefusopar/fusopar-ia` num marketplace do Claude Code com o plugin `fusopar`, contendo as 8 skills de `P:\TI\IA\skills` sem mudança, e uma CI que prova estrutura, integridade e ausência de segredo.

**Architecture:** O repositório é o marketplace `fusopar` (`.claude-plugin/marketplace.json`) e guarda o plugin em `plugins/fusopar/`. As skills são copiadas byte a byte (menos arquivos gerados) e um manifesto SHA-256 gravado na cópia prova, em todo teste, que nada mudou desde a migração. A CI roda os testes do repositório, os testes que as próprias skills já trazem, a varredura de segredo e o `claude plugin validate`.

**Tech Stack:** Claude Code 2.1.317 (formato de plugin/marketplace), Python 3.12 + pytest (testes do repositório), unittest (testes que vêm nas skills), GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-11-06-plugin-fusopar-design.md` (Fase 1 da seção 8; seções 4.1, 4.2, 4.5, 4.6 e 4.7).

**Branch:** `feat/fase1-plugin`, criada a partir de `docs/desenho-plugin` (leva o desenho junto); PR para `main`.

## Global Constraints

- Nome do marketplace e do plugin: `fusopar`. Comandos de instalação no README, exatamente: `/plugin marketplace add suportefusopar/fusopar-ia` e `/plugin install fusopar@fusopar`.
- Versão inicial do plugin: `0.1.0` (semver em `plugin.json`), com `CHANGELOG.md` na raiz do plugin.
- As 8 skills entram **sem mudança de conteúdo**: `fusopar-cadastro-acesso`, `fusopar-code-review`, `fusopar-deploy-setup`, `fusopar-design-system`, `fusopar-dev-audit`, `fusopar-dev-migrate`, `fusopar-login`, `preparing-git-repositories`. Ficam de fora só `__pycache__/` e `*.pyc`.
- `agents/openai.yaml` de cada skill é mantido.
- Segredo na varredura de uma skill migrada = parar e revisar com o usuário; nunca criar exceção para a CI passar.
- A pasta `P:\TI\IA\skills` só é lida, nunca escrita nem apagada.
- Português do Brasil em README, CLAUDE.md, mensagens de teste e commits.
- Mudança só por PR, lido por um colega antes do merge (regra escrita, a conta do GitHub é compartilhada).
- Sem hooks e sem skills novas nesta fase (são a Fase 2).

## Review Focus

1. Checkout no Windows com `core.autocrlf=true` trocando LF por CRLF: o teste de integridade falharia localmente. Esperado: `.gitattributes` com `* text=auto eol=lf` e teste passando no Windows e no Linux (Task 1).
2. Binários (woff2, webp, png, svg) corrompidos por conversão de fim de linha. Esperado: hash idêntico ao da origem (Task 1, mesmo teste).
3. `env.example` de `fusopar-login/assets/auth/` com nomes de variável sem valor sendo acusado como segredo. Esperado: não acusa linha `NOME=` vazia ou com marcador; acusa valor real (Task 3).
4. Nome da pasta da skill diferente do `name` do frontmatter, ou `description` vazia: o Claude não acharia a skill. Esperado: teste de estrutura falha apontando a pasta (Task 2).
5. Testes que vêm nas skills dependem do caminho relativo à própria pasta (`sys.path.insert(... parent.parent)`). Esperado: rodam a partir do repositório sem mudança na skill (Task 3).

---

### Task 1: Migrar as 8 skills com prova de integridade

**Files:**
- Create: `.gitattributes`
- Create: `plugins/fusopar/skills/<as 8 pastas>/**` (cópia de `P:\TI\IA\skills`)
- Create: `plugins/fusopar/skills/ORIGEM.sha256`
- Create: `scripts/gerar_manifesto_origem.py`
- Test: `tests/test_integridade_skills.py`

**Interfaces:**
- Produces: `ORIGEM.sha256` no formato `<sha256>  <caminho relativo a plugins/fusopar/skills, com />` uma linha por arquivo, ordenado; `gerar_manifesto_origem.py <pasta_origem> <arquivo_saida>`.

- [ ] **Step 1:** `.gitattributes` com `* text=auto eol=lf` e `*.woff2 *.webp *.png binary`. Commit junto com a Task.
- [ ] **Step 2:** `scripts/gerar_manifesto_origem.py`: `main(origem: Path, saida: Path) -> int`; percorre `origem` recursivamente, ignora `__pycache__/` e `*.pyc`, grava as linhas no formato acima. Só lê a origem.
- [ ] **Step 3:** Gerar o manifesto **a partir de `P:`** (antes de copiar): `py -3 scripts/gerar_manifesto_origem.py "P:/TI/IA/skills" plugins/fusopar/skills/ORIGEM.sha256`. Esperado: 73 linhas.
- [ ] **Step 4:** Copiar as 8 pastas de `P:/TI/IA/skills` para `plugins/fusopar/skills/`, sem `__pycache__`/`*.pyc` (ex.: `robocopy P:\TI\IA\skills plugins\fusopar\skills /E /XD __pycache__ /XF *.pyc`).
- [ ] **Step 5: Teste** `tests/test_integridade_skills.py`:
  - `test_todo_arquivo_do_manifesto_existe_com_o_mesmo_hash`: para cada linha de `ORIGEM.sha256`, o arquivo existe e o SHA-256 bate.
  - `test_nao_ha_arquivo_fora_do_manifesto`: todo arquivo em `plugins/fusopar/skills/` (exceto o próprio `ORIGEM.sha256`) está no manifesto.
  - `test_sem_arquivo_gerado`: nenhum `__pycache__`/`*.pyc` versionado.
  - `test_oito_skills`: as pastas são exatamente as 8 da Global Constraints.
- [ ] **Step 6:** `py -3 -m pytest tests/test_integridade_skills.py -q` → 4 passed. Depois do commit, `git ls-files --eol plugins/fusopar/skills` não mostra nenhum arquivo de texto com `i/crlf` nem `w/crlf`.
- [ ] **Step 7: Commit** `feat: skills de P:\TI\IA\skills migradas sem mudança, com manifesto SHA-256`.

### Task 2: Marketplace, plugin e documentação

**Files:**
- Create: `.claude-plugin/marketplace.json`
- Create: `plugins/fusopar/.claude-plugin/plugin.json`
- Create: `plugins/fusopar/CHANGELOG.md`
- Create: `CLAUDE.md`
- Modify: `README.md`
- Test: `tests/test_estrutura.py`

**Interfaces:**
- Consumes: as 8 pastas da Task 1.
- Produces: marketplace `fusopar` com um plugin `fusopar` cujo `source` é `./plugins/fusopar`; `plugin.json` com `name: "fusopar"`, `version: "0.1.0"`, `description` em português.

- [ ] **Step 1: Teste** `tests/test_estrutura.py`:
  - `test_marketplace_aponta_para_o_plugin`: `marketplace.json` tem `name == "fusopar"` e um plugin `fusopar` cujo `source` existe como pasta.
  - `test_plugin_json`: `name == "fusopar"`, `version` casa `^\d+\.\d+\.\d+$`, `description` não vazia.
  - `test_versao_no_changelog`: o `CHANGELOG.md` tem uma seção com a versão do `plugin.json`.
  - `test_skill_md_com_nome_igual_a_pasta` (parametrizado nas pastas de `skills/`): frontmatter YAML existe, `name` igual ao nome da pasta, `description` não vazia.
- [ ] **Step 2:** Rodar → falha (arquivos não existem).
- [ ] **Step 3:** Criar `marketplace.json` e `plugin.json` no formato aceito pelo `claude plugin validate` da 2.1.317; `CHANGELOG.md` com `## 0.1.0` ("8 skills migradas de P:\TI\IA\skills sem mudança").
- [ ] **Step 4:** README: o que é, os dois comandos de instalação, `/plugin marketplace update fusopar` como forma garantida de atualizar, lista das 8 skills (nome + uma linha), aviso de que o repositório é a fonte e a pasta `P:` fica intocada até o time decidir, regra de PR, como rodar os testes. CLAUDE.md: as Global Constraints que valem para quem mexer no repositório, os comandos de teste e a regra "skill migrada não se edita fora de PR que atualiza o manifesto e o CHANGELOG".
- [ ] **Step 5:** `py -3 -m pytest tests -q` → tudo passa; `claude plugin validate .` e `claude plugin validate plugins/fusopar` → sem erro.
- [ ] **Step 6: Prova de instalação local** (sem publicar nada): `claude plugin marketplace add C:/Users/ltochetto/Documents/fusopar-ia`, `claude plugin install fusopar@fusopar`, `claude plugin details fusopar` → lista as 8 skills. Depois remover (`claude plugin uninstall fusopar@fusopar` e `claude plugin marketplace remove fusopar`). Registrar a saída no relatório da Task.
- [ ] **Step 7: Commit** `feat: marketplace e plugin fusopar 0.1.0`.

### Task 3: Varredura de segredo e CI

**Files:**
- Create: `scripts/varrer_segredos.py`
- Create: `.github/workflows/ci.yml`
- Create: `requirements-ci.txt`
- Test: `tests/test_varrer_segredos.py`

**Interfaces:**
- Produces: `varrer(raiz: Path) -> list[Achado]`, `Achado = NamedTuple(caminho: str, linha: int, regra: str)` (nunca guarda o valor encontrado); CLI `py -3 scripts/varrer_segredos.py <raiz>` imprime `caminho:linha: regra` e sai 1 se houver achado. Ignora binários e `.git/`.

- [ ] **Step 1: Testes** `tests/test_varrer_segredos.py` (arquivos em `tmp_path`):
  - acusa: cabeçalho de chave privada RSA, `x-api-key` com valor, URL `postgresql://` com senha, `client_secret` com valor, `password` com valor, token do GitHub (`ghp_` + 36 caracteres), chave da Anthropic (`sk-ant-` + 20 caracteres). Os valores de teste são montados por concatenação no próprio teste, para a varredura não acusar o arquivo.
  - não acusa: `CLIENT_SECRET=` vazio, `PASSWORD=<preencher>`, `AUTH_SECRET=troque-isto` em arquivo `env.example`, texto `nunca grave senha no código`.
  - a saída do CLI não contém o valor do segredo de teste.
- [ ] **Step 2:** Rodar → falha. **Step 3:** Implementar com regex por regra. **Step 4:** Passa.
- [ ] **Step 5:** `py -3 scripts/varrer_segredos.py .` no repositório → nenhum achado. Se acusar algo numa skill migrada, **parar** e levar ao usuário (Global Constraints).
- [ ] **Step 6:** `requirements-ci.txt` com versões exatas de `pytest` e `PyYAML`. `ci.yml` (`on: push` em `main`, `pull_request`; `permissions: contents: read`), Python 3.12:
  - `pip install -r requirements-ci.txt`
  - `pytest -q tests`
  - `python -m unittest discover -s plugins/fusopar/skills/fusopar-deploy-setup/scripts/tests -t plugins/fusopar/skills/fusopar-deploy-setup/scripts`
  - `python -m unittest discover -s plugins/fusopar/skills/preparing-git-repositories/tests -t plugins/fusopar/skills/preparing-git-repositories`
  - `python scripts/varrer_segredos.py .`
  - `npm install -g @anthropic-ai/claude-code@2.1.317` e `claude plugin validate .` (se o validate exigir login, remover só esse passo e registrar no relatório; os testes de estrutura continuam cobrindo).
- [ ] **Step 7:** Rodar localmente os dois `unittest discover` → passam sem mudar as skills.
- [ ] **Step 8: Commit** `ci: testes, testes das skills, varredura de segredo e validação do plugin`.
- [ ] **Step 9:** Push da branch e PR para `main`. Repositório novo: se o Actions não criar execução, desligar e religar o Actions do repositório (aconteceu no `fusopar-mcp`). Esperar a CI verde. Sem merge sem pedido.
