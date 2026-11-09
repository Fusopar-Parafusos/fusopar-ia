# Skill `fusopar-email` — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** criar a skill `fusopar-email` no plugin, com o modelo de e-mail interno em duas fontes (JS e Jinja) que geram o mesmo HTML, os selos GPTW em PNG, os exemplos estáticos e o roteiro de troca dos e-mails antigos.

**Architecture:**
- Uma função JS sem dependência (`montarEmail(dados) → { assunto, html }`) e um par de macros Jinja (`assunto(d)` e `email(d)`) recebem o **mesmo objeto `dados`**.
- Um teste em pytest chama o Node e o Jinja com os mesmos casos e compara o HTML normalizado.
- Os exemplos da skill são gerados a partir dos mesmos casos, e um teste impede que fiquem desatualizados.

**Tech Stack:**
- Python 3.12, pytest, Jinja2 (nova em `requirements-ci.txt`);
- Node 22, sem pacotes;
- Chrome headless, só para gerar os PNG uma vez.

**Spec:** `docs/superpowers/specs/2026-11-09-padrao-email-design.md`

## Global Constraints

- Testes: `.venv/Scripts/python.exe -m pytest -q tests` (Windows) e `pytest -q tests` (CI). Hoje são 90 testes passando; nenhum pode quebrar.
- A skill nova entra em `SKILLS_NOVAS` (`tests/test_skills_novas.py`).
- Nenhum arquivo da skill pode ter e-mail, IPv4, GUID, `dynamics.com` ou URL `http(s)://` fora de `github.com` e `learn.microsoft.com`. Isso vale para `.md`, `.html`, `.j2` e `.js` (a varredura passa a olhar os quatro).
- `description` do `SKILL.md` com no máximo 300 caracteres, entre aspas duplas no YAML.
- Plugin: `plugin.json` de `0.2.1` para `0.3.0`, com seção `## 0.3.0` no `plugins/fusopar/CHANGELOG.md`.
- Português do Brasil em textos, mensagens de teste e commits. Fim de linha LF. PNG já é `binary` no `.gitattributes`.
- E-mail: só `<table>` e estilo inline. Nada de `<style>`, `var(--`, `<svg`, `display:flex` ou `display:grid`. Cartão com `max-width:640px`. Fonte `'Segoe UI', Arial, Helvetica, sans-serif`. Nenhum texto abaixo de 12px.
- O `.md` da skill não pode citar nomes `fusopar-<palavra>` que não sejam skill nem projeto conhecido (teste `test_skills_citadas_existem`). Exemplo: **não** escrever `fusopar-ui.css`.
- Nada em produção (VM, nginx, N8N, issue no GitHub) sem pedido explícito do Lucas na hora. Isso vale para a Task 7.
- PR para `main` deste repositório, revisado por um colega.

## Review Focus

1. **Texto de planilha ou do D365 com `& < > " '`.** O HTML sai escapado, e igual nas duas fontes. Teste: `test_escapa_texto_dos_dados` (Task 3) e o caso `escape` no teste de igualdade (Task 4).
2. **Assunto com `&` ou aspas.** O assunto é texto puro e não pode sair `&amp;`. Teste: `test_assunto_nao_escapa` (Task 3) e a igualdade do assunto (Task 4).
3. **Detalhe de erro com várias linhas (stack trace).** Cada `\n` vira `<br>`, depois do escape. Teste: `test_detalhe_quebra_linha` (Task 3) e o caso `detalhe_multilinha` (Task 4).
4. **Relatório sem linhas, ou campo opcional ausente** (sem botão, rodapé, destaque ou selos). Nada quebra e nenhum elemento vazio aparece. Testes: `test_secao_sem_linhas_some`, `test_campos_opcionais_ausentes` e `test_sem_selos_sem_img` (Task 3).
5. **Código, lote ou caminho longo sem espaço.** A célula quebra (`word-break:break-word`) em vez de estourar os 640px. Teste: `test_celula_longa_quebra` (Task 3).

---

## Contrato de `dados` (usado por todas as tasks)

