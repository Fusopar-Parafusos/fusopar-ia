# fusopar-ia

Base comum da TI e do time de IA da Fusopar para o Claude Code: o plugin `fusopar`, com as skills e regras da casa. Cada projeto continua com o seu jeito; o plugin oferece o que já foi resolvido. **O CLAUDE.md de cada projeto sempre vence o plugin.**

Desenho: `docs/superpowers/specs/2026-11-06-plugin-fusopar-design.md`.

## Instalar

No Claude Code (CLI ou aba Code do app), com acesso ao GitHub `suportefusopar`:

```
/plugin install fusopar --marketplace suportefusopar/fusopar-ia
```

Em versões do Claude Code anteriores à 2.1.275, em dois passos:

```
/plugin marketplace add suportefusopar/fusopar-ia
/plugin install fusopar@fusopar
```

## Atualizar

```
/plugin marketplace update fusopar
```

A atualização automática em segundo plano de repositório privado depende de token no ambiente; o comando acima é o caminho garantido.

## Skills

| Skill | Para quê |
|---|---|
| `fusopar-cadastro-acesso` | Cadastro de usuários e controle de acesso por tela no padrão Fusopar |
| `fusopar-code-review` | Revisão de branch, PR, commit ou intervalo antes do merge (e retrospectiva) |
| `fusopar-deploy-setup` | CI/CD e deploy automático para a VM Linux, com janela, healthcheck e rollback |
| `fusopar-design-system` | Interface no padrão Fusopar (3 temas, menu lateral, tabela antes de card) |
| `fusopar-dev-audit` | Auditoria só leitura de um projeto na VM antes de levar o desenvolvimento para o Windows |
| `fusopar-dev-migrate` | Migração controlada do desenvolvimento da VM para o Windows, a partir da auditoria |
| `fusopar-login` | Tela de login do Portal RH em qualquer projeto (+ Entra ID em Next.js sem login) |
| `preparing-git-repositories` | Auditoria e preparação de um projeto antes do primeiro commit ou push |
| `fusopar-d365` | O que já se sabe do D365 F&O deste ambiente e qual projeto já resolveu cada coisa |
| `fusopar-mapa-projetos` | Mapa dos projetos da VM: o que existe, portas, prefixos, bancos, fontes, quem cuida |
| `fusopar-megafone` | Botão de megafone: reportar erro ou sugerir melhoria vira chamado no Help-Desk da TI |
| `fusopar-novo-projeto` | Roteiro de projeto novo, chamando as outras skills na ordem |
| `fusopar-seguranca-web` | Segurança web: cabeçalhos, CSP, 404 real, sessão, acesso só rede interna; aplica no projeto e gera os comandos do nginx da VM |
| `fusopar-xpp` | X++ no Visual Studio: serviço customizado, VM, check-in no TFVC e caminho DEV → TST → BNT → FUSXP |

## Lembrete no início da sessão

Em repositório `suportefusopar/`, o plugin entrega ao Claude (não aparece para você) um lembrete de até 7 linhas: o CLAUDE.md do projeto vence, quais skills existem, produção não se edita, segredo não se lê. Sem CLAUDE.md no repositório, ele pede ao Claude para **oferecer** a `fusopar-novo-projeto`. Fora de repositório Fusopar, não faz nada.

## De onde vieram

As 8 primeiras skills vieram de `P:\TI\IA\skills` em 06/11/2026, sem mudança: `plugins/fusopar/skills/ORIGEM.sha256` guarda o SHA-256 de cada arquivo e um teste confere. **A partir daqui, este repositório é a fonte.** A pasta `P:` fica intocada até o time decidir o que fazer com ela.

Projetos que têm cópia própria de alguma dessas skills em `.claude/skills/` podem removê-la depois de instalar o plugin; até lá, o Claude vê as duas.

**Pendência (Fase 3):** cópias de `fusopar-login` encontradas nas pastas da VM em 06/11/2026, em duas versões diferentes:

| Pasta na VM | Versão |
|---|---|
| `dashbord-Azure_Lake`, `engenharia_produto_dev`, `site_faturamento`, `painel_cipa` | 8902be7e |
| `site_rh`, `site_rh-dev`, `wt-portalrh-seguranca-dev` | 95dda2e2 |

As demais skills não apareceram copiadas nos projetos nesse levantamento.

## Contribuir

- Mudança só por PR, lido por um colega antes do merge. A conta do GitHub é compartilhada, então o GitHub não consegue exigir isso: é combinado.
- Mudou uma skill? No mesmo PR:
  1. suba a versão em `plugins/fusopar/.claude-plugin/plugin.json`;
  2. escreva o que mudou no `plugins/fusopar/CHANGELOG.md`;
  3. se for uma das 8 migradas de `P:`, regenere o manifesto: `python scripts/gerar_manifesto_origem.py plugins/fusopar/skills plugins/fusopar/skills/ORIGEM.sha256`.
- Nada de segredo, chave, senha ou e-mail pessoal. A CI faz uma varredura.

## Testes

```
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-ci.txt
.venv/Scripts/python.exe -m pytest -q tests
claude plugin validate .
```
