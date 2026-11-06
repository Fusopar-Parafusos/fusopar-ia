# Plugin Fusopar para o Claude Code — Desenho

Data: 06/11/2026 · Autor do pedido: Lucas Tochetto (TI) · Base factual: levantamento só leitura dos 18 projetos da VM 172.17.2.158 em 06/11/2026 e da pasta `P:\TI\IA\skills`.

## 1. Intenção

A TI e o time de desenvolvimento com IA da Fusopar querem uma base comum, "nativa da Fusopar", que qualquer pessoa use junto com o Claude Code: o jeito Fusopar de fazer login, cadastro de acesso, integração com o D365, deploy, revisão e interface, e o mapa do que já existe. Cada um continua trabalhando do seu jeito; a base oferece o que já foi resolvido para ninguém reinventar.

Por quê agora (fatos do levantamento):
- 17 dos 18 projetos validam o login com Microsoft Graph `/me`, e o arquivo `graph.py` existe em **6 versões**. Há 6 modelos de permissão diferentes.
- `d365/auth.py` está copiado idêntico em 5 sites; outros 7 projetos têm cliente OData próprio (8.939 linhas no painel de cotações, 6.956 no de demandas). Cada um reaprende os limites do OData deste ambiente.
- 9 projetos **gravam** no D365; só 2 bloqueiam as ferramentas de escrita do MCP do D365 no `.claude/settings.json`.
- A skill `fusopar-login` está copiada em 7 pastas de projeto, em 2 versões. O Guia de Interface existe em v2.3 e v3.0, com docx copiado em vários repositórios.
- `P:\TI\IA\skills` (8 skills, de 05/08 a 03/11/2026) é recente e boa, mas é pasta de rede sem histórico: não há como saber o que mudou, quem mudou, nem atualizar as cópias espalhadas.

## 2. Objetivos, não objetivos, antiobjetivos

**Objetivos**
1. Uma fonte única, versionada e revisada por PR, das skills e regras Fusopar.
2. Instalação em um comando no Claude Code de cada pessoa; atualização sem copiar pasta.
3. As 8 skills de `P:\TI\IA\skills` entram **como estão** (mesmo conteúdo, mesma compatibilidade com outros agentes).
4. Cobrir as lacunas que se repetem nos projetos: conhecimento do D365, roteiro de projeto novo e mapa dos projetos.

**Não objetivos (deste projeto)**
- Biblioteca de código comum (`fusopar-core`: cliente D365 e validação de login). É código que os projetos importam, com testes e versão próprios; fica num repositório separado e num desenho separado, depois deste.
- Ligar o fusopar-mcp. Ele está pronto e em espera; quando existir em HTTP, o plugin ganha a conexão (`.mcp.json`) numa versão nova.
- Reescrever ou "melhorar" as skills existentes na migração.
- Forçar todos os projetos a um único fluxo de branch, stack ou deploy.

**Antiobjetivos (fracasso mesmo funcionando)**
- O plugin contradizer o CLAUDE.md de um projeto. O CLAUDE.md do projeto sempre vence.
- As skills voltarem a ser copiadas para dentro dos projetos e divergirem de novo.
- Injetar texto grande em toda sessão (custo e ruído em todo projeto de todo mundo).
- Qualquer segredo, IP de banco com senha, chave ou e-mail pessoal no repositório.

## 3. Restrições

- Formato de plugin do Claude Code (marketplace num repositório GitHub). Funciona no CLI e na aba Code do app.
- Repositório privado na organização `suportefusopar`; quem instala precisa de acesso de leitura a ele com a própria conta GitHub.
- Português do Brasil no conteúdo; nomes de skill no padrão `fusopar-*` já usado.
- Windows (onde o time desenvolve) e Linux (VM).
- As skills têm `agents/openai.yaml` (metadado para outro agente). Manter os arquivos, para não quebrar quem usa a pasta fora do Claude.

## 4. Desenho

### 4.1 Repositório e distribuição (decisão minha)
- Repositório `suportefusopar/fusopar-ia`, branch `main` protegida, mudança só por PR com revisão de outra pessoa.
- O repositório é ao mesmo tempo o **marketplace** `fusopar` e contém o **plugin** `fusopar`.
- Instalação documentada no README:
  ```
  /plugin marketplace add suportefusopar/fusopar-ia
  /plugin install fusopar@fusopar
  ```