```js
/**
 * @typedef {string | {texto: string, sub?: string, tom?: "critico"|"atencao"|"ok", forte?: boolean}} Celula
 * @typedef {{
 *   variacao: "relatorio"|"aviso"|"acao"|"erro",
 *   sistema: string,                 // rótulo "Fusopar · <sistema>"; assunto "[<sistema>] ..."
 *   titulo: string,
 *   resumo: string,                  // assunto: o que aconteceu / o quê / o que falhou
 *   destaque?: string,               // assunto: dado principal / sobre quem / "dd/mm hh:mm"
 *   abertura: string | Array<string | {texto: string, forte: true}>,
 *   tarefa?: {oque: string, prazo?: string},          // só "acao"
 *   secoes?: Array<{titulo?: string, colunas: Array<{rotulo: string, direita?: boolean}>, linhas: Celula[][]}>,
 *   ficha?: Array<{rotulo: string, valor: Celula}>,
 *   detalhe?: string,                // só "erro"; monoespaçado; "\n" → "<br>"
 *   htmlSeguro?: string,             // HTML cru, sem escape, depois do miolo
 *   botao?: {texto: string, link: string},
 *   rodape?: string,
 *   selosUrl?: string                // base terminada em "/"; sem ela, cabeçalho sem selos
 * }} DadosEmail
 */
```

**Assunto** (texto puro, sem escape):

| variacao | formato |
|---|---|
| `relatorio`, `aviso` | `[${sistema}] ${resumo}` + (destaque ? ` — ${destaque}` : "") |
| `acao` | `[${sistema}] Ação necessária: ${resumo}` + (destaque ? ` — ${destaque}` : "") |
| `erro` | `[Erro] ${sistema} — ${resumo}` + (destaque ? ` (${destaque})` : "") |

**Ordem do corpo:**
1. cabeçalho (rótulo, título e selos);
2. faixa de 4px;
3. abertura;
4. `tarefa` (só `acao`);
5. cada `secao` com linhas;
6. `ficha`;
7. `detalhe` (só `erro`);
8. `htmlSeguro`;
9. botão;
10. rodapé.

**Cores** (valores do spec 4.2–4.3):

| | relatorio / aviso | acao | erro |
|---|---|---|---|
| Cabeçalho `bgcolor` + degradê | `#202951`; `linear-gradient(90deg,#202951 0%,#205EA0 70%,#1DACC9 100%)` | igual | `#5C1512`; `linear-gradient(90deg,#5C1512 0%,#B3261E 100%)` |
| Rótulo | `#BFD3EC` | `#BFD3EC` | `#F4C7C3` |
| Faixa 4px | `#1DACC9` | `#E8A317` | `#E5534B` |
| Botão | `#205EA0` | `#205EA0` | `#B3261E` |

- **Demais cores:**
  - **Fundo e cartão:** fundo `#F1F3F7`; cartão `#FFFFFF`; bordas `#E8EBF0`.
  - **Texto:** principal `#1E1E1C`; secundário/rodapé `#617283`.
  - **Tabela:** cabeçalho `#EEF3FA`; código forte `#202951`.
  - **Tom da célula:** `critico #B3261E`, `atencao #7F5200`, `ok #1B6E3A`.
  - **Caixa da tarefa:** fundo `#FFF6E0`, borda `1px solid #F0D08A`, rótulo "O que você precisa fazer" `#7F5200`.
  - **Detalhe técnico:** `Consolas,'Courier New',monospace`, fundo `#F6F7F9`.

**Selos:** ordem fixa, cada um `width="40" height="40"`, à direita do título, no cabeçalho.

| arquivo | alt |
|---|---|
| `gptw-industria-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar, Indústria, Brasil 2025 |
| `gptw-rio-grande-do-sul-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar no Rio Grande do Sul, Brasil 2025 |
| `gptw-serra-gaucha-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar na Serra Gaúcha, Brasil 2025 |
| `gptw-varejo-2025.png` | Great Place To Work: Melhores Empresas Para Trabalhar, Varejo, Brasil 2025 |

**Escape:**
- `& < > " '` → `&amp; &lt; &gt; &#34; &#39;`, o mesmo que o autoescape do Jinja produz.
- Vale para todo texto de dados, menos `htmlSeguro` e o assunto.

