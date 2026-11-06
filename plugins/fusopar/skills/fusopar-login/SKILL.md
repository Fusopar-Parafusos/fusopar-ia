---
name: fusopar-login
description: Recria a tela de login do Portal RH Fusopar (foto de parafusos com logo, título e selos GPTW à esquerda; painel escuro com "Entrar com Microsoft" à direita) em qualquer projeto e, se o projeto Next.js ainda não tem autenticação, monta o login com Microsoft Entra ID (Auth.js). Use quando pedirem "crie a tela de login no padrão do Portal RH", "copie o login do site-rh", "faça um login igual ao da Fusopar", "login com a foto dos parafusos e os selos GPTW", ou ao criar/refazer a entrada de um sistema interno Fusopar.
---

# Tela de login Fusopar

Recria, com fidelidade de pixel, a tela de login do Portal RH (`src/app/login/` do site-rh): foto com a marca à esquerda, painel de entrada estreito à direita, sempre no tema escuro, SSO Microsoft como único caminho.

O desenho é fixo. O que muda de um sistema para outro são só os **textos** (eyebrow, nome do sistema, frase, aviso de acesso) e a **ligação com a autenticação**.

Duas partes:
- **Tela** (sempre): o visual, ligado ao login que o projeto já tem.
- **Login com Microsoft** (opcional): para projeto Next.js sem autenticação nenhuma, o mesmo esquema do Portal RH — Auth.js v5 + Entra ID, sessão em cookie, barreira em todas as páginas, "Sair" com troca de conta. Não existe cadastro: entram as contas corporativas do Entra ID da Fusopar.

## Arquivos da skill

- [references/anatomia.md](references/anatomia.md) — grade, medidas, tipografia, cores, degradês, selos, botão, animação e versão de celular. **Ler antes de mexer em qualquer estilo.**
- `assets/login.css` — o CSS da tela, com a responsividade (cinco faixas, de celular pequeno a desktop). Copiar como está.
- `assets/LoginPage.tsx` — modelo para Next.js (App Router) / React, com os pontos `TROCAR`.
- `assets/login.html` — modelo em HTML puro para projetos sem React.
- `assets/login-tokens.css` — tokens escuros e `@font-face`, só para projeto que não tem o design system Fusopar.
- `assets/BiLogo.tsx` — logotipo oficial (não redesenhar, não mudar cores).
- `assets/img/` — foto de fundo e os quatro selos GPTW 2025.
- `assets/fonts/` — Poppins e Carlito (woff2) com licenças OFL.
- [references/autenticacao-entra.md](references/autenticacao-entra.md) — parte opcional: fluxo, registro do aplicativo no Entra ID, variáveis, "Sair", armadilhas e verificação.
- `assets/auth/` — modelos da parte opcional: `auth.ts`, `route.ts`, `proxy.ts`, `base-path.ts`, `next-auth.d.ts`, `env.example`.

## Passo a passo

1. **Olhar o projeto antes**: framework e versão, onde ficam as rotas, se já há tela de login, como a autenticação é feita (Auth.js, MSAL, Supabase, backend próprio), se já existem os tokens Fusopar (`--canvas`, `--surface`, `--muted`), as fontes (`--font-poppins`, `--font-carlito`), o `BiLogo` e o Tailwind.
2. **Copiar os assets** para a pasta da rota de login (no Next: `app/login/assets/`): a foto, os selos, `login.css`. O `BiLogo` vai para onde o projeto guarda componentes, se ainda não existir.
3. **Montar a página** a partir de `LoginPage.tsx` (React/Next) ou `login.html` (demais), mantendo a mesma ordem de blocos e os mesmos nomes de classe.
4. **Ligar a autenticação** no `<form>` do botão.
   - Projeto **com** login: usar o que existe. Não trocar o provedor nem refazer o fluxo; se não é Microsoft, trocar só o rótulo e o ícone do botão.
   - Projeto **sem** login: seguir [references/autenticacao-entra.md](references/autenticacao-entra.md) e os modelos de `assets/auth/` (só Next.js). Antes, confirmar com o usuário. O registro do aplicativo no Entra ID e o segredo são com ele/TI: nunca inventar IDs, nunca escrever segredo em arquivo que vai para o Git.
   - Projeto sem login e **sem** Next.js: não improvisar; dizer ao usuário que a parte de autenticação desta skill é para Next.js e combinar o caminho (ex.: MSAL).
