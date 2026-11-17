---
name: fusopar-novo-projeto
description: "Começar painel, site ou sistema interno novo da Fusopar, ou repositório da Fusopar sem CLAUDE.md. Conduz a ordem e chama as outras skills Fusopar (mapa, login, acesso, interface, D365, repositório, deploy)."
---

# Projeto novo na Fusopar

Roteiro para sair do zero até um projeto que segue o jeito Fusopar. Esta skill **conduz**; o conteúdo de cada passo está na skill indicada. Cada skill tem suas próprias paradas (aprovação, gates): respeite-as, esta não as atropela.

## Repositório que já existe, sem CLAUDE.md

O lembrete do plugin também sugere esta skill quando um repositório da Fusopar não tem CLAUDE.md. Se o projeto **já existe** (tem código, roda em algum lugar), não siga o roteiro inteiro: faça só o passo 2, deduzindo stack, comandos e regras do código e perguntando o que faltar, e o passo 3. Depois ofereça a `fusopar-base-projeto` no modo conferir (mostra o que falta na base, sem alterar nada). Os outros passos só se a pessoa pedir.

## Antes de começar

Pergunte só o que não dá para deduzir: para que serve, qual setor usa, quem cuida, se vai ler ou gravar no D365 (ou em outro sistema de origem) e se mexe em dado que não se refaz (financeiro, fiscal, cadastro). Uma pergunta por vez. As três últimas decidem o fluxo de branch (critério em `fusopar-base-projeto`, `references/fluxo.md`).

## Roteiro

1. **Já existe algo parecido?** Use `fusopar-mapa-projetos`: projetos com a mesma finalidade, setor ou fonte de dados. Se existir, mostre à pessoa antes de seguir. No mesmo passo, escolha **porta (prod e dev) e prefixo nginx livres** e confira na VM só com leitura antes de reservar.
2. **CLAUDE.md inicial.** Siga o esqueleto da `fusopar-base-projeto` (`references/claude-md.md`): comandos exatos, DEV × PROD, fluxo escolhido pelo critério e o motivo, sempre / perguntar / nunca. Curto: só o que não se descobre lendo o código. É a primeira coisa escrita; o primeiro commit só acontece no passo 9, depois da preparação do repositório.
3. **Escrita no D365 pelo Claude.** Pergunte se este projeto bloqueia. Se sim, use o bloco de `permissions.deny` de `fusopar-d365` no `.claude/settings.json`. O padrão do time é não bloquear; a decisão é do projeto. Registre a decisão no CLAUDE.md.
4. **Base que prova que funciona.** `fusopar-base-projeto` no modo montar: os pilares de dia zero (testes isolados, dublês do D365/Entra, modo local, travas, migrations, lockfile, versão no ar, CI), cada um provado.
5. **Login.** `fusopar-login` (tela padrão e, em Next.js sem login, o Entra ID).
6. **Quem acessa o quê.** `fusopar-cadastro-acesso`.
7. **Interface.** `fusopar-design-system`.
8. **Integração com o ERP** (só se ler ou gravar no D365 ou na réplica). `fusopar-d365`: antes de escrever cliente novo, veja quem já resolveu.
9. **Repositório.** `preparing-git-repositories` antes do primeiro commit e push.
10. **Deploy.** `fusopar-deploy-setup` (CI, publicação na VM, janela, rollback). Os pilares "antes de produção" da `fusopar-base-projeto` são o checklist de saída.

Pule o passo que não se aplica e diga por quê. Não pule a pergunta do passo 3.

## Regras

- Não copie para cá o conteúdo das outras skills: chame a skill.
- Desenvolvimento no computador da pessoa, não dentro da VM (ver `fusopar-dev-audit` e `fusopar-dev-migrate` para projetos que ainda estão lá).
- Nada em produção (merge na branch de produção, deploy, restart) sem pedido explícito da pessoa na conversa.
- Segredo nunca entra no repositório nem no chat: só nomes de variável e `.env.example`.
- Ao terminar, acrescente o projeto ao mapa (PR no `fusopar-ia`, skill `fusopar-mapa-projetos`).
