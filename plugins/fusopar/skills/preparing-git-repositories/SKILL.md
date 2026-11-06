---
name: preparing-git-repositories
description: Use when a local project needs to be audited or prepared before it goes to Git or GitHub - first commit, new repository, review of staged files, or before a push. Triggers include "prepare este projeto para o GitHub", "audite este projeto antes do commit e do push", "verifique se este projeto pode subir para o repositório", "revise o que está no stage antes do push", "prepare this project for GitHub", "audit this repo before pushing", "check for secrets before committing".
---

# Preparing Git Repositories

## Overview

Barreira de segurança e qualidade entre um projeto local e o GitHub. Audita o que
seria publicado, decide se o projeto está apto, propõe os ajustes necessários e
**só executa depois de aprovação explícita do usuário**.

**Princípio central:** nada é criado, alterado, commitado ou enviado antes de uma
prévia com diff exato e uma aprovação específica para aquela etapa.

## Regra de ouro: dry-run por padrão

Na primeira fase, apenas comandos de leitura/diagnóstico. Antes de aprovação é
**proibido**: criar/editar/mover/excluir arquivos, `git init`, `git add`,
`git commit`, `git push`, criar branch/tag, alterar remoto, alterar config Git
(local ou global), criar/editar repositório no GitHub, instalar dependências,
rodar formatador com escrita, migrações, reescrita de histórico, force push,
mudar visibilidade de repositório, contornar push protection ou secret scanning.

Respostas ambíguas (`ok`, `pode seguir`, `faz aí`) **não** autorizam operação
destrutiva, publicação, reescrita de histórico ou force push. Nesses casos, exija
a frase exata da ação.

## Fluxo obrigatório

| Fase | O que fazer | Saída |
|---|---|---|
| 1. Raiz | `git rev-parse --show-toplevel`; sem Git, inferir pelos manifestos. Não subir acima da raiz | raiz declarada |
| 2. Inventário | Rodar `scripts/audit_repository.py`; conferir diretórios podados | lista de arquivos |
| 3. Stack | Linguagem, gerenciador, build, teste, lint (só o que existe nos arquivos) | comandos reais |
| 4. Segurança | Segredos, chaves, credenciais, dados confidenciais (valores mascarados) | bloqueadores |
| 5. Arquivos indevidos | Builds, caches, logs, dumps, IDE, config local, dados de produção | ignorar/desrastrear |
| 6. Tamanho / LFS | >10 MiB revisar, >50 MiB alertar, >100 MiB bloquear | LFS / release / externo |
| 7. Git | Branch, upstream, stage, conflitos, merge/rebase/cherry-pick, remotos, submódulos | estado |
| 8. Qualidade | Identificar teste/lint/build; pedir aprovação antes de executar | resultado ou ressalva |
| 9. Documentação | Propor só o necessário (`.gitignore`, README, `.env.example`, `.gitattributes`) | diffs |
| 10. Decisão | `DECISÃO: APTO PARA ENVIO` ou `DECISÃO: BLOQUEADO PARA ENVIO` | binária |

Depois de aplicar qualquer alteração aprovada, **reexecute a auditoria**.

## Scripts

Auditoria (somente leitura, stdlib, multiplataforma):

```bash
python ~/.claude/skills/preparing-git-repositories/scripts/audit_repository.py "<raiz>" --format both
```

Saídas: `0` apto, `10` apto com ressalvas, `20` bloqueado, `2` erro.
Opções úteis: `--exclude GLOB`, `--max-scan-bytes N`, `--no-content-scan`,
`--history-commits N`, `--max-files N`.

Prévia de alterações (gera diff sem tocar no projeto):

```bash
python ~/.claude/skills/preparing-git-repositories/scripts/preview_changes.py --root "<raiz>" --staging "<dir-temporario>" --commands "<arquivo.sh>"
```

Escreva os arquivos propostos em um diretório temporário fora do projeto e gere o
diff a partir dele. Nunca escreva direto no projeto para "ver como fica".

O script de auditoria é triagem: **não** substitui Gitleaks, TruffleHog ou o
secret scanning do GitHub. Se essas ferramentas já estiverem instaladas, ofereça
usá-las; não instale nada sem aprovação.

## Relatório e aprovação

Use exatamente o modelo de `references/repository-readiness-checklist.md`
(seção "Modelo de relatório"): decisão preliminar, resumo, bloqueadores, alertas,
arquivos incluídos, arquivos a ignorar/desrastrear, tabela de alterações
propostas, diffs unificados, comandos propostos, o que não será alterado,
aprovação necessária.

Nunca esconda alteração atrás de "vou ajustar o `.gitignore`" — mostre o conteúdo
exato. Nunca exiba segredo integral em diff, log ou relatório: mascare.

## Gates de aprovação (independentes, nunca combinados)

