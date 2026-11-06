# Checklist de prontidão, comandos seguros e modelo de relatório

## Fase 1 - Raiz

- [ ] `git rev-parse --show-toplevel` (se falhar, inferir raiz pelos manifestos).
- [ ] Se a pasta atual for subdiretório do toplevel, perguntar qual raiz auditar.
- [ ] Declarar a raiz analisada no relatório. Nunca subir acima dela.
- [ ] Detectar monorepo, repositório aninhado, worktree, submódulo, symlink,
      arquivo apontando para fora da raiz, múltiplos projetos na mesma pasta.

## Fase 2 - Inventário

- [ ] Rodar `audit_repository.py`.
- [ ] Ler a seção "Diretórios podados" e confirmar que nenhum contém código-fonte.
- [ ] Para repositório existente, separar: rastreados, modificados, no stage,
      não rastreados, ignorados, fora do escopo do Git.

## Fase 3 - Stack

- [ ] Confirmar linguagem, gerenciador, build, teste, lint a partir dos arquivos.
- [ ] Não inventar comando que não esteja sustentado por um arquivo do projeto.

## Fase 4 e 5 - Segurança e arquivos indevidos

- [ ] Revisar todos os achados de `segredo` e `conteudo`.
- [ ] Para cada arquivo sensível: está rastreado? está no stage? está no histórico?
- [ ] Confirmar que nenhum valor apareceu integralmente no relatório.
- [ ] Para arquivo já rastreado, propor `git rm --cached` como comando separado.

## Fase 6 - Tamanho e LFS

- [ ] Classificar >10 MiB, >50 MiB, >100 MiB.
- [ ] `git lfs version` apenas para verificar presença; não instalar nem migrar.
- [ ] Banco/dump grande: recomendar armazenamento apropriado, não Git comum.

## Fase 7 - Git

- [ ] Branch, upstream, ahead/behind, detached HEAD.
- [ ] Conflitos e operação em andamento (merge/rebase/cherry-pick/revert/bisect).
- [ ] Remotos (URL mascarada), duplicados, credencial embutida, http:// sem TLS.
- [ ] Stage pré-existente à execução da skill.
- [ ] Submódulos, LFS, permissões, finais de linha, colisão de caixa.

## Fase 8 - Qualidade

- [ ] Listar os comandos que pretende executar e seus efeitos colaterais.
- [ ] Pedir aprovação antes de rodar qualquer comando que escreva, instale,
      acesse rede ou demore.
- [ ] Falha em verificação crítica conhecida impede o "apto".
- [ ] Ausência de testes é ressalva, não falha automática.

## Fase 9 - Documentação

- [ ] Propor apenas o necessário. Nada de arquivo burocrático sem uso.
- [ ] Não inventar autor, empresa, e-mail, licença ou copyright.
- [ ] `.env.example` só com placeholders.
- [ ] `LICENSE` somente após escolha consciente do usuário.

## Fase 10 - Decisão

- [ ] Emitir `DECISÃO: APTO PARA ENVIO` ou `DECISÃO: BLOQUEADO PARA ENVIO`.
- [ ] Reexecutar a auditoria após aplicar alterações aprovadas.

## Comandos seguros (leitura/diagnóstico)

```bash
git rev-parse --is-inside-work-tree
git rev-parse --show-toplevel
git status --porcelain=v1 -b
git diff --stat
git diff
git diff --cached --stat
git diff --cached
git branch -vv
git remote -v
git ls-files
git ls-files --others --exclude-standard
git ls-files --others --ignored --exclude-standard --directory
git check-ignore -v <arquivo>
git log --oneline --decorate -n 10
git submodule status
git lfs version
gh auth status
```

## Comandos que exigem aprovação prévia

```bash
git init -b main
git add <caminhos-explicitos>
git commit -m "<mensagem>"
git remote add origin <url>
git push -u origin <branch>
gh repo create <owner>/<repo> --private --source . --remote origin
git rm --cached <caminho>
git lfs install
git lfs track "<padrao>"
```

## Comandos proibidos sem fluxo separado, backup e frase exata

```text
git push --force / --force-with-lease
git reset --hard / git clean -fd / git checkout -- / git restore (destrutivo)
git stash (automático)
git fetch / pull / merge / rebase (automáticos)
git filter-repo / BFG / rebase -i (reescrita de histórico)
git branch -D / git tag -d / git push --delete
git config --global (qualquer alteração)
gh repo edit --visibility public
gh auth status --show-token (proibido em qualquer caso)
```

