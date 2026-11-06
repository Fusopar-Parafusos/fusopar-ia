# Plugin Fusopar — Fase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Plugin `fusopar` 0.2.0 com as 3 skills novas (`fusopar-d365`, `fusopar-mapa-projetos`, `fusopar-novo-projeto`) e o hook de início de sessão `contexto_fusopar`.

**Architecture:** As skills novas ficam ao lado das 8 migradas em `plugins/fusopar/skills/`; o manifesto `ORIGEM.sha256` continua cobrindo só as migradas. O hook é um script bash (no Windows o Claude Code roda hook no Git Bash, como o SessionStart que já existe na máquina) registrado em `plugins/fusopar/hooks/hooks.json`; ele só fala em repositório `suportefusopar/` e nunca falha a sessão.

**Tech Stack:** Claude Code 2.1.317 (plugin, skills, hooks), bash, Python 3.12 + pytest.

**Spec:** `docs/superpowers/specs/2026-11-06-plugin-fusopar-design.md` (seções 4.3, 4.4, 4.7 e Fase 2 da seção 8).

**Branch:** `feat/fase2-plugin`, a partir de `feat/fase1-plugin`; PR empilhado sobre o da Fase 1.

## Global Constraints

- Tudo da Fase 1 continua valendo (CLAUDE.md do repositório): PR lido por colega, varredura limpa, LF, português, nada de segredo.
- **Nas skills novas, nunca:** IP, URL de host do D365 ou de banco, tenant/client id, usuário ou senha, connection string, e-mail de pessoa. Nome de pessoa como dono, nome de projeto, porta, prefixo nginx, nome de banco, de entidade e de variável são permitidos.
- O plugin **não** bloqueia escrita no D365 (decisão do time); `fusopar-d365` e `fusopar-novo-projeto` explicam o `deny` como opção do projeto.
- O CLAUDE.md do projeto vence o plugin; o hook diz isso.
- Hook: no máximo ~15 linhas de contexto; nada fora de repositório cujo `origin` contém `suportefusopar/`; sempre sai 0; não lê nem imprime arquivos do projeto além de checar se `CLAUDE.md` existe.
- Versão do plugin: `0.2.0`, com entrada no `CHANGELOG.md`.

## Review Focus

1. Sessão aberta fora de repositório git, ou em repositório sem `origin`: o hook não pode imprimir erro nem atrasar a sessão. Esperado: saída vazia, código 0 (Task 4).
2. `origin` em SSH (`git@github.com:suportefusopar/x.git`) ou com alias (`git@github-fusopar:suportefusopar/x.git`, usado na VM): esperado: reconhecido como projeto Fusopar (Task 4).
3. Pasta com espaço no caminho (comum no Windows, ex.: `Automacao Python`): esperado: hook funciona (Task 4).
4. Skill nova citando outra skill que não existe no plugin (ex.: nome errado em `fusopar-novo-projeto`): esperado: teste falha (Task 3).
5. Mapa com endereço interno colado das fichas (IP do Postgres, host do D365): esperado: teste falha (Task 2).

---

### Task 1: Skill `fusopar-d365` e manifesto restrito às migradas

**Files:**
- Create: `plugins/fusopar/skills/fusopar-d365/SKILL.md` e `references/*.md` (8 arquivos), a partir do rascunho de 06/11 (fora do repositório: scratchpad da sessão)
- Modify: `tests/test_integridade_skills.py` (o manifesto e a contagem passam a valer só para as 8 migradas)
- Test: `tests/test_skills_novas.py`

**Interfaces:**
- Produces: `SKILLS_MIGRADAS` (as 8) e `SKILLS_NOVAS = {"fusopar-d365", "fusopar-mapa-projetos", "fusopar-novo-projeto"}` em `tests/test_skills_novas.py`; as Tasks 2 e 3 só criam as pastas.