**Referência visual:**
- `docs/superpowers/maquetes/2026-11-09-email/variacoes.html` (4 variações);
- `docs/superpowers/maquetes/2026-11-09-email/selos-gptw.html` (opção B, selos no cabeçalho);
- `templates/emails/vencimentos_varejo.html` do repositório `suportefusopar/painel_cotacoes`.

---

### Task 1: Esqueleto da skill e regras do repositório

**Files:**
- Create: `plugins/fusopar/skills/fusopar-email/SKILL.md` (frontmatter e uma linha de corpo; a Task 5 completa)
- Modify: `tests/test_skills_novas.py` (incluir `fusopar-email` em `SKILLS_NOVAS`; `_problemas` varre `*.md`, `*.html`, `*.j2`, `*.js`)
- Modify: `plugins/fusopar/.claude-plugin/plugin.json` (versão `0.3.0`; a descrição passa a citar "e-mail de aviso")
- Modify: `.claude-plugin/marketplace.json` (a mesma descrição)
- Modify: `plugins/fusopar/CHANGELOG.md` (`## 0.3.0`: skill `fusopar-email`)

**Interfaces:**
- Produces: pasta `plugins/fusopar/skills/fusopar-email/` registrada; `_problemas(pasta)` passa a varrer 4 extensões.

- [ ] **Step 1: Teste que falha.** Em `tests/test_skills_novas.py`:

```python
def test_detector_acusa_endereco_em_js_e_html(tmp_path: Path):
    (tmp_path / "SKILL.md").write_text("ok\n", encoding="utf-8")
    (tmp_path / "a.js").write_text("const u = 'https://interno" + ".fusopar.local/x';\n", encoding="utf-8")
    (tmp_path / "b.html").write_text("<a>fulano" + "@fusopar.com.br</a>\n", encoding="utf-8")
    (tmp_path / "c.j2").write_text("10.0.0" + ".5\n", encoding="utf-8")
    assert len(_problemas_em(tmp_path)) == 3
```

- [ ] **Step 2: Conferir a falha.** Rodar `.venv/Scripts/python.exe -m pytest -q tests/test_skills_novas.py -k js_e_html`. Esperado: FAIL (`0 == 3`).
- [ ] **Step 3: Varredura.** Em `_problemas`, trocar `pasta.rglob("*.md")` por um laço sobre `("*.md", "*.html", "*.j2", "*.js")`, mantendo a ordem por arquivo.
- [ ] **Step 4: Registrar a skill.** Incluir `"fusopar-email"` em `SKILLS_NOVAS`. Criar o `SKILL.md`:
  - frontmatter `name: fusopar-email`;
  - `description` exatamente: `"E-mail de aviso interno no padrão Fusopar (relatório, aviso, pedido de ação, erro de automação): criar em sistema ou fluxo N8N, ou passar um e-mail antigo para o padrão com comparação antes × depois. Só e-mail para a equipe; não é para cliente nem fornecedor."` (259 caracteres);
  - corpo `# Fusopar E-mail`.
  
  Fazer também os ajustes de `plugin.json`, `marketplace.json` e `CHANGELOG.md` listados em Files.
- [ ] **Step 5: Rodar tudo.** Rodar `.venv/Scripts/python.exe -m pytest -q tests`. Esperado: tudo passa (91 testes ou mais).
- [ ] **Step 6: Commit.** `git commit -m "feat: esqueleto da skill fusopar-email e varredura de .js/.html/.j2"`

### Task 2: Selos GPTW em PNG

**Files:**
- Create: `plugins/fusopar/skills/fusopar-email/assets/selos/gptw-industria-2025.png`, `gptw-rio-grande-do-sul-2025.png`, `gptw-serra-gaucha-2025.png`, `gptw-varejo-2025.png`
- Test: `tests/test_email_fusopar.py` (arquivo novo)

**Interfaces:**
- Consumes: as origens em `plugins/fusopar/skills/fusopar-login/assets/img/` (3 SVG com viewBox quadrado e 1 PNG de 364×365).
- Produces: os 4 PNG com 80×80 px (exibidos com 40), nos nomes da tabela de selos.

