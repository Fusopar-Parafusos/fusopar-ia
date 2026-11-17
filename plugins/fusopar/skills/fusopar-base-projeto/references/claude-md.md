# CLAUDE.md do projeto

Meta: **menos de 200 linhas**. Arquivo longo ou gerado automaticamente não melhora o acerto da IA e encarece cada sessão (estudo da ETH Zurich com agentes de código, 2026; docs do Claude Code sobre memória). Para cada linha, pergunte: "a IA acharia isso lendo o código?" Se sim, tire.

## Esqueleto

```markdown
# <Projeto>

<O que é em até 2 linhas: quem usa, de onde vêm os dados.>

## Comandos
- Ambiente: <comando exato>
- Testes: <comando exato; como rodar um arquivo só>
- Lint: <comando exato>
- Modo local: <comando exato> (sem .env, dublês ligados)

## Ambientes
| | DEV | PROD |
|---|---|---|
| Endereço | ... | ... |
| Branch | ... | ... |
| Banco | ... | ... |

## Fluxo
<Com homologação ou direto, e por quê (critério da fusopar-base-projeto).>

## Sempre / perguntar / nunca
- Sempre: ...
- Perguntar antes: ...
- Nunca: ...

## O que já quebrou
- <data> <o que aconteceu> → <regra que saiu disso>
```

Endereços e IPs ficam no CLAUDE.md do projeto (que é privado), nunca no plugin.

## O que não pôr

- Visão geral do código ou da estrutura de pastas: a IA lê sozinha.
- O que o linter, o formatador ou o teste já garantem.
- Regra que não pode ter exceção: vira trava no `.claude/settings.json` ou hook (pilar 2), não texto.
- Conteúdo de skill do plugin: cite a skill.
- Segredo, connection string, e-mail pessoal.

## Hábitos que entram em "Sempre" ou "Nunca"

- Funcionalidade nova visível ao usuário: esboço da tela antes do código. No Painel-Qualidade, uma coluna foi mergeada e revertida no mesmo dia por pular esse passo.
- Branch de trabalho em worktree dentro do repositório (`.claude/worktrees/<assunto>`); removido depois do PR. Mais de uma sessão na mesma pasta muda o código das outras.
- Nunca editar código na VM. Já houve projeto com código só na VM, sem git (cafedirecao, kanban).
- PR com base na branch de destino; depois do merge, conferir que chegou.

## Manter

Corrigiu a IA duas vezes pela mesma coisa? Vira linha no CLAUDE.md (ou trava). Linha que ninguém mais precisa sai.
