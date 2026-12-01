/**
 * Botão de megafone (skill fusopar-megafone): a pessoa escolhe se está
 * reportando um erro do sistema ou sugerindo uma melhoria e escreve o que é.
 * No Help-Desk da TI o erro vira chamado de natureza "bug" (BUG-…) e a
 * sugestão vira "melhoria" (MLH-…); o tipo também vai no título e na descrição.
 *
 * Funções puras: validação do que a pessoa mandou e o texto do chamado.
 */

/**
 * EDITE AO COPIAR.
 * - nome: como o sistema aparece no título do chamado ("[Painel X] Erro: …").
 * - idOrigem: prefixo do id_origem. Tem de ser ÚNICO entre os sistemas que
 *   falam com o Help-Desk (o Help-Desk usa id_origem para não abrir chamado
 *   repetido; "portal-rh" já é do Portal RH).
 */
export const SISTEMA = { nome: "Nome do Sistema", idOrigem: "nome-do-sistema" } as const;

export const TIPOS_CHAMADO_TI = ["ERRO", "MELHORIA"] as const;
export type TipoChamadoTi = (typeof TIPOS_CHAMADO_TI)[number];

export const ROTULO_TIPO_CHAMADO_TI: Record<TipoChamadoTi, string> = {
  ERRO: "Reportar erro",
  MELHORIA: "Sugerir melhoria",
};

/** Como o tipo aparece no título do chamado. */
const PREFIXO_TITULO: Record<TipoChamadoTi, string> = {
  ERRO: "Erro",
  MELHORIA: "Sugestão",
};

export const TEXTO_MINIMO = 10;
export const TEXTO_MAXIMO = 3000;
/** Pedidos por pessoa numa hora: barra clique repetido e abuso, sem atrapalhar uso normal. */
export const LIMITE_POR_HORA = 5;
const TITULO_MAXIMO = 90;
const PAGINA_MAXIMA = 300;

export type EntradaChamadoTi = { tipo: string; texto: string; pagina?: string | null };
export type ChamadoTiValido = { tipo: TipoChamadoTi; texto: string; pagina: string | null };

/** Texto limpo: sem caracteres de controle (menos quebra de linha e tab), sem espaço sobrando. */
export function limparTexto(texto: string): string {
  return texto
    .replace(/\r\n?/g, "\n")
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

/**
 * Só caminho interno ("/painel/..."), sem esquema nem host: é informação
 * para a TI saber de que tela veio, nunca um link vindo de fora.
 */
export function limparPagina(pagina: string | null | undefined): string | null {
  const p = (pagina ?? "").trim();
  if (!p.startsWith("/") || p.startsWith("//") || /[\s\\]/.test(p)) return null;
  return p.slice(0, PAGINA_MAXIMA);
}

export function lerChamadoTi(entrada: EntradaChamadoTi): { ok: ChamadoTiValido } | { erro: string } {
  if (!(TIPOS_CHAMADO_TI as readonly string[]).includes(entrada.tipo)) {
    return { erro: "Escolha se é um erro ou uma sugestão de melhoria." };
  }
  const texto = limparTexto(entrada.texto ?? "");
  if (texto.length < TEXTO_MINIMO) return { erro: `Escreva pelo menos ${TEXTO_MINIMO} caracteres.` };
  if (texto.length > TEXTO_MAXIMO) {
    return { erro: `O texto passou de ${TEXTO_MAXIMO.toLocaleString("pt-BR")} caracteres.` };
  }
  return { ok: { tipo: entrada.tipo as TipoChamadoTi, texto, pagina: limparPagina(entrada.pagina) } };
}

/**
 * "[Painel X] Erro: a tabela não carrega" — primeira linha, cortada numa
 * palavra. A issue do GitHub passa `origem = ""` (o repositório já diz o sistema).
 */
export function tituloDoChamado(tipo: TipoChamadoTi, texto: string, origem = `[${SISTEMA.nome}] `): string {
  const prefixo = `${origem}${PREFIXO_TITULO[tipo]}: `;
  const linha = texto.split("\n")[0].replace(/\s+/g, " ").trim();
  const espaco = TITULO_MAXIMO - prefixo.length;
  if (linha.length <= espaco) return prefixo + linha;
  const corte = linha.slice(0, espaco - 1);
  const ultimoEspaco = corte.lastIndexOf(" ");
  return `${prefixo}${(ultimoEspaco > espaco / 2 ? corte.slice(0, ultimoEspaco) : corte).trimEnd()}…`;
}

/**
 * Descrição em TEXTO PURO: o Help-Desk escapa e mostra como HTML; o sistema
 * nunca manda marcação.
 */
export function descricaoDoChamado(c: {
  tipo: TipoChamadoTi;
  texto: string;
  pagina: string | null;
  nome: string;
  email: string | null;
  id: number;
}): string {
  return [
    c.texto,
    "",
    "—",
    `Aberto pelo botão de megafone do ${SISTEMA.nome} (pedido nº ${c.id}).`,
    `Tipo: ${ROTULO_TIPO_CHAMADO_TI[c.tipo]}`,
    `Quem abriu: ${c.nome}${c.email ? ` <${c.email}>` : ""}`,
    `Tela: ${c.pagina ?? "não informada"}`,
  ].join("\n");
}