5. **Tokens e fontes**: se o projeto já tem o design system, nada a fazer. Se não, importar `login-tokens.css` e copiar `assets/fonts/`. Se as fontes forem registradas com outro nome de variável, ajustar `--font-poppins`/`--font-carlito`.
6. **Trocar os textos** marcados com `TROCAR` (perguntar ao usuário se não estiverem claros pelo projeto). Manter os selos e o rodapé.
7. **Verificar** (ver abaixo).

## Regras

- `<main className="login dark">`: a tela é **sempre escura**, mesmo com o tema claro ativo. Não criar versão clara.
- Não substituir o CSS próprio por utilitários Tailwind: os degradês em camadas e a grade que muda no celular ficam ilegíveis em classes inline. Os únicos utilitários são os do ícone `Lock` (`mt-px size-5 shrink-0`) — sem Tailwind, usar o CSS equivalente que está em `login.html`.
- Cores de token vêm de token; só ficam fixas as cores de marca de terceiro (botão e quadrados da Microsoft, laranja do logo) e os fios brancos translúcidos.
- Foto decorativa com `alt=""` (o nome da seção vem do `aria-label`); selos com `alt` repetindo o texto do selo.
- Next.js: este projeto usa uma versão nova em que `next/image` recebe `preload` (o antigo `priority`). Confira na documentação em `node_modules/next/dist/docs/` do projeto de destino e use o que a versão dele aceitar.
- Selos novos: arquivo em `assets/` e uma linha em `PREMIOS`, do mais recente para o mais antigo. Continua numa linha só.
- Manter `prefers-reduced-motion` e o foco visível do botão.
- `viewport-fit=cover` no `<meta name="viewport">` (Next.js: `viewportFit: "cover"` no export `viewport`), para os recuos de recorte de tela (notch) do CSS valerem.
- A responsividade é toda do `login.css` (cinco faixas, ver anatomia): não criar marcação separada para celular. As classes são as mesmas em todos os tamanhos.
- Trocou a foto? O enquadramento do celular e do tablet em pé depende da proporção dela e de onde ficam as peças (`aspect-ratio`, `width`/`left` da moldura e o `min-height` do tablet, explicados na anatomia). Refazer essas contas e conferir de novo nas faixas 2 e 3.

## Verificação

- Abrir a tela nas cinco faixas de [references/anatomia.md](references/anatomia.md#responsividade-cinco-faixas) — no mínimo 375×667, 390×844, 768×1024 (tablet em pé), 844×390 (celular deitado), 1180×820 (tablet deitado) e 1366×768 —, emulando toque nos aparelhos móveis. Conferir: nenhuma rolagem horizontal; os quatro selos numa linha; no celular, as peças da foto inteiras no alto e o "Entrar" num cartão centralizado; no tablet em pé, o título abaixo das peças (não por cima); no celular deitado, tudo cabe na altura.
- Ao capturar a tela (DevTools, Playwright), esperar ~1 s depois de carregar ou de trocar a emulação entre computador e celular (ela recarrega a página): antes disso a animação de entrada ainda está no meio e a captura sai com o título e o cartão apagados.
- Conferir que o logo aparece em branco + laranja, a foto centralizada (parafuso FUSOPAR e as demais peças inteiros, também no celular) e o título legível sobre o degradê.
- Navegar com Tab até o botão e ver o halo de foco; clicar e confirmar que o login real do projeto é chamado.
- Se fez a parte de login com Microsoft: rodar também a verificação do fim de [references/autenticacao-entra.md](references/autenticacao-entra.md).
- Rodar lint, typecheck e build do projeto.
