# Changelog do plugin fusopar

## 0.3.1

- `fusopar-email`: o degradê do cabeçalho passa a ser uma imagem de fundo (`fundo-cabecalho.png`, `fundo-cabecalho-erro.png`), publicada na mesma pasta dos selos. Nos testes de 09/11/2026, o Outlook novo mostrou o `linear-gradient` numa rodada e o descartou em outra com o mesmo HTML. Sem `selosUrl`, continua o `linear-gradient`.

## 0.3.0

- Skill `fusopar-email`: modelo único de e-mail de aviso interno (relatório, aviso de evento, pedido de ação, erro técnico) a partir do "Vencimentos do varejo" do Painel de Cotações, com os selos GPTW 2025 no cabeçalho. Duas fontes com a mesma saída (Jinja para Python; JS para N8N, Node e Next.js), exemplos e roteiro para passar um e-mail antigo para o padrão com comparação antes × depois. Só e-mail para a equipe.
- A varredura de endereço interno das skills novas passa a olhar também `.html`, `.j2` e `.js`.

## 0.2.1

- Descrições das 11 skills encurtadas (de 5.342 para 2.180 caracteres no total), em português, mantendo os gatilhos principais. A descrição entra no contexto de toda sessão de quem instalou o plugin; um teste limita cada uma a 300 caracteres. O corpo das skills não mudou. As 8 migradas de `P:` mudaram só no frontmatter (`ORIGEM.sha256` regenerado).

## 0.2.0

- Skill `fusopar-d365`: o que já se sabe do D365 F&O deste ambiente (autenticação, limites do OData, entidades, gravação, réplica `fusopar_bi`, ambientes) e quem é a referência de cada capacidade. Pontos sem confirmação em `references/em-aberto.md`.
- Skill `fusopar-mapa-projetos`: retrato de 06/11/2026 dos 18 projetos da VM (finalidade, repositório, porta, prefixo, banco, fontes, autores).
- Skill `fusopar-novo-projeto`: roteiro de projeto novo que chama as outras skills na ordem.
- Hook de início de sessão: lembrete curto só em repositório `suportefusopar/`; sem CLAUDE.md, sugere oferecer `fusopar-novo-projeto`.

## 0.1.0

- 8 skills migradas de `P:\TI\IA\skills` sem mudança (prova: `skills/ORIGEM.sha256`): fusopar-cadastro-acesso, fusopar-code-review, fusopar-deploy-setup, fusopar-design-system, fusopar-dev-audit, fusopar-dev-migrate, fusopar-login, preparing-git-repositories.
