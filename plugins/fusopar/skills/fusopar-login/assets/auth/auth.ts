/*
 * Modelo do login com Microsoft Entra ID (Auth.js / NextAuth v5), tirado de
 * src/auth.ts do Portal RH sem o que é só do RH (vínculo com o cadastro de
 * funcionário e papéis). Vai em src/auth.ts do projeto.
 *
 * Só para projeto que ainda NÃO tem autenticação. Se já tem, não use.
 */
import NextAuth from "next-auth";
import MicrosoftEntraID from "next-auth/providers/microsoft-entra-id";
import { BASE_PATH } from "@/lib/base-path";

export const { handlers, auth, signIn, signOut } = NextAuth({
  // Caminho público das rotas do Auth.js. Tem que bater com a pasta do route
  // handler (app/auth/entra/[...nextauth]/route.ts) e com o Redirect URI
  // cadastrado no Entra: <origem><BASE_PATH>/auth/entra/callback/entra
  basePath: `${BASE_PATH}/auth/entra`,
  providers: [
    MicrosoftEntraID({
      id: "entra",
      clientId: process.env.AUTH_MICROSOFT_ENTRA_ID_ID,
      clientSecret: process.env.AUTH_MICROSOFT_ENTRA_ID_SECRET,
      // Com o tenant da Fusopar no issuer, só contas da Fusopar entram.
      issuer: process.env.AUTH_MICROSOFT_ENTRA_ID_ISSUER,
    }),
  ],
  // JWT no cookie: não precisa de tabela de sessão no banco.
  session: { strategy: "jwt" },
  pages: {
    signIn: `${BASE_PATH}/login`,
  },
  callbacks: {
    async jwt({ token, profile }) {
      // `oid` é o id fixo da pessoa no Entra (o e-mail pode mudar). `profile`
      // só vem no login inicial; nas renovações o token já tem o oid.
      const oid = (profile as { oid?: string } | undefined)?.oid;
      if (oid) token.oid = oid;
      return token;
    },
    async session({ session, token }) {
      if (session.user) session.user.oid = token.oid;
      return session;
    },
  },
});
