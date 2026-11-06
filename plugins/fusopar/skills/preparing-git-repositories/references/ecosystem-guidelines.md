# Regras por ecossistema, monorepos, LFS, CI e GitHub

Só aplique a seção do ecossistema realmente detectado. Não some regras de stacks
que o projeto não usa.

## Princípios de `.gitignore`

- Preservar regras válidas existentes; justificar cada regra nova ou removida.
- Nunca padrões amplos (`*`, `*.*`, `/*`) que possam esconder código-fonte.
- Conferir negações `!`: negação não recupera arquivo dentro de diretório já
  excluído (`build/` + `!build/keep.txt` não funciona; use `build/**` com cuidado).
- Validar com `git check-ignore -v <arquivo>` os arquivos que importam.
- `.gitignore` = compartilhado no repositório. `.git/info/exclude` = local, não
  versionado. Preferência local do usuário vai em `info/exclude`.
- `.gitignore` não desrastreia: para arquivo já rastreado, `git rm --cached`.
- Nunca ignorar migrations, manifests, schemas ou qualquer arquivo necessário
  para reproduzir o projeto.

## Node.js / TypeScript

Ignorar: `node_modules/`, `dist/`, `build/`, `.next/`, `.nuxt/`, `.svelte-kit/`,
`.turbo/`, `.vercel/`, `coverage/`, `*.tsbuildinfo`, `.eslintcache`,
`npm-debug.log*`, `yarn-error.log*`, `.env`, `.env.local`, `.env.*.local`.

Versionar: **um** lockfile (o do gerenciador em uso), `package.json`, configs de
build/lint/tsconfig. `.npmrc` só se não contiver `_authToken`.

Cuidados: não ignorar `public/` nem `static/` (fonte). `.env.example` fica
versionado, com placeholders.

## Python

Ignorar: `__pycache__/`, `*.py[cod]`, `.venv/`, `venv/`, `env/` (se virtualenv),
`.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.tox/`, `.coverage`,
`htmlcov/`, `dist/`, `build/`, `*.egg-info/`, `.ipynb_checkpoints/`, `.env`.

Versionar: `pyproject.toml`, `requirements*.txt`, `poetry.lock`/`uv.lock` (para
aplicação), migrations do Alembic/Django, `.pypirc` **nunca**.

Cuidados: `env/` pode ser código; confirmar pela presença de `pyvenv.cfg`.
Notebooks podem carregar saída com dados sensíveis.

## .NET

Ignorar: `bin/`, `obj/`, `*.user`, `*.suo`, `.vs/`, `TestResults/`, `*.pdb`,
`publish/`, `appsettings.*.local.json`, `local.settings.json`.

Versionar: `*.csproj`, `*.sln`, `Directory.Build.props`, `packages.lock.json`,
`NuGet.Config` **somente** sem credencial (`<add key="ClearTextPassword" ...>` é
bloqueador).

Cuidados: `bin/`/`obj/` só são artefatos aqui; em outros ecossistemas podem ser
código. `appsettings.json` frequentemente carrega connection string real.

## Java / Kotlin

Ignorar: `target/`, `build/`, `.gradle/`, `out/`, `*.class`, `*.jar` (a menos que
seja artefato intencional), `.settings/`, `.classpath`, `.project`.

Versionar: `pom.xml`, `build.gradle(.kts)`, `settings.gradle`, `gradlew` e
`gradle/wrapper/gradle-wrapper.properties`. `~/.m2/settings.xml` nunca entra;
`settings.xml` no repositório precisa de revisão por conter `<servers>`.

## Go

Ignorar: binários compilados na raiz, `*.test`, `*.out`, `coverage.out`.
Versionar: `go.mod`, `go.sum`. `vendor/` é decisão do projeto: se existir e for
intencional, versionar; não remover por conta própria.

## Rust

Ignorar: `target/`, `**/*.rs.bk`.
Versionar: `Cargo.toml`; `Cargo.lock` para binário/aplicação (para biblioteca
pura é decisão do projeto - perguntar, não decidir).

## PHP

Ignorar: `vendor/`, `.phpunit.result.cache`, `.env`.
Versionar: `composer.json`, `composer.lock`.

## Ruby

Ignorar: `.bundle/`, `vendor/bundle/`, `log/`, `tmp/`, `coverage/`, `.env`.
Versionar: `Gemfile`, `Gemfile.lock`, `config/credentials.yml.enc` (o
`config/master.key` **nunca**).

## Docker / Terraform / Infra