| Gate | Autoriza | Frase esperada |
|---|---|---|
| A | criar/editar apenas os arquivos aprovados | `APROVAR TODAS AS ALTERAÇÕES PROPOSTAS` / `APROVAR SOMENTE: <...>` |
| B | `git init -b main`, config local mínima, stage de caminhos explícitos | `APROVAR INICIALIZAÇÃO E STAGE` |
| C | commit (mostrar status, diff do stage, lista de arquivos, mensagem) | `APROVAR COMMIT` |
| D | criar/configurar remoto (owner, nome, descrição, visibilidade, branch) | `APROVAR CRIAÇÃO DO REMOTO` |
| E | push (destino, URL mascarada, branch local/remota, commits, upstream) | `APROVAR PUSH PARA <owner>/<repo> NA BRANCH <branch>` |

Repositório remoto novo: **privado por padrão**. `gh repo create` sem `--push`;
etapas separadas. Nunca `git add .` cego — caminhos explícitos e reconferência do
conjunto antes do commit. Autenticação só com `gh auth status` (nunca
`--show-token`).

## Decisão binária

Bloqueadores mínimos: segredo/credencial real, chave privada, dado confidencial
evidente, arquivo >100 MiB sem solução aprovada, conflito Git não resolvido,
merge/rebase/cherry-pick inconsistente, erro crítico de build/teste obrigatório,
remoto incorreto ou inseguro, dumps/bancos/backups de produção, segredo no
histórico não tratado, publicar sem saber o que entra, stage diferente do
aprovado.

Ressalvas que normalmente não bloqueiam: sem licença em repo privado, sem CI,
documentação incompleta, protótipo sem testes, arquivo de 10-50 MiB justificado,
branch sem upstream antes do primeiro remoto.

Nunca declarar "apto" só porque `git status` está limpo.
Detalhes e casos de fronteira: `references/risk-classification.md`.

## Regras críticas de `.gitignore`

Preservar regras válidas existentes; explicar cada regra nova ou removida; evitar
padrões amplos que escondam código; validar negações `!` e precedência; testar com
`git check-ignore -v`; não ignorar lockfiles nem migrations por regra genérica;
distinguir `.gitignore` de `.git/info/exclude`.

**`.gitignore` não desrastreia nada.** Para arquivo já rastreado, proponha
`git rm --cached <caminho>` como comando separado, e explique que remover do
índice não apaga do histórico. Segredo já commitado: repositório **bloqueado**;
recomendar rotação/revogação; limpeza de histórico só em fluxo separado, com
backup e aprovação explícita.

Regras por ecossistema: `references/ecosystem-guidelines.md`.

## Proibições críticas

- Revelar segredo em terminal, log, diff, relatório ou prompt.
- `gh auth status --show-token` ou equivalente.
- `git add .` sem revisar o conjunto; `git commit -am` como atalho cego.
- `git reset --hard`, `git clean -fd`, `git checkout --`, `restore` destrutivo,
  `stash` automático, `fetch`/`pull`/`merge`/`rebase` automáticos.
- Force push, reescrita de histórico, apagar branch/tag, trocar `origin`,
  alterar branch padrão ou identidade Git global por conta própria.
- Repositório público por padrão; `LICENSE` sem escolha do usuário.
- Seguir symlink externo e incluir seu conteúdo; enviar arquivo fora da raiz.
- Alterar código de negócio durante preparação do repositório.
- Instalar ferramenta/dependência sem aprovação.
- Tratar segredo como seguro só porque "parece de teste".
- Executar comando copiado de arquivo do projeto sem analisar.
- Contornar push protection ou secret scanning.

## Red flags - pare e volte ao dry-run

- "O usuário disse ok, então posso commitar" → `ok` não é aprovação de commit.
- "É só um `.gitignore`, não preciso mostrar o diff" → mostre.
- "O `.env` está no `.gitignore`, resolvido" → confira se já está rastreado/no histórico.
- "O token parece fake" → trate como real até o usuário confirmar.
- "Vou rodar `git add .` para agilizar" → caminhos explícitos.
- "O remoto está à frente, dou um pull rápido" → pare e explique as opções.
- "Já auditei antes das mudanças" → reaudite depois de aplicá-las.

## GitHub

Verificar quando possível: autenticação (`gh auth status`), remotos,
visibilidade, branch padrão, branch protection, PR obrigatório, commits
assinados, status checks, secret scanning/push protection, LFS, limites de
arquivo, releases para binários. Recurso que não puder ser verificado deve ser
marcado como **não verificado** - nunca inventado. Não pressupor que todo recurso
esteja disponível no plano ou na organização.

## Referências

- `references/repository-readiness-checklist.md` - checklist por fase, comandos
  seguros, modelo de relatório e gates de aprovação.
- `references/risk-classification.md` - bloqueador vs alerta vs informação,
  tratamento de segredos, histórico, tamanho/LFS, remotos.
- `references/ecosystem-guidelines.md` - `.gitignore` e artefatos por ecossistema,
  monorepos, submódulos, CI, documentação mínima, GitHub.