- [ ] **Step 1: Testes** em `tests/test_skills_novas.py`:
  - `test_pastas_do_plugin_sao_migradas_mais_novas`: pastas de `skills/` == `SKILLS_MIGRADAS | SKILLS_NOVAS presentes`; nenhuma pasta fora das duas listas.
  - `test_skill_nova_sem_endereco_interno` (parametrizado nas novas presentes): nenhum IPv4, `http(s)://` com host que não seja `github.com`/`learn.microsoft.com`, `dynamics.com`, GUID ou e-mail nos arquivos da skill.
  - Em `test_integridade_skills.py`: `_arquivos_no_repositorio` filtra para as 8 migradas; `test_oito_skills` vira `test_as_oito_migradas_estao_presentes` (subconjunto).
- [ ] **Step 2:** Rodar com a pasta `fusopar-d365` copiada → os testes de integridade antigos falhariam; com a mudança, passam.
- [ ] **Step 3:** Copiar o rascunho; trocar a faixa "RASCUNHO" do `SKILL.md` por uma linha: pontos sem confirmação ficam em `references/em-aberto.md`, a revisar com os donos.
- [ ] **Step 4:** `pytest -q tests`, varredura e `claude plugin validate plugins/fusopar` → limpos.
- [ ] **Step 5: Commit** `feat: skill fusopar-d365`.

### Task 2: Skill `fusopar-mapa-projetos`

**Files:**
- Create: `plugins/fusopar/skills/fusopar-mapa-projetos/SKILL.md`, `references/projetos.md`, `references/portas-e-prefixos.md`

- [ ] **Step 1:** Fonte: fichas dos 18 projetos de 06/11 (fora do repositório). `projetos.md`: uma ficha curta por projeto (para quê, setor, repositório, forma de execução, banco por nome, fontes de dados, se grava no D365, autenticação, autores principais por nome). `portas-e-prefixos.md`: tabela pasta → porta prod/dev → prefixo nginx → unit/forma de execução, e "portas ocupadas" em ordem numérica.
- [ ] **Step 2:** `SKILL.md`: quando usar ("isso já existe?", "qual porta está livre?", "quem cuida de X?", "quem já integra com Y?"), data do levantamento, aviso de que é retrato de 06/11/2026 e como conferir na VM só com leitura (`ss -ltn`, `systemctl list-units`, nginx) antes de usar uma porta.
- [ ] **Step 3:** `pytest -q tests` (o `test_skill_nova_sem_endereco_interno` cobre esta skill), varredura → limpos.
- [ ] **Step 4: Commit** `feat: skill fusopar-mapa-projetos`.

### Task 3: Skill `fusopar-novo-projeto`

**Files:**
- Create: `plugins/fusopar/skills/fusopar-novo-projeto/SKILL.md`
- Modify: `tests/test_skills_novas.py`

- [ ] **Step 1: Teste** `test_skills_citadas_existem`: todo nome `fusopar-[a-z0-9-]+` ou `preparing-git-repositories` citado no `SKILL.md` de `fusopar-novo-projeto` é uma pasta de `skills/`. Rodar com um `SKILL.md` que cita `fusopar-inexistente` → falha.
- [ ] **Step 2:** `SKILL.md`: gatilhos ("projeto novo", "painel novo para o setor X", "começar um sistema"); roteiro em ordem, cada passo apontando a skill que o faz e parando onde ela para: (1) `fusopar-mapa-projetos` — já existe algo parecido? porta e prefixo livres; (2) CLAUDE.md inicial (stack, comandos, regras, como verificar; perguntar o que não der para deduzir); (3) decidir com a pessoa o `deny` do D365 no `.claude/settings.json` (bloco em `fusopar-d365`); (4) `fusopar-login`; (5) `fusopar-cadastro-acesso`; (6) `fusopar-design-system`; (7) `fusopar-d365` se integra com o ERP; (8) `preparing-git-repositories`; (9) `fusopar-deploy-setup`. Regras: não duplicar o conteúdo das outras skills; respeitar as paradas de cada uma; nada em produção sem pedido explícito.
- [ ] **Step 3:** `pytest -q tests` → passa.
- [ ] **Step 4: Commit** `feat: skill fusopar-novo-projeto`.

