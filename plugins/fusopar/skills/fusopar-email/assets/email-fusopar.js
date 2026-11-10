// Modelo de e-mail de aviso interno da Fusopar (skill fusopar-email).
// JavaScript puro, sem dependência: cole no nó Code do N8N ou importe em Node/Next.
// A versão Jinja (email_fusopar.html.j2) gera o mesmo HTML; mudou aqui, mude lá.

/**
 * @typedef {string | {texto: string, sub?: string, tom?: "critico"|"atencao"|"ok", forte?: boolean}} Celula
 * @typedef {{
 *   variacao: "relatorio"|"aviso"|"acao"|"erro",
 *   sistema: string,
 *   titulo: string,
 *   resumo: string,
 *   destaque?: string,
 *   abertura: string | Array<string | {texto: string, forte: true}>,
 *   tarefa?: {oque: string, prazo?: string},
 *   secoes?: Array<{titulo?: string, colunas: Array<{rotulo: string, direita?: boolean}>, linhas: Celula[][]}>,
 *   ficha?: Array<{rotulo: string, valor: Celula}>,
 *   detalhe?: string,
 *   htmlSeguro?: string,
 *   botao?: {texto: string, link: string},
 *   rodape?: string,
 *   selosUrl?: string
 * }} DadosEmail
 */

/**
 * Monta assunto e HTML de um e-mail interno no padrão Fusopar.
 * @param {DadosEmail} d
 * @returns {{assunto: string, html: string}}
 */
