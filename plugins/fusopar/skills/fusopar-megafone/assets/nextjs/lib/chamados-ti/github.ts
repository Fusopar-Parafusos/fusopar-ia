import { ROTULO_TIPO_CHAMADO_TI, SISTEMA, tituloDoChamado, type TipoChamadoTi } from "./regras";
import type { PedidoParaEnviar } from "./helpdesk";

/**
 * Megafone → GitHub (skill fusopar-megafone; nasceu no Portal RH em
 * 25/11/2026): cada erro ou sugestão também vira uma issue no repositório do
 * próprio sistema, para o desenvolvimento ver o histórico do que as pessoas
 * pedem sem abrir os chamados do Help-Desk um por um.
 *
 *   POST https://api.github.com/repos/{GITHUB_ISSUES_REPO}/issues
 *   Authorization: Bearer {GITHUB_ISSUES_TOKEN}
 *
 * O token é fine-grained, só neste repositório, só com "Issues: read and
 * write". Sem as duas variáveis a integração fica DESLIGADA e o pedido espera
 * na tabela (github_enviado_em nulo) até ser ligada. Independente do Help-Desk:
 * um pode falhar e o outro seguir.
 *
 * O texto vem de qualquer pessoa logada: vai como citação, com menção a
 * usuário do GitHub (@fulano) desarmada para não notificar ninguém.
 */
export const ENV_TOKEN = "GITHUB_ISSUES_TOKEN";
export const ENV_REPO = "GITHUB_ISSUES_REPO";
export const ETIQUETA_MEGAFONE = "megafone";
const ETIQUETA_TIPO: Record<TipoChamadoTi, string> = { ERRO: "bug", MELHORIA: "enhancement" };
const API = "https://api.github.com";
const TEMPO_LIMITE_MS = 8000;

export type ResultadoGithub =
  | { enviado: true; issue: number }
  /** `definitivo`: o GitHub recusou o pedido em si (422); reenviar não adianta. */
  | { enviado: false; motivo: string; definitivo?: boolean };

type Env = Record<string, string | undefined>;

function repositorio(env: Env): string | null {
  const r = env[ENV_REPO]?.trim();
  return r && /^[\w.-]+\/[\w.-]+$/.test(r) ? r : null;
}

export function githubLigado(env: Env = process.env): boolean {
  return Boolean(repositorio(env) && env[ENV_TOKEN]?.trim());
}

/** Marca única do pedido no corpo da issue: evita issue repetida no reenvio. */
export const marcaDoPedido = (id: number) => `megafone:${SISTEMA.idOrigem}-${id}`;

/** "@fulano" vira "@​fulano": o GitHub não notifica. E-mail (ana@x) fica como está. */
export function desarmarMencoes(texto: string): string {
  return texto.replace(/(^|[^\w`])@(?=[\w-])/g, "$1@​");
}

const semCrase = (s: string) => s.replace(/`/g, "'");

export function corpoDaIssue(p: PedidoParaEnviar & { numeroHelpdesk?: string | null }): string {
  const citacao = desarmarMencoes(p.texto)
    .split("\n")
    .map((l) => `> ${l}`.trimEnd())
    .join("\n");
  const quem = desarmarMencoes(p.nome) + (p.email ? ` <${p.email}>` : "");
  return [
    citacao,
    "",
    `- **Tipo:** ${ROTULO_TIPO_CHAMADO_TI[p.tipo]}`,
    `- **Quem abriu:** ${quem}`,
    `- **Tela:** ${p.pagina ? `\`${semCrase(p.pagina)}\`` : "não informada"}`,
    `- **Pedido no sistema:** nº ${p.id}${p.numeroHelpdesk ? ` · Help-Desk ${p.numeroHelpdesk}` : ""}`,
    "",
    `<sub>Aberto pelo botão de megafone do ${SISTEMA.nome} · ${marcaDoPedido(p.id)}</sub>`,
  ].join("\n");
}

export function issueDoPedido(p: PedidoParaEnviar & { numeroHelpdesk?: string | null }) {
  return {
    title: tituloDoChamado(p.tipo, p.texto, ""),
    body: corpoDaIssue(p),
    labels: [ETIQUETA_MEGAFONE, ETIQUETA_TIPO[p.tipo]],
  };
}

function cabecalhos(token: string): Record<string, string> {
  return {
    accept: "application/vnd.github+json",
    authorization: `Bearer ${token}`,
    "x-github-api-version": "2022-11-28",
    "user-agent": `${SISTEMA.idOrigem}-megafone`,
  };
}

/**
 * Num reenvio, a issue pode ter sido criada mesmo sem a resposta chegar
 * (tempo esgotado). Procura nas últimas issues do megafone antes de criar.
 */
async function issueJaCriada(repo: string, token: string, id: number, buscar: typeof fetch): Promise<number | null> {
  const url = `${API}/repos/${repo}/issues?labels=${ETIQUETA_MEGAFONE}&state=all&sort=created&direction=desc&per_page=100`;
  const r = await buscar(url, { headers: cabecalhos(token), signal: AbortSignal.timeout(TEMPO_LIMITE_MS), cache: "no-store" });
  if (!r.ok) return null;
  const lista = (await r.json().catch(() => null)) as { number?: unknown; body?: unknown }[] | null;
  const marca = new RegExp(`${marcaDoPedido(id)}(?!\\d)`);
  const achada = Array.isArray(lista)
    ? lista.find((i) => typeof i.body === "string" && marca.test(i.body) && typeof i.number === "number")
    : undefined;
  return achada ? (achada.number as number) : null;
}

export async function enviarAoGithub(
  p: PedidoParaEnviar & { numeroHelpdesk?: string | null; reenvio?: boolean },
  env: Env = process.env,
  buscar: typeof fetch = fetch
): Promise<ResultadoGithub> {
  const repo = repositorio(env);
  const token = env[ENV_TOKEN]?.trim();
  if (!repo || !token) return { enviado: false, motivo: "Integração com o GitHub ainda não configurada." };

  try {
    if (p.reenvio) {
      const existente = await issueJaCriada(repo, token, p.id, buscar);
      if (existente) return { enviado: true, issue: existente };
    }
    const r = await buscar(`${API}/repos/${repo}/issues`, {
      method: "POST",
      headers: { ...cabecalhos(token), "content-type": "application/json" },
      body: JSON.stringify(issueDoPedido(p)),
      signal: AbortSignal.timeout(TEMPO_LIMITE_MS),
      cache: "no-store",
    });
    if (!r.ok) {
      // 401/403/404: token ou repositório errado — fica pendente até corrigirem.
      const definitivo = r.status === 422;
      return { enviado: false, motivo: `GitHub respondeu ${r.status}.`, ...(definitivo && { definitivo }) };
    }
    const dados = (await r.json().catch(() => null)) as { number?: unknown } | null;
    if (typeof dados?.number !== "number") return { enviado: false, motivo: "GitHub não devolveu o número da issue." };
    return { enviado: true, issue: dados.number };
  } catch (e) {
    const nome = e instanceof Error ? e.name : "";
    return {
      enviado: false,
      motivo: nome === "TimeoutError" ? "GitHub não respondeu a tempo." : "Não foi possível falar com o GitHub.",
    };
  }
}
