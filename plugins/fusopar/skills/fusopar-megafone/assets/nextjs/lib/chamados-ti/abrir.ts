// ADAPTAR: o cliente Prisma do projeto. Sem Prisma, troque as consultas
// abaixo pelo acesso ao banco que o projeto já usa (pg, Drizzle…).
import { prisma } from "@/lib/prisma";
import { enviarAoHelpdesk, integracaoLigada, type PedidoParaEnviar } from "./helpdesk";
import { enviarAoGithub, githubLigado } from "./github";
import { LIMITE_POR_HORA, type ChamadoTiValido, type TipoChamadoTi } from "./regras";

/** Depois de tantas tentativas o pedido para de ser reenviado sozinho (a TI olha a tabela). */
const MAXIMO_TENTATIVAS = 20;

const CAMPOS = {
  id: true,
  tipo: true,
  texto: true,
  pagina: true,
  nome: true,
  email: true,
  numeroHelpdesk: true,
  githubTentativas: true,
} as const;

type Linha = {
  id: number;
  tipo: string;
  texto: string;
  pagina: string | null;
  nome: string;
  email: string | null;
  numeroHelpdesk: string | null;
  githubTentativas: number;
};

const paraEnvio = (l: Linha): PedidoParaEnviar => ({
  id: l.id,
  tipo: l.tipo as TipoChamadoTi,
  texto: l.texto,
  pagina: l.pagina,
  nome: l.nome,
  email: l.email,
});

/** Quantos pedidos a pessoa abriu na última hora. */
export async function pedidosNaUltimaHora(usuarioOid: string, agora = new Date()): Promise<number> {
  return prisma.chamadoTi.count({
    where: { usuarioOid, createdAt: { gte: new Date(agora.getTime() - 60 * 60 * 1000) } },
  });
}

export const passouDoLimite = (quantos: number) => quantos >= LIMITE_POR_HORA;

/** Tenta mandar um pedido guardado ao Help-Desk e anota o resultado na linha. */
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

/** Tenta abrir a issue no GitHub e anota o resultado (campos github_* da linha). */
async function tentarGithub(linha: Linha) {
  const r = await enviarAoGithub({
    ...paraEnvio(linha),
    numeroHelpdesk: linha.numeroHelpdesk,
    reenvio: linha.githubTentativas > 0,
  });
  await prisma.chamadoTi.update({
    where: { id: linha.id },
    data: r.enviado
      ? { githubEnviadoEm: new Date(), githubIssue: r.issue, githubUltimoErro: null, githubTentativas: { increment: 1 } }
      : r.definitivo
        ? { githubUltimoErro: r.motivo, githubTentativas: MAXIMO_TENTATIVAS }
        : { githubUltimoErro: r.motivo, githubTentativas: { increment: 1 } },
  });
  return r;
}

/**
 * Guarda o pedido e tenta mandar na hora ao Help-Desk e ao GitHub, cada um
 * por si. O que não responder fica pendente e sai no próximo envio — para a
 * pessoa o pedido já está registrado de qualquer jeito.
 */
export async function abrirChamadoTi(
  pedido: ChamadoTiValido,
  quem: { usuarioOid: string; email: string | null; nome: string }
) {
  const linha = await prisma.chamadoTi.create({ data: { ...pedido, ...quem }, select: CAMPOS });

  const [helpdesk, github] = await Promise.all([
    integracaoLigada() ? tentarEnviar(linha) : null,
    githubLigado() ? tentarGithub(linha).catch(() => null) : null,
  ]);
  // Respondeu: aproveita para mandar o que tinha ficado para trás.
  if (helpdesk?.enviado) await reenviarPendentes(5).catch(() => undefined);
  if (github?.enviado) await reenviarPendentesGithub(5).catch(() => undefined);

  return {
    id: linha.id,
    enviado: Boolean(helpdesk?.enviado),
    numero: helpdesk?.enviado ? helpdesk.numero : null,
    issue: github?.enviado ? github.issue : null,
  };
}

/**
 * Reenvia pedidos pendentes ao Help-Desk, do mais antigo para o mais novo.
 * Pedido recusado de vez sai da fila e o próximo segue; falha de rede ou do
 * Help-Desk para tudo (tenta de novo no próximo envio).
 */
export async function reenviarPendentes(limite = 50) {
  if (!integracaoLigada()) return { enviados: 0, pendentes: await contarPendentes() };
  const pendentes = await prisma.chamadoTi.findMany({
    where: { enviadoEm: null, tentativas: { lt: MAXIMO_TENTATIVAS } },
    orderBy: { id: "asc" },
    take: limite,
    select: CAMPOS,
  });
  let enviados = 0;
  for (const linha of pendentes) {
    const r = await tentarEnviar(linha);
    if (r.enviado) enviados += 1;
    else if (!r.definitivo) break;
  }
  return { enviados, pendentes: await contarPendentes() };
}

/** O mesmo para o GitHub: pedidos sem issue, do mais antigo para o mais novo. */
export async function reenviarPendentesGithub(limite = 50) {
  const contar = () =>
    prisma.chamadoTi.count({ where: { githubEnviadoEm: null, githubTentativas: { lt: MAXIMO_TENTATIVAS } } });
  if (!githubLigado()) return { enviados: 0, pendentes: await contar() };
  const pendentes = await prisma.chamadoTi.findMany({
    where: { githubEnviadoEm: null, githubTentativas: { lt: MAXIMO_TENTATIVAS } },
    orderBy: { id: "asc" },
    take: limite,
    select: CAMPOS,
  });
  let enviados = 0;
  for (const linha of pendentes) {
    const r = await tentarGithub(linha);
    if (r.enviado) enviados += 1;
    else if (!r.definitivo) break;
  }
  return { enviados, pendentes: await contar() };
}

const contarPendentes = () =>
  prisma.chamadoTi.count({ where: { enviadoEm: null, tentativas: { lt: MAXIMO_TENTATIVAS } } });