### Task 4: Hook `contexto_fusopar`

**Files:**
- Create: `plugins/fusopar/hooks/hooks.json`, `plugins/fusopar/hooks/contexto_fusopar.sh`
- Test: `tests/test_hook_contexto.py`

**Interfaces:**
- Produces: `contexto_fusopar.sh` lê o diretório atual; imprime o contexto em stdout (texto puro; o SessionStart soma o stdout ao contexto) e sai 0. `hooks.json`: evento `SessionStart`, comando `bash "${CLAUDE_PLUGIN_ROOT}/hooks/contexto_fusopar.sh"`, timeout 5.

- [ ] **Step 1: Testes** (`subprocess.run(["bash", script], cwd=tmp)` com repositórios git criados no `tmp_path`):
  - `test_fora_de_git_nao_imprime_nada` e `test_sem_origin_nao_imprime_nada`: stdout vazio, código 0.
  - `test_outro_dono_nao_imprime_nada`: `origin` = `https://github.com/outra-org/x.git`.
  - `test_projeto_fusopar_imprime_lembrete` (parametrizado: `https://github.com/suportefusopar/x.git`, `git@github.com:suportefusopar/x.git`, `git@github-fusopar:suportefusopar/x.git`): saída contém `Projeto Fusopar (suportefusopar/x)`, `CLAUDE.md deste projeto vence`, `fusopar-d365`, `fusopar-mapa-projetos`; no máximo 15 linhas.
  - `test_sem_claude_md_sugere_novo_projeto` × `test_com_claude_md_nao_sugere`: a linha com `fusopar-novo-projeto` aparece só sem `CLAUDE.md` e diz "ofereça", não "execute".
  - `test_caminho_com_espaco`: repositório em `tmp_path / "Automacao Python"` funciona.
- [ ] **Step 2:** Rodar → falha (script não existe).
- [ ] **Step 3:** Escrever o script com `set -u` (sem `-e`), `git -C "$PWD" remote get-url origin 2>/dev/null`, extração do `dono/repo` por expressão que aceita https, ssh e alias; texto do lembrete conforme o desenho (CLAUDE.md vence; skills `fusopar-*` antes de criar login/acesso/cliente D365/tela/deploy; produção não se edita; nunca ler nem copiar valores de `.env`, tokens ou chaves).
- [ ] **Step 4:** Testes passam; `claude plugin validate plugins/fusopar` aceita o `hooks.json`.
- [ ] **Step 5: Commit** `feat: hook de início de sessão contexto_fusopar`.

### Task 5: Versão 0.2.0, documentação e prova de instalação

**Files:**
- Modify: `plugins/fusopar/.claude-plugin/plugin.json` (`0.2.0`), `plugins/fusopar/CHANGELOG.md`, `README.md` (tabela com as 11 skills e uma seção curta sobre o lembrete), `CLAUDE.md` (comando do teste do hook)

- [ ] **Step 1:** Atualizar os arquivos; `pytest -q tests`, os dois `unittest discover`, varredura, `claude plugin validate .` e `claude plugin validate plugins/fusopar` → limpos.
- [ ] **Step 2: Prova de instalação local:** `claude plugin marketplace add <pasta>`, `claude plugin install fusopar@fusopar`, `claude plugin details fusopar` → Skills (11), Hooks (1); custo fixo por sessão registrado. Rodar o hook à mão dentro de `C:/Users/ltochetto/Documents/Painel-Qualidade` (`origin` suportefusopar, com CLAUDE.md) e numa pasta qualquer fora de git; depois desinstalar e remover o marketplace.
- [ ] **Step 3: Commit** `feat: plugin fusopar 0.2.0`; push; PR empilhado; CI verde. Sem merge sem pedido.