- [ ] **Step 1: Teste que falha.**

```python
SELOS = ["gptw-industria-2025.png", "gptw-rio-grande-do-sul-2025.png",
         "gptw-serra-gaucha-2025.png", "gptw-varejo-2025.png"]

@pytest.mark.parametrize("nome", SELOS)
def test_selo_png_80(nome):
    dados = (ASSETS / "selos" / nome).read_bytes()
    assert dados[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", dados[16:24]) == (80, 80)
    assert len(dados) < 40_000
```

`ASSETS = SKILLS / "fusopar-email" / "assets"`.

- [ ] **Step 2: Conferir a falha.** Rodar `pytest -q tests/test_email_fusopar.py -k selo`. Esperado: FAIL (arquivo não existe).
- [ ] **Step 3: Gerar os PNG.** Para cada origem, montar um HTML temporário fora do repositório com `<body style="margin:0;overflow:hidden"><img src="<origem>" width="80" height="80" style="display:block"></body>` e rodar `chrome.exe --headless=new --disable-gpu --hide-scrollbars --default-background-color=00000000 --window-size=80,80 --screenshot=<destino> <html>`.
  - Se o Chrome não der 80×80 exatos, use Edge (`msedge.exe`) com os mesmos argumentos.
  - Não adicionar dependência nem script ao repositório.
- [ ] **Step 4: Conferir os PNG.** Rodar o teste e abrir os 4 PNG para ver se não estão cortados nem com fundo branco. Esperado: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat(fusopar-email): selos GPTW 2025 em PNG 80x80"`

### Task 3: Fonte JS `montarEmail`

**Files:**
- Create: `plugins/fusopar/skills/fusopar-email/assets/email-fusopar.js`
- Create: `tests/email/renderizar.js` (lê um array JSON de `dados` no stdin, faz `require` do asset e escreve um array JSON de `{assunto, html}` no stdout)
- Create: `tests/email/casos.json` (objeto `{nome: dados}`)
- Modify: `tests/test_email_fusopar.py`

**Interfaces:**
- Produces:
  - `montarEmail(dados: DadosEmail) → {assunto: string, html: string}`;
  - no fim do arquivo, `if (typeof module !== "undefined" && module.exports) module.exports = { montarEmail };`;
  - sem `import`/`export`, para colar no nó Code do N8N;
  - helper pytest `renderizar_js(lista: list[dict]) -> list[dict]` (`subprocess.run(["node", "tests/email/renderizar.js"], input=json, ...)`);
  - `pytestmark`/`skipif` com a mensagem "Node não está no PATH" quando `shutil.which("node")` for `None`.
- `casos.json` tem pelo menos:
  - `relatorio`, `aviso`, `acao` e `erro`, com os dados da maquete (Kanban/Giro, Hub Financeiro/crédito aprovado, Hub Financeiro/análise manual, N8N · Remover STOP); `botao.link` = `"#"` e `selosUrl` = `"{{SELOS_URL}}/"`;
  - `escape` (célula, ficha e abertura com `A & B <b>"x"</b> 'y'`; `sistema` com `&`);
  - `minimo` (só `variacao`, `sistema`, `titulo`, `resumo` e `abertura`).

