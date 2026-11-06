# Login com Microsoft (Entra ID) — parte opcional

Como o Portal RH faz o login com a conta corporativa Microsoft, para recriar num projeto Next.js que **ainda não tem autenticação**. Se o projeto já tem login (MSAL, Auth.js, backend próprio), não use esta parte: ligue o botão no que existe.

Base: `src/auth.ts`, `src/app/auth/entra/[...nextauth]/route.ts`, `src/proxy.ts`, `src/lib/base-path.ts` e `src/types/next-auth.d.ts` do site-rh, com Next 16 e `next-auth@5` (beta).

## O que não existe: cadastro

Não há tela de cadastro nem senha própria. As contas são as do Entra ID da Fusopar, criadas pela TI. Quem não tem conta na Fusopar não entra, porque o `issuer` aponta para o tenant da empresa. O que cada pessoa pode fazer **dentro** do sistema (papéis, permissões) é regra de cada sistema e fica fora desta skill.

## Fluxo

1. Pessoa sem sessão abre qualquer página → o `proxy.ts` manda para `/login`.
2. "Entrar com Microsoft" chama a server action `signIn("entra", { redirectTo })`.
3. O Auth.js manda para `login.microsoftonline.com`; a pessoa entra (ou já está logada no Windows/Office e passa direto).
4. A Microsoft volta para `<origem><BASE_PATH>/auth/entra/callback/entra`; o Auth.js grava a sessão num cookie JWT (`session.user` com nome, e-mail e `oid`).
5. Com sessão, o `proxy.ts` deixa passar e manda `/login` para `/`.

## Arquivos (em `assets/auth/`)

| Modelo | Destino no projeto |
|---|---|
| `auth.ts` | `src/auth.ts` |
| `route.ts` | `src/app/auth/entra/[...nextauth]/route.ts` |
| `proxy.ts` | `src/proxy.ts` (Next 16+). Antes do 16: `src/middleware.ts`, exportando `middleware` |
| `base-path.ts` | `src/lib/base-path.ts` |
| `next-auth.d.ts` | `src/types/next-auth.d.ts` |
| `env.example` | acrescentar ao `.env.example`; valores reais só no `.env` |

Instalar: `npm install next-auth@beta`. Se o projeto tem `basePath` no `next.config.ts`, usar `BASE_PATH` nele.

## Registro do aplicativo no Entra ID (feito pela TI / admin do Azure)

1. Portal Azure → Microsoft Entra ID → Registros de aplicativo → Novo registro.
2. Tipo de conta: **só este diretório** (tenant único da Fusopar).
3. Redirect URI, plataforma **Web**, um por ambiente:
   - `http://localhost:3000<BASE_PATH>/auth/entra/callback/entra` (desenvolvimento)
   - `https://intelligence.fusopar.com.br<BASE_PATH>/auth/entra/callback/entra` (produção)
4. Certificados e segredos → novo segredo do cliente → copiar o **valor** (só aparece uma vez) para `AUTH_MICROSOFT_ENTRA_ID_SECRET`. O segredo vence: anotar a data.
5. Visão geral → "ID do aplicativo (cliente)" → `AUTH_MICROSOFT_ENTRA_ID_ID`; "ID do diretório (locatário)" → dentro de `AUTH_MICROSOFT_ENTRA_ID_ISSUER`.

O Portal RH usa o mesmo App Registration de outros sites internos (cada um com seu Redirect URI). Perguntar à TI se é para reaproveitar um registro ou criar outro. **Não** criar nada no Azure por conta própria: isso é com o usuário/TI.

## Página de login (a ligação com o botão)

Em `LoginPage.tsx`, trocar o `entrar()` vazio pela chamada real e tratar o `?trocar=1`:

```tsx
import { signIn } from "@/auth";
import { BASE_PATH } from "@/lib/base-path";

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ trocar?: string }>;
}) {
  // Depois de "Sair", pede à Microsoft a tela de escolher conta. Sem isso o
  // Entra reaproveita a sessão do navegador e devolve a MESMA conta em silêncio.
  const { trocar } = await searchParams;
  const parametrosEntra = trocar ? { prompt: "select_account" } : undefined;
  // ...
  <form
    action={async () => {
      "use server";
      await signIn("entra", { redirectTo: `${BASE_PATH}/` }, parametrosEntra);
    }}
  >
```

## Sair

O botão "Sair" (cabeçalho, menu do usuário) volta para o login pedindo a escolha de conta:

```tsx
import { signOut } from "@/auth";

<form
  action={async () => {
    "use server";
    await signOut({ redirectTo: `${BASE_PATH}/login?trocar=1` });
  }}
>
  <button type="submit">Sair</button>
</form>
```

## Quem está logado

Em server component ou server action: `const session = await auth();` → `session?.user?.name`, `.email`, `.oid`. Use o `oid` (id fixo no Entra) para ligar a pessoa a dados do sistema, não o e-mail, que pode mudar.

## Armadilhas que o Portal RH já encontrou

- **Redirect URI diferente** do cadastrado (falta o prefixo, `http` em vez de `https`, barra a mais) → erro `AADSTS50011` da Microsoft. O URI é exatamente `<AUTH_URL><BASE_PATH>/auth/entra/callback/entra`.
- **`AUTH_URL` com caminho** → aviso `env-url-basepath-mismatch` e callback errado. Só a origem; o prefixo vem do `BASE_PATH`.
- **Prefixo sumindo no callback**: o Next tira o `basePath` antes do route handler — por isso o `withBasePath` em `route.ts`.
- **Dois sites no mesmo domínio** (ex.: produção e dev em `/portalrh` e `/portalrh-dev`) usam o mesmo nome de cookie e derrubam a sessão um do outro. O Portal RH dá nomes próprios aos cookies no dev (`cookies` do NextAuth, ver `cookiesDoAuth` em `src/lib/ambiente.ts`).
- **`<a href="/...">` cru** perde o prefixo e cai em outro site do domínio, que mostra a tela de login dele — parece que deslogou. Use `next/link` ou prefixe com `BASE_PATH`.
- **SSO não volta para localhost** se o Redirect URI de dev não está cadastrado. O Portal RH tem um login de desenvolvimento (`src/lib/dev-login.ts`, só fora de produção); recriar só se o usuário pedir.
- `AUTH_SECRET` diferente entre ambientes e **nunca** commitado; `.env` no `.gitignore`.

## Verificação

- Sem sessão, abrir `/` → vai para `/login`.
- Entrar com uma conta Fusopar → volta para `/` com o nome da pessoa disponível em `auth()`.
- Conta de fora do tenant → a Microsoft recusa.
- "Sair" → volta ao login; entrar de novo mostra a escolha de conta.
- Com sessão, abrir `/login` → vai para `/`.