## Modelo de relatório

Reproduzir esta estrutura exatamente, na ordem, antes de qualquer alteração:

````markdown
# Auditoria do repositório

## Decisão preliminar
APTO PARA ENVIO | BLOQUEADO PARA ENVIO

## Resumo
- Raiz analisada:
- Stack detectada:
- Estado do Git:
- Branch atual:
- Remoto:
- Quantidade de arquivos analisados:
- Quantidade de arquivos que seriam enviados:

## Bloqueadores
1. ...

## Alertas e ressalvas
1. ...

## Arquivos que seriam incluídos
- ...

## Arquivos que devem ser ignorados ou removidos do stage
- ...

## Alterações propostas
| Ação | Arquivo | Motivo | Risco |
|---|---|---|---|
| Criar | `.gitignore` | ... | Baixo |

## Diferenças propostas
```diff
[diff unificado de cada arquivo]
```

## Comandos propostos
```bash
[comandos exatos, na ordem em que seriam executados]
```

## O que não será alterado
- ...

## Aprovação necessária
Responda com uma das opções:
- `APROVAR TODAS AS ALTERAÇÕES PROPOSTAS`
- `APROVAR SOMENTE: <arquivos ou ações>`
- `REVISAR: <ajuste desejado>`
- `CANCELAR`
````

## Gates de aprovação

| Gate | Escopo | Antes de pedir, mostrar | Frase exata |
|---|---|---|---|
| A | criar/editar arquivos | tabela + diff de cada arquivo | `APROVAR TODAS AS ALTERAÇÕES PROPOSTAS` ou `APROVAR SOMENTE: <...>` |
| B | `git init -b main`, config local mínima, stage | lista de caminhos explícitos que entram no stage | `APROVAR INICIALIZAÇÃO E STAGE` |
| C | commit | `git status`, `git diff --cached`, lista de arquivos, mensagem proposta | `APROVAR COMMIT` |
| D | criar/configurar remoto | owner, nome, descrição, visibilidade (privado por padrão), branch padrão, issues/wiki, comando `gh repo create` exato | `APROVAR CRIAÇÃO DO REMOTO` |
| E | push | destino, URL mascarada, branch local e remota, commits que serão enviados, se cria upstream, resultado final da auditoria | `APROVAR PUSH PARA <owner>/<repo> NA BRANCH <branch>` |

Regras dos gates:

- Um gate por vez. Nunca combinar arquivos + commit + push em uma operação.
- `ok`, `pode seguir`, `faz aí`, `👍` não valem para B, C, D, E nem para operação
  destrutiva.
- Aprovação parcial (`APROVAR SOMENTE: ...`) restringe estritamente o escopo.
- Antes do stage e antes do commit, reconferir se o conjunto de arquivos é
  exatamente o aprovado. Divergência = bloqueador, volta ao relatório.
- Após aplicar o gate A, reexecutar a auditoria antes de pedir o gate B.

## Fluxo de repositório novo

1. Auditar antes de inicializar o Git.
2. Propor `.gitignore` e arquivos mínimos (staging temporário + diff).
3. Gate A. Aplicar. Reauditar.
4. Propor `git init -b main` e a lista de caminhos do primeiro commit. Gate B.
5. Mostrar `git status` e `git diff --cached`. Gate C. Commitar.
6. Confirmar owner, nome, descrição, visibilidade (privado por padrão). Gate D.
   `gh repo create` sem `--push`.
7. Revalidar destino e conteúdo. Gate E. `git push -u origin <branch>`.
8. Mostrar resultado e estado final.

## Fluxo de repositório existente

- Preservar estrutura, histórico, branch padrão, remotos e trabalho local.
- Não trocar `origin`, não apagar remoto, não sobrescrever commit.
- Não misturar preparação do repositório com mudança de funcionalidade.
- Identificar o que já estava no stage antes da skill.
- Remoto à frente ou divergente: parar, explicar opções (merge, rebase, branch
  nova, PR) com riscos, e esperar decisão.
- Branch protegida: seguir fluxo de pull request.
- Commits assinados / status checks / push protection: detectar e respeitar.