- [ ] **Step 1: Testes que falham.** Em `tests/test_email_fusopar.py`, um teste por linha:
  - `test_assunto_por_variacao`: o caso `relatorio` com destaque `09/11/2026` e resumo `4 itens sem giro há mais de 90 dias` dá `[Giro Kanban] 4 itens sem giro há mais de 90 dias — 09/11/2026`. `acao` começa com `[Hub Financeiro] Ação necessária: `. `erro` é `[Erro] N8N · Remover STOP — falha ao gravar no D365 (09/11 08:40)`. `minimo` não contém ` — `.
  - `test_assunto_nao_escapa`: no `escape`, o assunto contém `&` e não contém `&amp;`.
  - `test_escapa_texto_dos_dados`: o html do `escape` contém `A &amp; B &lt;b&gt;&#34;x&#34;&lt;/b&gt; &#39;y&#39;` e não contém `<b>"x"</b>`.
  - `test_html_seguro_entra_sem_escape`: com `htmlSeguro: "<p id=\"x\">ok</p>"`, o html contém exatamente `<p id="x">ok</p>`.
  - `test_cores_por_variacao`: a faixa de cada variação (`#1DACC9`, `#1DACC9`, `#E8A317`, `#E5534B`) aparece no html, e o `erro` contém `#5C1512` e `#B3261E`.
  - `test_selos_na_ordem_com_alt`: os 4 `src="{{SELOS_URL}}/gptw-…png"` aparecem na ordem da tabela, cada um com o alt exato e `width="40"`.
  - `test_sem_selos_sem_img`: o `minimo` não tem `<img`.
  - `test_campos_opcionais_ausentes`: o `minimo` não tem `<a `, nem o texto do rodapé, nem "O que você precisa fazer", nem `monospace`.
  - `test_secao_sem_linhas_some`: uma seção com `linhas: []` e `titulo: "Vazia"` não gera o título "Vazia" nem uma tabela a mais.
  - `test_detalhe_quebra_linha`: `detalhe: "linha 1\nlinha <2>"` gera `linha 1<br>linha &lt;2&gt;`.
  - `test_celula_longa_quebra`: toda `<td` de seção e de ficha tem `word-break:break-word`.
  - `test_regras_outlook`: em todos os casos, o html não tem `<style`, `var(--`, `<svg`, `display:flex` nem `display:grid`; tem `max-width:640px`; nenhum `font-size:` abaixo de 12px (regex sobre `font-size:(\d+)px`).
- [ ] **Step 2: Conferir as falhas.** Rodar `pytest -q tests/test_email_fusopar.py`. Esperado: os testes novos falham porque o asset não existe; os de selo passam.
- [ ] **Step 3: Implementar.** Escrever `montarEmail` em `assets/email-fusopar.js`, com o `@typedef` do contrato e uma função `esc()` própria. A estrutura do HTML segue `vencimentos_varejo.html` e a maquete. Valores, ordem e cores estão no contrato acima. O título da seção do relatório é 14px, negrito, `#202951`. A quebra dos selos no celular fica a critério do builder, contanto que os selos sigam no cabeçalho.
- [ ] **Step 4: Testar.** Rodar `pytest -q tests/test_email_fusopar.py`. Esperado: PASS.
- [ ] **Step 5: Commit.** `git commit -m "feat(fusopar-email): modelo em JS (montarEmail) com testes"`

### Task 4: Fonte Jinja e teste de igualdade

**Files:**
- Create: `plugins/fusopar/skills/fusopar-email/assets/email_fusopar.html.j2`
- Modify: `requirements-ci.txt` (`Jinja2==3.1.6`)
- Modify: `.github/workflows/ci.yml` (`actions/setup-node@v4` com Node 22 passa para antes de "Testes do repositório")
- Modify: `tests/test_email_fusopar.py`

**Interfaces:**
- Consumes: `casos.json` e `renderizar_js` (Task 3).
- Produces:
  - macros `assunto(d)` e `email(d)` em `email_fusopar.html.j2`, para uso com `{% from "email_fusopar.html.j2" import assunto, email %}` num `Environment(autoescape=True)`;
  - `assunto` aplica `|safe` nos campos, para sair como texto puro;
  - helper pytest `renderizar_jinja(d: dict) -> dict` (`{"assunto": str(assunto(d)).strip(), "html": str(email(d))}`);
  - `normalizar(html) = re.sub(r">\s+", ">", re.sub(r"\s+<", "<", re.sub(r"\s+", " ", html))).strip()`.

- [ ] **Step 1: Teste que falha.**

```python
@pytest.mark.parametrize("nome", sorted(CASOS))
def test_jinja_igual_ao_js(nome):
    js = renderizar_js([CASOS[nome]])[0]
    jj = renderizar_jinja(CASOS[nome])
    assert jj["assunto"] == js["assunto"]
    assert normalizar(jj["html"]) == normalizar(js["html"])
```

