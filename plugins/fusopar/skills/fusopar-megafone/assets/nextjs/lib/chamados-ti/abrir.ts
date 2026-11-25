// ADAPTAR: o cliente Prisma do projeto. Sem Prisma, troque as 5 consultas
// abaixo pelo acesso ao banco que o projeto já usa (pg, Drizzle…).
import { prisma } from "@/lib/prisma";
import { enviarAoHelpdesk, integracaoLigada, type PedidoParaEnviar } from "./helpdesk";
import { LIMITE_POR_HORA, type ChamadoTiValido, type TipoChamadoTi } from "./regras";

/** Depois de tantas tentativas o pedido para de ser reenviado sozinho (a TI olha a tabela). */
const MAXIMO_TENTATIVAS = 20;

type Linha = { id: number; tipo: string; texto: string; pagina: string | null; nome: string; email: string | null };

const paraEnvio = (l: Linha): PedidoParaEnviar => ({ ...l, tipo: l.tipo as TipoChamadoTi });

/** Quantos pedidos a pessoa abriu na última hora. */
export async function pedidosNaUltimaHora(usuarioOid: string, agora = new Date()): Promise<number> {
  return prisma.chamadoTi.count({
    where: { usuarioOid, createdAt: { gte: new Date(agora.getTime() - 60 * 60 * 1000) } },
  });
}

export const passouDoLimite = (quantos: number) => quantos >= LIMITE_POR_HORA;

/** Tenta mandar um pedido guardado e anota o resultado na linha. */
async function tentarEnviar(linha: Linha) {
  const r = await enviarAoHelpdesk(paraEnvio(linha));
  await prisma.chamadoTi.update({
    where: { id: linha.id },
    data: r.enviado
      ? { enviadoEm: new Date(), numeroHelpdesk: r.numero, ultimoErro: null, tentativas: { increment: 1 } }
      : r.definitivo
        ? // Recusado pelo Help-Desk: sai da fila (a TI vê na tabela chamados_ti).
          { ultimoErro: r.motivo, tentativas: MAXIMO_TENTATIVAS }
        : { ultimoErro: r.motivo, tentativas: { increment: 1 } },
  });
  return r;
}

/**
 * Guarda o pedido e tenta mandar na hora. Se o Help-Desk não responder, o
 * pedido fica pendente e sai no próximo reenvio — para a pessoa ele já está
 * registrado de qualquer jeito.
 */
export async function abrirChamadoTi(
  pedido: ChamadoTiValido,
  quem: { usuarioOid: string; email: string | null; nome: string }
) {
  const linha = await prisma.chamadoTi.create({
    data: { ...pedido, ...quem },
    select: { id: true, tipo: true, texto: true, pagina: true, nome: true, email: true },
  });
  if (!integracaoLigada()) return { id: linha.id, enviado: false as const, numero: null };

  const r = await tentarEnviar(linha);
  // Help-Desk respondeu: aproveita para mandar o que tinha ficado para trás.
  if (r.enviado) await reenviarPendentes(5).catch(() => undefined);
  return { id: linha.id, enviado: r.enviado, numero: r.enviado ? r.numero : null };
}

/**
 * Reenvia pedidos pendentes, do mais antigo para o mais novo. Pedido recusado
 * de vez sai da fila e o próximo segue; falha de rede ou do Help-Desk para
 * tudo (tenta de novo no próximo envio).
 */
export async function reenviarPendentes(limite = 50) {
  if (!integracaoLigada()) return { enviados: 0, pendentes: await contarPendentes() };
  const pendentes = await prisma.chamadoTi.findMany({
    where: { enviadoEm: null, tentativas: { lt: MAXIMO_TENTATIVAS } },
    orderBy: { id: "asc" },
    take: limite,
    select: { id: true, tipo: true, texto: true, pagina: true, nome: true, email: true },
  });
  let enviados = 0;
  for (const linha of pendentes) {
    const r = await tentarEnviar(linha);
    if (r.enviado) enviados += 1;
    else if (!r.definitivo) break;
  }
  return { enviados, pendentes: await contarPendentes() };
}

const contarPendentes = () =>
  prisma.chamadoTi.count({ where: { enviadoEm: null, tentativas: { lt: MAXIMO_TENTATIVAS } } });
