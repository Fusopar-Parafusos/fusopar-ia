# Changelog do plugin fusopar

## 0.7.1

- `fusopar-design-system`: tema Claro com mais contraste (aprovado pelo Lucas no devoluções, 18/12/2026). `--g` #4A5866, `--g-off` #5F6B79, `--g-on-fill` #46535F, `--bg` #ECEFF4, `--line` #D3D9E1, `--field` #8592A3, `--tint` #DBE6F4, `--row-line` #E3E7ED. Sobre card branco: texto secundário 7,3:1 (era 4,95), apagado 5,4:1, borda de campo ~3,2:1 (era 1,31). Escuro e Fusopar sem mudança.

## 0.7.0

- Skill `fusopar-seguranca-web`: o padrão de segurança web aplicado em dez/2026 no Help Desk, no BI, no Consultor, nos subdomínios e no n8n, depois de duas análises externas. Roteiro em quatro passos: diagnóstico só leitura, aplicação no projeto (branch, DEV antes), comandos do nginx da VM para a pessoa rodar (backup, mudança, `grep` que conta, `nginx -t` e reload, como desfazer) e conferência de fora. Checklist com o porquê e a prova de cada item (HTTPS e HSTS, versão escondida, cabeçalhos, CSP sem script inline e sem imagem de fora, CSP só relatório no DEV, 404 real, cookie `HttpOnly`, CSRF por `Sec-Fetch-Site`, token fora da URL, CORS fechado, robots e security.txt, ferramenta de terceiro só na rede interna/VPN com webhooks abertos). Receitas por pilha (Next.js com nonce, Express, IIS estático, FastAPI atrás do IIS, ferramenta de terceiro), as armadilhas que aconteceram (`add_header` que não herda, `sed` que desfaz o link de `sites-enabled`, inclusão em dobro, teste de bloqueio feito de dentro da rede, `ExecuteURL` do IIS respondendo 200) e modelos de nginx. Traz `scripts/verificar-cabecalhos.ps1` (PowerShell 5.1 + curl do Windows), com antes/depois e detecção de rede interna. Sem endereço interno: o da VM vem do `ops/nginx` do projeto ou da `fusopar-mapa-projetos`.
- Lembrete de início de sessão cita a `fusopar-seguranca-web`.

## 0.6.0

- Skill `fusopar-xpp`: desenvolvimento X++ no Visual Studio, tirada do serviço `FPZoneTransfer` da transferência por zona. Cobre o serviço customizado chamado pela API (contratos, AxService, grupo, privilégio, role), o padrão da consultoria (inglês, `protected`, labels `FP`, modelo FUSOPAR), a VM de desenvolvimento e suas armadilhas, a classe de teste com várias linhas e repetição de referência, o check-in no TFVC (o que vai para Exclude, nunca Undo) e o caminho DEV → TST → BNT → release do FUSXP. Traz o bug do `JournalTransData` criado dentro do laço, que repetia o `LineNum` com 2 ou mais linhas (04/12/2026).

## 0.5.3

- `fusopar-megafone`: o pedido também vira **issue no GitHub do repositório do sistema**, como no Portal RH desde 25/11/2026 (site-rh PR #254). Envio independente do Help-Desk, com fila e colunas próprias (`github_*`, em `ALTER ... IF NOT EXISTS` para quem já tinha a tabela), etiquetas `megafone` + `bug`/`enhancement`, nome e e-mail de quem abriu no corpo, menções `@` desarmadas e reenvio sem issue repetida (marca `megafone:<prefixo>-<id>`). Variáveis `GITHUB_ISSUES_REPO` e `GITHUB_ISSUES_TOKEN` (fine-grained, só Issues read/write); sem elas fica desligado. Novos `github.ts`, `github.test.ts` e `references/github.md`; `abrir.ts`, a server action, a migration, o modelo e o roteiro de outras pilhas atualizados.

## 0.5.2

- `fusopar-megafone`: o Help-Desk ganhou a natureza **Bug** (25/11/2026; etapas Novo, Em correção, Em validação, Resolvido). "Reportar erro" passa a virar chamado de Bug (`BUG-…`) e "Sugerir melhoria" continua Melhoria (`MLH-…`). Quem decide é a rota do Help-Desk, pelo `tipo`; o cliente Next.js manda `natureza` coerente, os testes cobrem os dois casos, e `references/helpdesk.md` diz como conferir se a rota da `main` do Help-Desk já faz isso.

## 0.5.1

- `fusopar-megafone`: a janela fica igual à do Portal RH, medida e comparada lado a lado nos temas Claro e Escuro (560 px, cabeçalho, cartões, caixa de texto e rodapé com as mesmas medidas e cores). Depois de enviar, a janela fecha e um aviso aparece no canto da tela, como no Portal RH (prop `avisar` para usar o toast do projeto; sem ela, aviso próprio no desenho do sonner). Sai a confirmação de descarte, que o Portal RH não tem. Ícone com o mesmo pulinho e a mesma entrada e saída da janela.

## 0.5.0

- Skill `fusopar-megafone`: o botão de megafone do Portal RH para os outros sistemas. "Reportar erro" ou "sugerir melhoria" vira chamado de melhoria no Help-Desk da TI em nome de quem está logado, com a tela de origem. Guarda o pedido antes de enviar, reenvia sem duplicar (`id_origem`), recusa 400/422 sai da fila e limite de 5 por hora por pessoa. Código pronto para Next.js + Prisma (regras, cliente do Help-Desk, server action, janela com `<dialog>` nos tokens da `fusopar-design-system`, migration e testes Vitest) e roteiro para portar a outra pilha. Documenta a rota `POST /api/integracao/chamados` do Help-Desk e o ajuste combinado em 13/11/2026 e ainda não feito: uma chave por sistema.

## 0.4.0

- Skill `fusopar-base-projeto`: os 13 pilares que deixam a IA provar o próprio trabalho num projeto Fusopar (CLAUDE.md curto, travas no `.claude/settings.json`, testes que falham em conexão real, dublês do D365/Entra, modo local, trava de ambiente no boot, migrations, lockfile, versão no health, CI no PR e, antes de produção, deploy com rollback, systemd atrás do nginx e alerta de rotina parada). Modo montar para projeto novo e modo conferir (só leitura) para projeto existente, com ordem de risco fixa. Cada pilar traz o incidente ou a evidência que o justifica e o melhor exemplo da casa. Fluxo de branch por critério: com homologação quando grava no D365, é usado por mais de um setor ou mexe em dado que não se refaz; direto na `main` nos demais. Pilares tirados da comparação de 7 projetos locais, 31 repositórios da org, da VM e de referências externas (docs do Claude Code, estudo da ETH Zurich sobre arquivos de contexto, análise do GitHub de AGENTS.md).
- `fusopar-novo-projeto`: passo novo "Base que prova que funciona", CLAUDE.md pelo esqueleto da base, perguntas que decidem o fluxo, e oferta do modo conferir em repositório que já existe.
- Hook de início de sessão: reconhece também a org `Fusopar-Parafusos` (onde estão os repositórios ativos) e, em projeto com CLAUDE.md, oferece o modo conferir.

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