Incluir no `casos.json` os casos das Tasks 3 que ainda não estiverem lá (`html_seguro`, `secao_vazia`, `detalhe_multilinha`), para a igualdade cobrir os mesmos caminhos.

- [ ] **Step 2: Conferir a falha.** Rodar `.venv/Scripts/python.exe -m pip install -r requirements-ci.txt` e depois `pytest -q tests/test_email_fusopar.py -k igual`. Esperado: FAIL (template não existe).
- [ ] **Step 3: Implementar.** Escrever as macros espelhando o JS.
  - O `\n` do detalhe vira `<br>` depois do escape, sem escapar o `<br>`.
  - O `abertura` aceita string ou lista (`is string`).
- [ ] **Step 4: Testar.** Rodar `pytest -q tests`. Esperado: tudo passa.
- [ ] **Step 5: Commit.** `git commit -m "feat(fusopar-email): modelo em Jinja igual ao JS, Node antes do pytest na CI"`

### Task 5: Exemplos estáticos e texto da skill

**Files:**
- Create: `scripts/gerar_exemplos_email.py` (renderiza, com o Jinja, os casos `relatorio`, `aviso`, `acao` e `erro` em `assets/exemplos/<nome>.html`, como documento completo: `<!DOCTYPE html>`, `<html lang="pt-BR">`, `<meta charset="UTF-8">`, `<meta name="color-scheme" content="light">`, o assunto em `<title>` e o `email(d)` no `<body>`)
- Create: `plugins/fusopar/skills/fusopar-email/assets/exemplos/{relatorio,aviso,acao,erro}.html` (gerados)
- Modify: `plugins/fusopar/skills/fusopar-email/SKILL.md`
- Create: `plugins/fusopar/skills/fusopar-email/references/anatomia.md`, `references/inventario-2026-11-09.md`
- Modify: `tests/test_email_fusopar.py`

**Interfaces:**
- Consumes: `renderizar_jinja` e `CASOS` (Task 4). O script expõe `gerar(destino: Path) -> dict[str, str]` (nome → html), que o teste também chama.

- [ ] **Step 1: Teste que falha.** `test_exemplos_estao_atualizados`: para cada nome, o arquivo em `assets/exemplos/` é igual a `gerar(...)[nome]`. A mensagem de falha manda rodar `python scripts/gerar_exemplos_email.py`.
- [ ] **Step 2: Conferir a falha.** Rodar `pytest -q tests/test_email_fusopar.py -k exemplos`. Esperado: FAIL.
- [ ] **Step 3: Gerar.** Implementar o script e rodá-lo.
- [ ] **Step 4: Conferir no navegador.** Abrir os 4 exemplos no navegador lado a lado com `docs/superpowers/maquetes/2026-11-09-email/variacoes.html`. Os selos não aparecem (`{{SELOS_URL}}`), mas o alt sim. A estrutura e as cores precisam bater com a maquete. Conferir também com 390px de largura.
- [ ] **Step 5: Escrever o `SKILL.md`**, em até cerca de 120 linhas, com estas seções:
  - **Quando usar:** só e-mail interno; cliente e fornecedor ficam fora.
  - **Regras que não se negociam:** as do contrato; escapar dados; não mudar regra de negócio; não mexer em fluxo publicado do N8N nem em produção sem pedido.
  - **As 4 variações:** quando usar cada uma (tabela do spec 4.3).
  - **Assunto:** a tabela do contrato.
  - **Como usar:**
    - Python: copiar o `.j2` para os templates do projeto e importar as macros;
    - Node/Next: copiar o `.js` e importar com `require`/`import`;
    - N8N: colar o conteúdo do `.js` no nó Code e terminar com `return [{ json: montarEmail({...}) }];`, mandando `html` e `assunto` para o nó do Outlook com `bodyContentType` `html`.
  - **Selos:** a URL vem da configuração do projeto (`FUSO_EMAIL_SELOS_URL`), nunca escrita na skill; está documentada no README do projeto.
  - **Envio:** usar o módulo que o projeto já tem; projeto novo segue o padrão Graph do Painel de Cotações (`graph_mail.py`), só como referência de leitura.
  - **Roteiro de troca de um e-mail existente:** os 7 passos do spec 4.7, com a página de comparação antes × depois e a espera pela aprovação do Lucas.
  - **Fila:** um issue do repositório `fusopar-ia`.