- Versão semântica no `plugin.json` + `CHANGELOG.md` na raiz do plugin; cada PR que muda conteúdo sobe a versão.

### 4.2 Estrutura
```
fusopar-ia/
  .claude-plugin/marketplace.json
  plugins/fusopar/
    .claude-plugin/plugin.json
    CHANGELOG.md
    skills/
      fusopar-cadastro-acesso/   (migrada de P:, sem mudança)
      fusopar-code-review/       (migrada)
      fusopar-deploy-setup/      (migrada)
      fusopar-design-system/     (migrada)
      fusopar-dev-audit/         (migrada)
      fusopar-dev-migrate/       (migrada)
      fusopar-login/             (migrada)
      preparing-git-repositories/(migrada)
      fusopar-d365/              (nova)
      fusopar-novo-projeto/      (nova)
      fusopar-mapa-projetos/     (nova)
    hooks/
      hooks.json
      contexto_fusopar.py        (+ testes)
  tests/                         (validação do repositório)
  .github/workflows/ci.yml
  README.md
  CLAUDE.md
```

### 4.3 Skills novas
- **`fusopar-d365`** — o que já se sabe do D365 F&O deste ambiente, para qualquer projeto que lê ou grava: autenticação de serviço (nomes de variável, nunca valores), limites do OData (`startswith`/`contains` dão HTTP 400; sem deep insert), paginação, réplica `fusopar_bi` (o que tem e o que não tem, frequência), gravação (o ERP é a fonte; mostrar o que ele devolveu; falha técnica não é reprovação), sandbox × produção, e o mapa "quem já resolveu o quê" (qual projeto tem a implementação de referência de cada coisa). Fonte: memórias e docs já existentes nos projetos, consolidadas e datadas.
- **`fusopar-novo-projeto`** — roteiro para começar um painel/sistema novo: escolher porta e prefixo livres (consulta o mapa), CLAUDE.md inicial, `.claude/settings.json` (oferece o `deny` das ferramentas de escrita do D365-ERP-MCP como opção do projeto, sem impor), login (`fusopar-login`), acesso (`fusopar-cadastro-acesso`), interface (`fusopar-design-system`), repositório (`preparing-git-repositories`) e pipeline (`fusopar-deploy-setup`). Ela encadeia as outras; não duplica o conteúdo delas.
- **`fusopar-mapa-projetos`** — referência com uma ficha por projeto: para que serve, setor, repositório, porta, prefixo nginx, unit/forma de execução, banco (nome, sem credencial), fontes (D365, réplica, Graph, TOTVS), se grava no D365, auth, dono. Gerada a partir do levantamento e datada; enquanto o fusopar-mcp não estiver ligado, é a resposta para "isso já existe?" e "essa porta está livre?".

### 4.4 Hook
- **`contexto_fusopar`** (SessionStart): no máximo ~15 linhas, só quando a pasta é um projeto Fusopar (repositório remoto em `suportefusopar/`): lembra que as skills `fusopar-*` existem, que o CLAUDE.md do projeto vence, que produção não se edita e que segredo não entra no repositório. Fora de projeto Fusopar, não injeta nada.
- **Sugestão de projeto novo (decisão minha):** o mesmo hook acrescenta uma linha quando a pasta é um repositório `suportefusopar/` **sem CLAUDE.md**: diz ao Claude para oferecer a skill `fusopar-novo-projeto`. Ele só oferece; nada roda sem a pessoa pedir.
- **Sem bloqueio de escrita no D365 pelo plugin** (decisão do time, 06/11): cada projeto decide. Quem quiser bloquear usa o `deny` nativo do `.claude/settings.json` do projeto, como o Painel de Qualidade já faz; `fusopar-d365` e `fusopar-novo-projeto` explicam como.

### 4.5 CI do repositório
- Valida o marketplace e o plugin (comando de validação de plugin do Claude Code, se disponível; senão, checagem de JSON e de estrutura).
- Cada `SKILL.md` tem `name` igual à pasta e `description` não vazia.
- Testes do hook (pytest).
- Varredura de segredo (padrões de chave, senha, connection string, `x-api-key`).

### 4.6 Migração da pasta `P:` e das cópias nos projetos
- O conteúdo de `P:\TI\IA\skills` é copiado para o repositório no PR da Fase 1, sem alteração (o diff do PR prova isso).
- A partir daí, o repositório é a fonte. O destino da pasta `P:` depende da decisão da seção 6.
- As cópias de skill dentro dos projetos (ex.: `fusopar-login` em 7 pastas) **não** são removidas por este projeto: cada dono remove a sua quando instalar o plugin. A lista dessas cópias vai no README como pendência.

