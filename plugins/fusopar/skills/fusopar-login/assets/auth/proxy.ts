/*
 * Barreira de login para todas as páginas. Vai em src/proxy.ts (Next 16+;
 * em versões antigas o arquivo se chama middleware.ts e exporta `middleware`).
 * Tirado de src/proxy.ts do Portal RH, sem o login de desenvolvimento.
 */
import { auth } from "@/auth";
import { BASE_PATH } from "@/lib/base-path";

export const proxy = auth((req) => {
  const { pathname, origin } = req.nextUrl;
  const path = pathname.startsWith(BASE_PATH) ? pathname.slice(BASE_PATH.length) || "/" : pathname;

  const isLoggedIn = !!req.auth;
  const isLoginPage = path === "/login";

  // Sem sessão: tudo leva para o login.
  if (!isLoggedIn && !isLoginPage) {
    return Response.redirect(new URL(`${BASE_PATH}/login`, origin));
  }

  // Já entrou: o login leva para a página inicial.
  if (isLoggedIn && isLoginPage) {
    return Response.redirect(new URL(`${BASE_PATH}/`, origin));
  }
});

// Fora da barreira: as rotas do próprio Auth.js (/auth), APIs e arquivos do Next.
export const config = {
  matcher: ["/", "/((?!api|auth|_next/static|_next/image|favicon.ico).*)"],
};
