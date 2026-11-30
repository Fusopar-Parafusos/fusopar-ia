---
name: fusopar-megafone
description: "Botão de megafone do Portal RH em outro sistema Fusopar: \"reportar erro\" ou \"sugerir melhoria\" vira chamado (bug ou melhoria) no Help-Desk da TI em nome de quem está logado e issue no GitHub do sistema. Guarda antes de enviar e reenvia. Next.js pronto; outras pilhas portam."
---

# Fusopar Megafone

O megafone é o canal único para erros e sugestões de um sistema chegarem à TI sem a pessoa sair dele. Um ícone no cabeçalho abre a janela "Falar com a TI"; a pessoa escolhe **Reportar erro** ou **Sugerir melhoria**, escreve, e o pedido vira um chamado no Help-Desk — **erro vira Bug** (`BUG-…`) e **sugestão vira Melhoria** (`MLH-…`) — **em nome dela** (pelo e-mail do login), com a tela de onde veio. O mesmo pedido também vira uma **issue no GitHub do repositório do sistema**, para o desenvolvimento acompanhar sem ler chamado por chamado. Nasceu no Portal RH em 13/11/2026 (site-rh PR #187 e Help-Desk PR #7), testado de ponta a ponta com o Help-Desk DEV.

## Quando usar

- Pedirem "coloca o megafone", "botão de chamado", "botão para reportar erro / sugerir melhoria" ou "abrir chamado na TI de dentro do sistema" num sistema Fusopar.
- Sistema novo que vai ter usuário de fora da TI: ofereça o megafone (só ofereça).

Fica de fora: chamado de outra natureza (chamado comum, compra, desenvolvimento) e atendimento ao cliente. Isso é no próprio Help-Desk.

## Regras que não se negociam

- **Erro é Bug, sugestão é Melhoria.** Quem decide a natureza é a rota do Help-Desk, pelo `tipo` (`erro` → `bug`, `sugestao` → `melhoria`); o sistema manda `natureza` só por clareza. O tipo também vai no título e na descrição. No Help-Desk o Bug tem as etapas Novo → Em correção → Em validação → Resolvido; a Melhoria, Novo → Fila → Desenvolvimento → Testes → Liberado produção → Resolvido.
- **Em nome da pessoa logada**, pelo e-mail. Sem e-mail no login, use o do cadastro do sistema; sem nenhum, recuse com mensagem clara. Nunca abra em nome de uma conta genérica.
- **Guarda antes de enviar.** O pedido vai para a tabela `chamados_ti` primeiro; Help-Desk fora do ar não perde pedido. O reenvio usa `id_origem` e nunca duplica chamado.
- **Issue no GitHub, independente do Help-Desk.** Um envio pode falhar e o outro seguir; cada um tem a sua fila. Etiquetas `megafone` + `bug`/`enhancement`, nome e e-mail de quem abriu no corpo (por isso só em repositório **privado**), menções `@` desarmadas. Detalhes em [references/github.md](references/github.md).
- **Texto puro** para o Help-Desk, sem HTML. A tela de origem só como caminho interno (`/...`), nunca um link de fora.
- **Uma chave por sistema** no Help-Desk e **um token fine-grained por repositório** no GitHub (só Issues read/write), guardados só no `.env` da VM. Nunca em código, commit, PR ou chat. Não leia nem copie valores de `.env`.
- **O Help-Desk é de outra pessoa** (a Ana): mudança lá é PR na branch `dev`, combinado com ela. O DEV do Help-Desk grava no banco do PROD; teste de envio abre chamado de verdade, então avise antes.
- O **CLAUDE.md do projeto** vence esta skill.

## Passo a passo

### 1. O Help-Desk aceita este sistema?

Leia [references/helpdesk.md](references/helpdesk.md). Se a rota ainda só conhece a chave do Portal RH, o ajuste "uma chave por sistema" vem primeiro, num PR no Help-Desk. Enquanto isso o megafone pode ser montado e testado **desligado** (sem as variáveis, o pedido só fica guardado).

Defina com o usuário o **repositório do GitHub** que recebe as issues (o do próprio sistema, privado), o **nome do sistema** (aparece no título do chamado) e o **prefixo do `id_origem`** (curto, minúsculo, único; `portal-rh` já é do Portal RH).

### 2. Montar no sistema

**Next.js (App Router) + Prisma** — copie de [assets/nextjs/](assets/nextjs/):

| Arquivo da skill | Vai para | Adaptar |
|---|---|---|
| `lib/chamados-ti/regras.ts` | `src/lib/chamados-ti/` | `SISTEMA.nome` e `SISTEMA.idOrigem` |
| `lib/chamados-ti/helpdesk.ts` | `src/lib/chamados-ti/` | nada |
| `lib/chamados-ti/github.ts` + `github.test.ts` | `src/lib/chamados-ti/` | nada |
| `lib/chamados-ti/abrir.ts` | `src/lib/chamados-ti/` | o `import { prisma }` (ou troque as consultas pelo acesso ao banco do projeto) |
| `lib/chamados-ti/regras.test.ts` | `src/lib/chamados-ti/` | nada (Vitest) |
| `components/chamado-ti-actions.ts` | junto do cabeçalho | `auth()` do projeto; e-mail do cadastro se o login vier sem; auditoria, se houver |
| `components/botao-chamado-ti.tsx` + `.css` | junto do cabeçalho | `className` dos ícones do cabeçalho; `avisar` com o toast do projeto |
| `migration.sql` | migrations do projeto | schema do projeto, se houver |
| `modelo.prisma` | `schema.prisma` | `@@schema`, se houver |

Depois: `<BotaoChamadoTi />` no cabeçalho, ao lado dos outros ícones; no `.env.example`, `HELPDESK_INTEGRACAO_URL=`, `HELPDESK_INTEGRACAO_CHAVE=`, `GITHUB_ISSUES_REPO=<dono/repositorio>` e `GITHUB_ISSUES_TOKEN=` (as chaves **vazias**); se o sistema tem tour ou ajuda, um passo "Falar com a TI" apontando para `data-tour="megafone"`.

A janela é **igual à do Portal RH**: mesmas medidas (conferidas lado a lado em 25/11/2026 nos temas Claro e Escuro), mesmos textos, fecha por Esc, X, Cancelar ou clique no fundo, e depois de enviar fecha e mostra um aviso no canto da tela (4 s, com a barra que esvazia). Não troque a janela pela do projeto: o megafone deve ser o mesmo em todos os sistemas.

O aviso: se o projeto usa sonner (como o Portal RH), passe `avisar={(titulo, descricao) => toast.success(titulo, { description: descricao })}`; sem `avisar`, o componente mostra o aviso próprio, no mesmo desenho.

O componente usa `lucide-react` e os tokens da `fusopar-design-system` (`--card`, `--line`, `--err`, `--fonte-titulo`…). Projeto sem esses tokens: monte primeiro a base da `fusopar-design-system`.

**Outra pilha** (Python, Express, página com backend próprio): porte o comportamento por [references/outras-pilhas.md](references/outras-pilhas.md) e transforme os casos de `regras.test.ts` em testes da linguagem do projeto.

### 3. Provar que funciona

1. Testes: `regras.test.ts` e `github.test.ts` (ou o porte) passando.
2. Sistema rodando **sem** as variáveis: abrir o megafone, mandar um erro e uma sugestão; a janela diz "Pedido registrado para a TI." e a linha aparece em `chamados_ti` com `enviado_em` e `github_enviado_em` nulos. Conferir nos três temas e em 390 px de largura.
3. Com a chave do sistema configurada **no DEV** (por quem cuida da VM; avisar a TI que vai chegar um chamado de teste, porque o banco do Help-Desk é o do PROD): mandar um pedido; mande um erro e uma sugestão; a janela mostra "Chamado BUG-… aberto na TI." e "Chamado MLH-… aberto na TI.", a linha ganha `enviado_em` e `numero_helpdesk`, e as pendentes do passo 2 saem junto. Combinar com a TI o fechamento do chamado de teste.
4. GitHub: com o token no `.env` do DEV, o pedido seguinte abre a issue (etiquetas `megafone` + `bug`/`enhancement`, nome e e-mail no corpo), a linha ganha `github_issue`, e os pedidos do passo 2 sobem junto. Feche as issues de teste.
5. Recusa: um 400 do Help-Desk tira o pedido da fila (`tentativas` = 20, `ultimo_erro` preenchido) e não trava os seguintes.

### 4. Publicar

Branch e PR no projeto. Deploy no ambiente de desenvolvimento primeiro e, depois do teste do usuário, em produção dentro da janela (`fusopar-deploy-setup`). Migration aplicada só com o "sim" do usuário. A chave de produção só entra no `.env` da VM de produção depois que o Help-Desk de produção tiver o sistema na lista. O token do GitHub pode ser o mesmo no DEV e na produção (é do repositório), mas as issues de teste do DEV caem no mesmo repositório.

## Lições do Portal RH

- **E-mail do cadastro quando o login não traz** (login de dev, sessão antiga): sem e-mail o pedido sai e o Help-Desk recusa.
- **Recusa 400/422 sai da fila.** Antes, o reenvio parava nele e os pendentes de trás nunca saíam.
- **Rede ou 5xx para a fila**, não pula: se o Help-Desk está fora, não adianta martelar os outros.
- **Limite de 5 por hora por pessoa** barra clique repetido sem atrapalhar uso normal.
- Pendentes saem quando **um envio dá certo**; não há rotina agendada. Se o sistema tiver pouco uso e a fila precisar sair sozinha, chame `reenviarPendentes()` de um timer que o projeto já tenha, não crie um só para isso.
