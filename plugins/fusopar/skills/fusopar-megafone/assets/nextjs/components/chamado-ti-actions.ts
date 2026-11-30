"use server";

// ADAPTAR: o auth() do projeto. Com o login da skill fusopar-login (Auth.js +
// Entra ID) a sessão já traz nome, e-mail e oid.
import { auth } from "@/auth";
import { abrirChamadoTi, passouDoLimite, pedidosNaUltimaHora } from "@/lib/chamados-ti/abrir";
import { LIMITE_POR_HORA, lerChamadoTi, type EntradaChamadoTi } from "@/lib/chamados-ti/regras";

export type RespostaChamadoTi =
  | { ok: true; numero: string | null; enviado: boolean; issue: number | null }
  | { ok: false; erro: string };

/**
 * Botão de megafone: qualquer pessoa logada manda um erro ou uma sugestão
 * para a TI. Vira chamado (bug ou melhoria) no Help-Desk, em nome dela (ver
 * lib/chamados-ti/helpdesk.ts), e issue no GitHub do sistema
 * (lib/chamados-ti/github.ts).
 */
export async function enviarChamadoTi(entrada: EntradaChamadoTi): Promise<RespostaChamadoTi> {
  const session = await auth();
  const oid = session?.user?.oid;
  if (!oid) return { ok: false, erro: "Sua sessão expirou. Entre de novo no sistema." };

  const lido = lerChamadoTi(entrada);
  if ("erro" in lido) return { ok: false, erro: lido.erro };

  if (passouDoLimite(await pedidosNaUltimaHora(oid))) {
    return {
      ok: false,
      erro: `Você já mandou ${LIMITE_POR_HORA} pedidos na última hora. Tente de novo mais tarde.`,
    };
  }

  // O Help-Desk precisa do e-mail para abrir o chamado em nome da pessoa.
  // ADAPTAR: se o login às vezes vem sem e-mail (login de dev, sessão
  // antiga), complete com o do cadastro do projeto antes de recusar.
  const email = session.user?.email?.trim().toLowerCase() || null;
  const nome = session.user?.name?.trim() || email || "Usuário do sistema";
  if (!email) {
    return { ok: false, erro: "Sua conta não tem e-mail cadastrado; a TI não teria como responder." };
  }

  const r = await abrirChamadoTi(lido.ok, { usuarioOid: oid, email, nome });

  // ADAPTAR: se o projeto tem trilha de auditoria, registre aqui
  // ("chamado_ti.aberto", com tipo, tela, enviado, número e issue).

  return { ok: true, numero: r.numero, enviado: r.enviado, issue: r.issue };
}