### 4.7 Decisões técnicas fechadas na revisão do desenho (minhas)
- **Criação do repositório:** criado com a conta `suportefusopar` (a que tem escopo `workflow` no `gh`), como o `fusopar-mcp`. A conta do GitHub é compartilhada pelo time, então todos têm acesso e o GitHub não consegue exigir "revisão de outra pessoa": a regra "mudança só por PR, lido por um colega antes do merge" fica escrita no CLAUDE.md e no README.
- **Atualização em repositório privado:** a instalação usa a credencial git que a pessoa já tem (`gh auth`). A atualização automática em segundo plano depende de token no ambiente; o README documenta `/plugin marketplace update fusopar` como caminho garantido. O critério 5 da seção 5 é provado com esse comando.
- **Fontes das skills novas:** o levantamento de 06/11 (fichas dos 18 projetos, sem segredo) entra no repositório como base de `fusopar-mapa-projetos`; `fusopar-d365` parte dos CLAUDE.md, docs e notas dos projetos que já registram esses limites. Nome de pessoa como dono é aceito; e-mail pessoal não entra.
- **"Sem mudança" na migração:** significa o conteúdo autoral das 8 skills. Arquivos gerados (`__pycache__`, `*.pyc`) não entram. Se a varredura de segredo acusar algo numa skill migrada, é achado real: para e revisa, não se cria exceção na varredura para fazer a CI passar.
- **Nomes dentro do plugin:** as skills ficam com prefixo do plugin (`fusopar:fusopar-login`). Durante a transição, um projeto com cópia local vê as duas; isso é aceito e a Fase 3 remove as cópias. Scripts das skills com caminho relativo à própria pasta continuam funcionando porque a pasta da skill vai inteira.

## 5. Como saber que funcionou

1. Num Windows com o Claude Code e sem nada da Fusopar, os dois comandos do README instalam o plugin e as 11 skills aparecem.
2. Pedido "crie a tela de login no padrão Fusopar" num projeto de teste aciona `fusopar-login` do plugin.
3. `fusopar-novo-projeto`, num projeto de teste, oferece o `deny` do D365 e só o grava se a pessoa aceitar.
4. Numa pasta que não é projeto Fusopar, o SessionStart não injeta nada; num projeto Fusopar, injeta só o bloco curto. Num repositório Fusopar sem CLAUDE.md, o Claude oferece `fusopar-novo-projeto` sem executá-la.
5. Uma mudança via PR (sobe versão) chega a quem já instalou com a atualização do marketplace.
6. CI verde no repositório.

## 6. Decisões do time (06/11/2026, Lucas)

1. **Quem cuida:** todo o time; a conta do GitHub é compartilhada. Ver 4.7.
2. **Escrita no D365 pelo Claude:** não bloquear por padrão; cada projeto decide. Ver 4.4.
3. **Pasta `P:\TI\IA\skills`:** sem decisão. Até o time decidir, a pasta fica intocada (o plugin não apaga nem escreve nela) e o README diz que o repositório é a fonte. Volta à pauta na Fase 3.
4. **Participação:** os colegas da TI/IA. O primeiro PR do repositório é este desenho, para eles comentarem antes da construção.

## 7. Deixado para o builder

- Formato exato do `marketplace.json`/`plugin.json` e de `hooks.json` segundo a documentação atual do Claude Code.
- Nomes exatos de todas as ferramentas de escrita do D365-ERP-MCP (confirmar na lista de ferramentas real).
- Como o hook detecta "projeto Fusopar" (remoto git é a sugestão).
- O conteúdo inicial de `fusopar-d365` e `fusopar-mapa-projetos`, a partir das fontes citadas, sem segredo.

## 8. Fases

1. Repositório + marketplace + plugin com as 8 skills migradas sem mudança + CI. (Já entrega valor: fonte única e instalação.)
2. Skills novas (`fusopar-d365`, `fusopar-novo-projeto`, `fusopar-mapa-projetos`) e hooks.
3. Distribuição para o time e remoção das cópias nos projetos (cada dono).
4. Depois, projetos separados: biblioteca `fusopar-core`; conexão do fusopar-mcp quando ele for ligado.