- [ ] **Step 6: Escrever as referências.**
  - `references/anatomia.md`: as tabelas do contrato (cores, selos, escape) e o porquê de cada restrição do Outlook (spec, seção 3).
  - `references/inventario-2026-11-09.md`: copiar o apêndice do spec, com o cabeçalho "Retrato de 09/11/2026; conferir antes de usar".
- [ ] **Step 7: Testar tudo.** Rodar `pytest -q tests`, `python scripts/varrer_segredos.py .`, `claude plugin validate .` e `claude plugin validate plugins/fusopar`. Esperado: tudo passa.
- [ ] **Step 8: Commit.** `git commit -m "feat(fusopar-email): exemplos, SKILL.md, anatomia e inventário"`

### Task 6: Hospedagem dos selos em `/email/` (só com pedido explícito)

**Files:** nenhum no repositório.

Sem esta task, a URL dos selos não existe. O caminho do Painel de Cotações tem 3 dos 4 selos em SVG, com outros nomes. Então, enquanto ela não for feita, o teste de envio (Task 7) confere tudo **menos** os selos.

- [ ] **Step 1: Preparar sem executar.** Deixar pronto, para mostrar ao Lucas:
  - o bloco `location /email/ { alias /var/www/fusopar-email/; }` para o `intelligence.fusopar.com.br.conf`, com `add_header Cache-Control "public, max-age=86400"` e sem `autoindex`;
  - os comandos para copiar `assets/selos/*.png` para `/var/www/fusopar-email/selos/`;
  - `nginx -t` antes de `systemctl reload nginx`.
- [ ] **Step 2: Executar, só com pedido do Lucas na conversa.** Depois, conferir de fora da rede (WebFetch) que `https://intelligence.fusopar.com.br/email/selos/gptw-varejo-2025.png` responde PNG, e que os outros 3 também.

### Task 7: Teste de envio real (com o Lucas)

**Files:** nenhum no repositório. O JSON do fluxo fica no scratchpad da sessão.

- [ ] **Step 1: Montar o fluxo de teste do N8N**, com nome "TESTE padrão e-mail (fusopar-email)", nesta ordem:
  - gatilho manual;
  - nó Code com o conteúdo de `email-fusopar.js` e os 4 casos (`relatorio`, `aviso`, `acao` e `erro` do `casos.json`), um item por caso, com `selosUrl = "https://intelligence.fusopar.com.br/email/selos/"` se a Task 6 foi feita; senão, sem `selosUrl`;
  - nó Outlook `send` com `bodyContentType: html`, `subject = {{$json.assunto}}`, `bodyContent = {{$json.html}}` e destinatário vazio.
  
  Sem `credentials` nem `id` no JSON.
- [ ] **Step 2: Entregar ao Lucas.** O Lucas importa, escolhe a credencial, preenche a própria caixa, roda uma vez e desativa. Ninguém cria fluxo pela API.
- [ ] **Step 3: Conferir com os prints.** Com os prints do Lucas, conferir:
  - Outlook desktop, claro e escuro;
  - Outlook na web;
  - Outlook no celular;
  - imagens bloqueadas.
  
  Anotar no PR o que passou e o que **não foi conferido** (os selos, se a Task 6 não foi feita). Se algo quebrar, ajustar as Tasks 3 e 4 e repetir.

### Task 8: Issue da fila e PR

- [ ] **Step 1: Issue da fila, só com o ok do Lucas.** Criar no `suportefusopar/fusopar-ia` o issue "Fila: e-mails internos para o padrão fusopar-email", com uma caixa por linha do inventário, sem os marcados como **fora**. O piloto Treinamentos NR vai em primeiro.
- [ ] **Step 2: Abrir o PR, com o ok do Lucas.** Abrir o PR da branch para `main`, com: o resumo, o resultado dos testes, os prints da Task 7, o que ficou sem conferir e um aviso de que a revisão é de um colega.