Ignorar: `.terraform/`, `*.tfstate`, `*.tfstate.*`, `*.tfvars` com valores reais,
`crash.log`, `.env`, `docker-compose.override.yml` se for local.

Versionar: `Dockerfile`, `docker-compose.yml`, `*.tf`, `.dockerignore`,
`*.tfvars.example`.

Cuidados: `*.tfstate` costuma conter segredo em texto claro - bloqueador se
estiver no conjunto a enviar. `kubeconfig` e `*.kubeconfig` nunca.

## Mobile

- iOS: ignorar `Pods/` (se não versionado por decisão), `DerivedData/`,
  `*.xcuserstate`, `*.mobileprovision`, `*.p12`, `GoogleService-Info.plist` se
  contiver chave sensível.
- Android: ignorar `.gradle/`, `build/`, `local.properties`, `*.jks`, `*.keystore`,
  `google-services.json` conforme política do projeto.
- Flutter: ignorar `.dart_tool/`, `build/`, `.flutter-plugins*`.

## Projetos de dados

- Não versionar dataset grande, `.csv`/`.parquet` de produção, dump de banco,
  modelo treinado grande. Usar armazenamento externo, DVC ou LFS (com aprovação).
- Notebooks: revisar saídas (podem conter dado real e credencial).

## Monorepos e workspaces

- Detectar por `workspaces` no `package.json`, `pnpm-workspace.yaml`, `lerna.json`,
  `nx.json`, `turbo.json`, `rush.json`, `go.work`, `[workspace]` no `Cargo.toml`.
- Um `.gitignore` na raiz para o comum; `.gitignore` por pacote só quando a regra
  for específica. Nunca criar regra na raiz que conflite com pacote.
- Rodar verificações por pacote quando os comandos existirem por pacote.
- Auditar segredos em **todos** os pacotes, não só na raiz.

## Submódulos, worktrees e repositórios aninhados

- `.git` dentro de subdiretório: decidir explicitamente entre submódulo, remover
  o `.git` interno ou excluir o caminho. Nunca decidir sozinho.
- Submódulo não inicializado: alerta; não rodar `submodule update` sem aprovação.
- Worktree: confirmar em qual worktree/branch o trabalho será feito.
- Symlink para fora da raiz: não seguir, não incluir conteúdo.

## Git LFS

- Verificar presença com `git lfs version`; nunca instalar sem aprovação.
- `.gitattributes` com `filter=lfs` sem LFS instalado = bloqueador.
- `git lfs migrate` reescreve histórico: fluxo separado, backup, aprovação.
- Alternativas antes do LFS: excluir o arquivo, GitHub Release, armazenamento
  externo.

## Documentação mínima

| Arquivo | Quando propor |
|---|---|
| `.gitignore` | sempre que ausente ou incompleto para a stack |
| `README.md` | ausente; conteúdo: objetivo, requisitos, instalação, configuração, uso |
| `.env.example` | há variáveis de ambiente; só placeholders |
| `.gitattributes` | finais de linha inconsistentes, binários, LFS |
| `.editorconfig` | quando agrega valor real |
| `LICENSE` | só depois de o usuário escolher a licença |
| `CONTRIBUTING.md` / `SECURITY.md` | projeto com colaboradores ou público |
| templates de issue/PR | projeto com colaboradores |
| workflow de CI | só com comandos confiáveis e após aprovação |
| Dependabot | só após aprovação |

Não inventar informação sobre o projeto. Não incluir autor, e-mail, empresa ou
copyright sem confirmação. Não transformar projeto privado em open source.

## GitHub

- Autenticação: `gh auth status`. Nunca `--show-token`.
- Criação: `gh repo create <owner>/<repo> --private --source . --remote origin`.
  Sem `--push`: etapas separadas mantêm revisão e rastreabilidade.
- Visibilidade: **privado por padrão**. `internal` só existe em organização com
  plano compatível. Tornar público é decisão explícita do usuário.
- Branch padrão: `main`, salvo padrão diferente já adotado no projeto.
- Branch protection, PR obrigatório, status checks, commits assinados: detectar e
  respeitar; se houver proteção, seguir fluxo de pull request em vez de push
  direto.
- Secret scanning e push protection: se um push for barrado, isso é um achado
  legítimo. Nunca contornar, nunca usar bypass.
- Limites: arquivo ≥ 100 MiB é rejeitado; avisos a partir de 50 MiB.
- Binário distribuível: GitHub Release.
- Issues, wiki, discussions: confirmar com o usuário na criação do remoto.
- Recurso que não puder ser verificado (plano, política da organização,
  configuração da conta) deve ser reportado como **não verificado**.
