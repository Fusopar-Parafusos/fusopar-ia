import { SISTEMA, descricaoDoChamado, tituloDoChamado, type TipoChamadoTi } from "./regras";

/**
 * Envio do pedido do megafone ao Help-Desk da TI.
 *
 * Contrato (rota do Help-Desk, ver references/helpdesk.md da skill):
 *   POST {HELPDESK_INTEGRACAO_URL}/api/integracao/chamados
 *   cabeçalho  x-integracao-chave: {HELPDESK_INTEGRACAO_CHAVE}
 *   corpo JSON { email, nome, natureza: "bug"|"melhoria", tipo: "erro"|"sugestao",
 *                titulo, descricao, origem, url_origem, id_origem }
 *   resposta   201 { numero: "BUG-42" | "MLH-42", id: 123 }  (200 + repetido: true no reenvio)
 *
 * Erro vira chamado de natureza "bug" (BUG-…), sugestão vira "melhoria"
 * (MLH-…). Quem decide é o `tipo`; `natureza` vai só por clareza.
 *
 * O Help-Desk acha (ou cria) a pessoa pelo e-mail e abre o chamado em nome
 * dela. `id_origem` deixa o reenvio seguro: o Help-Desk devolve o chamado já
 * criado em vez de abrir outro.
 *
 * Sem as duas variáveis no ambiente a integração está DESLIGADA: o pedido
 * fica guardado na tabela chamados_ti e sai no próximo envio.
 */
export const ENV_URL = "HELPDESK_INTEGRACAO_URL";
export const ENV_CHAVE = "HELPDESK_INTEGRACAO_CHAVE";
export const CABECALHO_CHAVE = "x-integracao-chave";
const TEMPO_LIMITE_MS = 8000;

export type PedidoParaEnviar = {
  id: number;
  tipo: TipoChamadoTi;
  texto: string;
  pagina: string | null;
  nome: string;
  email: string | null;
};

export type ResultadoEnvio =
  | { enviado: true; numero: string | null }
  /** `definitivo`: o Help-Desk recusou o pedido em si (400/422); reenviar não adianta. */
  | { enviado: false; motivo: string; definitivo?: boolean };

type Env = Record<string, string | undefined>;

export function integracaoLigada(env: Env = process.env): boolean {
  return Boolean(enderecoDaRota(env) && env[ENV_CHAVE]?.trim());
}

function enderecoDaRota(env: Env): string | null {
  const base = env[ENV_URL]?.trim().replace(/\/+$/, "");
  if (!base || !/^https?:\/\//.test(base)) return null;
  return `${base}/api/integracao/chamados`;
}

export function corpoDoEnvio(p: PedidoParaEnviar) {
  return {
    email: p.email,
    nome: p.nome,
    natureza: p.tipo === "ERRO" ? "bug" : "melhoria",
    tipo: p.tipo === "ERRO" ? "erro" : "sugestao",
    titulo: tituloDoChamado(p.tipo, p.texto),
    descricao: descricaoDoChamado(p),
    origem: SISTEMA.nome,
    url_origem: p.pagina,
    id_origem: `${SISTEMA.idOrigem}-${p.id}`,
  };
}

export async function enviarAoHelpdesk(
  p: PedidoParaEnviar,
  env: Env = process.env,
  buscar: typeof fetch = fetch
): Promise<ResultadoEnvio> {
  const url = enderecoDaRota(env);
  const chave = env[ENV_CHAVE]?.trim();
  if (!url || !chave) return { enviado: false, motivo: "Integração com o Help-Desk ainda não configurada." };

  try {
    const r = await buscar(url, {
      method: "POST",
      headers: { "content-type": "application/json", [CABECALHO_CHAVE]: chave },
      body: JSON.stringify(corpoDoEnvio(p)),
      signal: AbortSignal.timeout(TEMPO_LIMITE_MS),
      cache: "no-store",
    });
    if (!r.ok) {
      const definitivo = r.status === 400 || r.status === 422;
      return { enviado: false, motivo: `Help-Desk respondeu ${r.status}.`, ...(definitivo && { definitivo }) };
    }
    const dados = (await r.json().catch(() => null)) as { numero?: unknown } | null;
    const numero = typeof dados?.numero === "string" ? dados.numero.slice(0, 40) : null;
    return { enviado: true, numero };
  } catch (e) {
    const nome = e instanceof Error ? e.name : "";
    return {
      enviado: false,
      motivo: nome === "TimeoutError" ? "Help-Desk não respondeu a tempo." : "Não foi possível falar com o Help-Desk.",
    };
  }
}
