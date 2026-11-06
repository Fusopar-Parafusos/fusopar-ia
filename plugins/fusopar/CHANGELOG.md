# Changelog do plugin fusopar

## 0.2.1

- Descrições das 11 skills encurtadas (de 5.342 para 2.180 caracteres no total), em português, mantendo os gatilhos principais. A descrição entra no contexto de toda sessão de quem instalou o plugin; um teste limita cada uma a 300 caracteres. O corpo das skills não mudou. As 8 migradas de `P:` mudaram só no frontmatter (`ORIGEM.sha256` regenerado).

## 0.2.0

- Skill `fusopar-d365`: o que já se sabe do D365 F&O deste ambiente (autenticação, limites do OData, entidades, gravação, réplica `fusopar_bi`, ambientes) e quem é a referência de cada capacidade. Pontos sem confirmação em `references/em-aberto.md`.
- Skill `fusopar-mapa-projetos`: retrato de 06/11/2026 dos 18 projetos da VM (finalidade, repositório, porta, prefixo, banco, fontes, autores).
- Skill `fusopar-novo-projeto`: roteiro de projeto novo que chama as outras skills na ordem.
- Hook de início de sessão: lembrete curto só em repositório `suportefusopar/`; sem CLAUDE.md, sugere oferecer `fusopar-novo-projeto`.

## 0.1.0

- 8 skills migradas de `P:\TI\IA\skills` sem mudança (prova: `skills/ORIGEM.sha256`): fusopar-cadastro-acesso, fusopar-code-review, fusopar-deploy-setup, fusopar-design-system, fusopar-dev-audit, fusopar-dev-migrate, fusopar-login, preparing-git-repositories.