function montarEmail(d) {
  const FONTE = "'Segoe UI', Arial, Helvetica, sans-serif";
  const erro = d.variacao === "erro";
  const faixa = { relatorio: "#1DACC9", aviso: "#1DACC9", acao: "#E8A317", erro: "#E5534B" }[d.variacao];
  const fundoTopo = erro ? "#5C1512" : "#202951";
  const degrade = erro
    ? "linear-gradient(90deg,#5C1512 0%,#B3261E 100%)"
    : "linear-gradient(90deg,#202951 0%,#205EA0 70%,#1DACC9 100%)";
  const corRotulo = erro ? "#F4C7C3" : "#BFD3EC";
  const corBotao = erro ? "#B3261E" : "#205EA0";
  const TOM = { critico: "#B3261E", atencao: "#7F5200", ok: "#1B6E3A" };
  const SELOS = [
    ["gptw-industria-2025.png", "Great Place To Work: Melhores Empresas Para Trabalhar, Indústria, Brasil 2025"],
    ["gptw-rio-grande-do-sul-2025.png", "Great Place To Work: Melhores Empresas Para Trabalhar no Rio Grande do Sul, Brasil 2025"],
    ["gptw-serra-gaucha-2025.png", "Great Place To Work: Melhores Empresas Para Trabalhar na Serra Gaúcha, Brasil 2025"],
    ["gptw-varejo-2025.png", "Great Place To Work: Melhores Empresas Para Trabalhar, Varejo, Brasil 2025"],
  ];
  const TABELA = 'role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"';
  const MSO_ABRE = '<!--[if mso]><table role="presentation" width="640" align="center" cellspacing="0" cellpadding="0" border="0"><tr><td><![endif]-->';
  const MSO_FECHA = "<!--[if mso]></td></tr></table><![endif]-->";

  const esc = (v) =>
    String(v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&#34;")
      .replace(/'/g, "&#39;");

  // Célula: texto, número ou {texto, sub, tom, forte}. Vazio para null/undefined.
  const celula = (c) => {
    if (c == null) return "";
    if (typeof c !== "object") return esc(c);
    let s = c.forte ? '<strong style="color:#202951;">' + esc(c.texto) + "</strong>" : esc(c.texto);
    if (c.sub) {
      const estilo = c.tom ? "font-weight:700;color:" + TOM[c.tom] + ";" : "color:#617283;";
      s += '<div style="font-size:12px;' + estilo + '">' + esc(c.sub) + "</div>";
    }
    return s;
  };

  let assunto;
  if (d.variacao === "erro") {
    assunto = "[Erro] " + d.sistema + " — " + d.resumo + (d.destaque ? " (" + d.destaque + ")" : "");
  } else {
    const acao = d.variacao === "acao" ? "Ação necessária: " : "";
    assunto = "[" + d.sistema + "] " + acao + d.resumo + (d.destaque ? " — " + d.destaque : "");
  }
  assunto = assunto.replace(/\r\n|\n|\r/g, " "); // cabeçalho de e-mail não aceita quebra de linha

  const h = [];
  h.push('<table ' + TABELA + ' bgcolor="#F1F3F7" style="background-color:#F1F3F7;font-family:' + FONTE + ';color:#1E1E1C;">');
  h.push('<tr><td align="center" style="padding:28px 12px;">');
  // O Outlook clássico ignora max-width: esta tabela de 640px só ele enxerga.
  h.push(MSO_ABRE);
  h.push('<table ' + TABELA + ' bgcolor="#FFFFFF" style="max-width:640px;background-color:#FFFFFF;border:1px solid #E8EBF0;border-radius:14px;overflow:hidden;font-family:' + FONTE + ';color:#1E1E1C;">');

  // Cabeçalho: rótulo + título à esquerda, selos GPTW à direita. Duas tabelas "flutuantes"
  // (align left/right): lado a lado no desktop; em tela estreita os selos descem para baixo do título.
  // Fundo: com selosUrl, PNG do degradê da mesma pasta (o Outlook não recolore nem descarta imagem);
  // sem ela, linear-gradient. O clássico mostra só o bgcolor.
  const base = d.selosUrl ? (d.selosUrl.endsWith("/") ? d.selosUrl : d.selosUrl + "/") : "";
  const fundo = base ? esc(base) + (erro ? "fundo-cabecalho-erro.png" : "fundo-cabecalho.png") : "";
  const estiloFundo = fundo
    ? "background-image:url(" + fundo + ");background-repeat:repeat-y;background-size:100% 100%;"
    : "background-image:" + degrade + ";";
  h.push('<tr><td bgcolor="' + fundoTopo + '"' + (fundo ? ' background="' + fundo + '"' : "") + ' style="background-color:' + fundoTopo + ";" + estiloFundo + 'padding:22px 26px;">');
  h.push('<table role="presentation" align="left" width="380" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:380px;"><tr>');
  h.push('<td valign="middle">');
  h.push('<div style="font-size:12px;letter-spacing:1.4px;text-transform:uppercase;color:' + corRotulo + ';font-weight:700;margin-bottom:6px;">Fusopar · ' + esc(d.sistema) + "</div>");
  h.push('<div style="font-size:24px;line-height:1.25;font-weight:700;color:#FFFFFF;">' + esc(d.titulo) + "</div>");
  h.push("</td>");
  h.push("</tr></table>");
  if (base) {
    h.push('<table role="presentation" align="right" cellspacing="0" cellpadding="0" border="0"><tr>');
    h.push('<td style="padding-top:10px;white-space:nowrap;">');
    for (const [arquivo, alt] of SELOS) {
      h.push('<img src="' + esc(base) + arquivo + '" width="40" height="40" alt="' + esc(alt) + '" style="display:inline-block;margin-left:4px;border:0;border-radius:3px;">');
    }
    h.push("</td>");
    h.push("</tr></table>");
  }
  h.push("</td></tr>");
  h.push('<tr><td bgcolor="' + faixa + '" style="background-color:' + faixa + ';height:4px;line-height:4px;font-size:0;">&nbsp;</td></tr>');

  // Abertura.
  const trechos = Array.isArray(d.abertura) ? d.abertura : [d.abertura];
  const abertura = trechos
    .map((t) => (t == null ? "" : typeof t !== "object" ? esc(t) : "<strong>" + esc(t.texto) + "</strong>"))
    .join("");
  h.push('<tr><td style="padding:24px 28px 8px 28px;font-size:15px;line-height:1.6;color:#1E1E1C;">' + abertura + "</td></tr>");

  // Pedido de ação.
  if (d.variacao === "acao" && d.tarefa) {
    h.push('<tr><td style="padding:8px 28px 14px 28px;">');
    h.push("<table " + TABELA + ' bgcolor="#FFF6E0" style="background-color:#FFF6E0;border:1px solid #F0D08A;border-radius:8px;"><tr>');
    h.push('<td style="padding:12px 14px;font-size:14px;line-height:1.55;color:#1E1E1C;">');
    h.push('<div style="font-size:12px;font-weight:700;color:#7F5200;text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">O que você precisa fazer</div>');
    h.push(esc(d.tarefa.oque) + (d.tarefa.prazo ? "<br><strong>" + esc(d.tarefa.prazo) + "</strong>" : ""));
    h.push("</td></tr></table>");
    h.push("</td></tr>");
  }

  // Relatório: uma tabela por seção com linhas.
  for (const secao of d.secoes || []) {
    if (!secao.linhas || !secao.linhas.length) continue;
    const colunas = secao.colunas || [];
    h.push('<tr><td style="padding:10px 28px 18px 28px;">');
    if (secao.titulo) {
      h.push('<div style="font-size:14px;font-weight:700;color:#202951;margin:0 0 8px 0;">' + esc(secao.titulo) + "</div>");
    }
    h.push("<table " + TABELA + ' style="border:1px solid #E8EBF0;border-radius:10px;border-collapse:separate;overflow:hidden;">');
    h.push('<tr bgcolor="#EEF3FA">');
    for (const col of colunas) {
      h.push("<td" + (col.direita ? ' align="right"' : "") + ' style="padding:10px 14px;font-size:12px;font-weight:700;color:#617283;text-transform:uppercase;">' + esc(col.rotulo) + "</td>");
    }
    h.push("</tr>");
    for (const linha of secao.linhas) {
      h.push("<tr>");
      linha.forEach((c, i) => {
        const direita = colunas[i] && colunas[i].direita;
        h.push("<td" + (direita ? ' align="right"' : "") + ' style="padding:10px 14px;border-top:1px solid #E8EBF0;font-size:14px;overflow-wrap:break-word;">' + celula(c) + "</td>");
      });
      h.push("</tr>");
    }
    h.push("</table>");
    h.push("</td></tr>");
  }

  // Ficha: pares rótulo/valor.
  if (d.ficha && d.ficha.length) {
    h.push('<tr><td style="padding:10px 28px 18px 28px;">');
    h.push("<table " + TABELA + ' style="border:1px solid #E8EBF0;border-radius:10px;border-collapse:separate;">');
    d.ficha.forEach((par, i) => {
      const borda = i > 0 ? "border-top:1px solid #E8EBF0;" : "";
      h.push("<tr>");
      h.push('<td width="38%" style="padding:10px 14px;' + borda + 'font-size:14px;color:#617283;word-break:break-word;">' + esc(par.rotulo) + "</td>");
      h.push('<td style="padding:10px 14px;' + borda + 'font-size:14px;word-break:break-word;">' + celula(par.valor) + "</td>");
      h.push("</tr>");
    });
    h.push("</table>");
    h.push("</td></tr>");
  }

  // Detalhe técnico (erro).
  if (d.detalhe) {
    h.push('<tr><td style="padding:0 28px 18px 28px;">');
    h.push('<div style="font-family:Consolas,\'Courier New\',monospace;font-size:12px;line-height:1.5;background-color:#F6F7F9;border:1px solid #E8EBF0;border-radius:8px;padding:10px 12px;color:#3A3A38;word-break:break-word;">' + esc(d.detalhe).replace(/\n/g, "<br>") + "</div>");
    h.push("</td></tr>");
  }

  if (d.htmlSeguro) {
    h.push('<tr><td style="padding:0 28px 18px 28px;font-size:14px;line-height:1.6;">' + d.htmlSeguro + "</td></tr>");
  }

  if (d.botao) {
    // Fundo no <td>: o Outlook às vezes tira o estilo do <a>, e o clássico ignora padding nele.
    h.push('<tr><td style="padding:4px 28px 26px 28px;">');
    h.push('<table role="presentation" cellspacing="0" cellpadding="0" border="0"><tr>');
    h.push('<td bgcolor="' + corBotao + '" style="background-color:' + corBotao + ';border-radius:8px;padding:12px 20px;">');
    h.push('<a href="' + esc(d.botao.link) + '" style="display:inline-block;color:#FFFFFF;text-decoration:none;font-size:14px;font-weight:700;">' + esc(d.botao.texto) + "</a>");
    h.push("</td></tr></table>");
    h.push("</td></tr>");
  }

  if (d.rodape) {
    h.push('<tr><td style="padding:16px 28px 24px 28px;border-top:1px solid #E8EBF0;font-size:12px;line-height:1.5;color:#617283;">' + esc(d.rodape) + "</td></tr>");
  }

  h.push("</table>");
  h.push(MSO_FECHA);
  h.push("</td></tr>");
  h.push("</table>");

  return { assunto, html: h.join("\n") };
}

if (typeof module !== "undefined" && module.exports) module.exports = { montarEmail };
