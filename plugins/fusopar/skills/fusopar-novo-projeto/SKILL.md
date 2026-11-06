---
name: fusopar-novo-projeto
description: Usar para começar um painel, site ou sistema interno novo da Fusopar, ou quando um repositório da Fusopar ainda não tem CLAUDE.md. Gatilhos "projeto novo", "painel novo para o setor X", "começar um sistema", "criar um site interno", "montar um projeto do zero", "esse repositório está vazio". Conduz o caminho na ordem certa e chama as outras skills Fusopar em cada passo (mapa, login, acesso, interface, D365, repositório, deploy), sem repetir o conteúdo delas.
---

# Projeto novo na Fusopar

Roteiro para sair do zero até um projeto que segue o jeito Fusopar. Esta skill **conduz**; o conteúdo de cada passo está na skill indicada. Cada skill tem suas próprias paradas (aprovação, gates): respeite-as, esta não as atropela.

## Antes de começar

Pergunte só o que não dá para deduzir: para que serve, qual setor usa, quem cuida, se vai ler ou gravar no D365. Uma pergunta por vez.

## Roteiro

1. **Já existe algo parecido?** Use `fusopar-mapa-projetos`: projetos com a mesma finalidade, setor ou fonte de dados. Se existir, mostre à pessoa antes de seguir. No mesmo passo, escolha **porta (prod e dev) e prefixo nginx livres** e confira na VM só com leitura antes de reservar.
2. **CLAUDE.md inicial.** Stack, comandos de teste e execução, regras que não se negociam, como verificar que funcionou. É a primeira coisa versionada do projeto.
3. **Escrita no D365 pelo Claude.** Pergunte se este projeto bloqueia. Se sim, use o bloco de `permissions.deny` de `fusopar-d365` no `.claude/settings.json`. O padrão do time é não bloquear; a decisão é do projeto.
4. **Login.** `fusopar-login` (tela padrão e, em Next.js sem login, o Entra ID).
5. **Quem acessa o quê.** `fusopar-cadastro-acesso`.
6. **Interface.** `fusopar-design-system`.
7. **Integração com o ERP** (só se ler ou gravar no D365 ou na réplica). `fusopar-d365`: antes de escrever cliente novo, veja quem já resolveu.
8. **Repositório.** `preparing-git-repositories` antes do primeiro commit e push.
9. **Deploy.** `fusopar-deploy-setup` (CI, publicação na VM, janela, rollback).

Pule o passo que não se aplica e diga por quê. Não pule a pergunta do passo 3.

## Regras

- Não copie para cá o conteúdo das outras skills: chame a skill.
- Desenvolvimento no computador da pessoa, não dentro da VM (ver `fusopar-dev-audit` e `fusopar-dev-migrate` para projetos que ainda estão lá).
- Nada em produção (merge na branch de produção, deploy, restart) sem pedido explícito da pessoa na conversa.
- Segredo nunca entra no repositório nem no chat: só nomes de variável e `.env.example`.
- Ao terminar, acrescente o projeto ao mapa (PR no `fusopar-ia`, skill `fusopar-mapa-projetos`).
