import { describe, expect, it, vi } from "vitest";
import { SISTEMA, descricaoDoChamado, lerChamadoTi, limparPagina, limparTexto, tituloDoChamado } from "./regras";
import { corpoDoEnvio, enviarAoHelpdesk, integracaoLigada } from "./helpdesk";

describe("lerChamadoTi", () => {
  it("exige o tipo e pelo menos 10 caracteres", () => {
    expect(lerChamadoTi({ tipo: "", texto: "texto qualquer longo" })).toEqual({
      erro: "Escolha se é um erro ou uma sugestão de melhoria.",
    });
    expect(lerChamadoTi({ tipo: "OUTRO", texto: "texto qualquer longo" })).toHaveProperty("erro");
    expect(lerChamadoTi({ tipo: "ERRO", texto: "   curto   " })).toEqual({ erro: "Escreva pelo menos 10 caracteres." });
    expect(lerChamadoTi({ tipo: "ERRO", texto: "x".repeat(3001) })).toHaveProperty("erro");
  });

  it("limpa o texto e guarda só caminho interno como tela", () => {
    expect(
      lerChamadoTi({ tipo: "MELHORIA", texto: "  um filtro\r\n\r\n\r\n\r\nna tabela\u0007 ", pagina: "/painel/estoque?aba=2" })
    ).toEqual({
      ok: { tipo: "MELHORIA", texto: "um filtro\n\nna tabela", pagina: "/painel/estoque?aba=2" },
    });
  });
});

describe("limparPagina / limparTexto", () => {
  it("recusa endereço de fora", () => {
    expect(limparPagina("https://outro.exemplo/x")).toBeNull();
    expect(limparPagina("//outro.exemplo")).toBeNull();
    expect(limparPagina("/a b")).toBeNull();
    expect(limparPagina(null)).toBeNull();
    expect(limparPagina("/painel")).toBe("/painel");
  });
  it("mantém tab e quebra de linha", () => {
    expect(limparTexto("a\tb\nc")).toBe("a\tb\nc");
  });
});

describe("tituloDoChamado", () => {
  it("usa a primeira linha com o sistema e o tipo", () => {
    expect(tituloDoChamado("ERRO", "Exportar não abre\nmais detalhes")).toBe(`[${SISTEMA.nome}] Erro: Exportar não abre`);
    expect(tituloDoChamado("MELHORIA", "Filtro por filial")).toBe(`[${SISTEMA.nome}] Sugestão: Filtro por filial`);
  });
  it("corta numa palavra e não passa de 90", () => {
    const t = tituloDoChamado("ERRO", "palavra ".repeat(30));
    expect(t.length).toBeLessThanOrEqual(90);
    expect(t.endsWith("palavra…")).toBe(true);
  });
});

describe("descricaoDoChamado", () => {
  it("texto puro com quem abriu e a tela", () => {
    const d = descricaoDoChamado({ id: 7, tipo: "ERRO", texto: "deu erro", pagina: null, nome: "Ana", email: "ana@exemplo.test" });
    expect(d).toContain("deu erro");
    expect(d).toContain("pedido nº 7");
    expect(d).toContain("Quem abriu: Ana <ana@exemplo.test>");
    expect(d).toContain("Tela: não informada");
  });
});

const pedido = { id: 3, tipo: "MELHORIA" as const, texto: "um filtro novo", pagina: "/painel", nome: "Ana", email: "ana@exemplo.test" };
const env = { HELPDESK_INTEGRACAO_URL: "https://helpdesk.exemplo.test/", HELPDESK_INTEGRACAO_CHAVE: "segredo" };
const resposta = (status: number, corpo: unknown = {}) =>
  new Response(JSON.stringify(corpo), { status, headers: { "content-type": "application/json" } });

describe("envio ao Help-Desk", () => {
  it("desligado sem as duas variáveis", async () => {
    expect(integracaoLigada({})).toBe(false);
    expect(integracaoLigada({ HELPDESK_INTEGRACAO_URL: "ftp://x", HELPDESK_INTEGRACAO_CHAVE: "k" })).toBe(false);
    expect(integracaoLigada(env)).toBe(true);
    const buscar = vi.fn();
    expect(await enviarAoHelpdesk(pedido, {}, buscar)).toMatchObject({ enviado: false });
    expect(buscar).not.toHaveBeenCalled();
  });

  it("sugestão vai como melhoria e erro como bug, com o tipo, a origem e o id do sistema", () => {
    expect(corpoDoEnvio(pedido)).toMatchObject({
      natureza: "melhoria",
      tipo: "sugestao",
      origem: SISTEMA.nome,
      url_origem: "/painel",
      id_origem: `${SISTEMA.idOrigem}-3`,
      email: "ana@exemplo.test",
    });
    expect(corpoDoEnvio({ ...pedido, tipo: "ERRO" })).toMatchObject({ natureza: "bug", tipo: "erro" });
  });

  it("manda a chave no cabeçalho e devolve o número", async () => {
    const buscar = vi.fn().mockResolvedValue(resposta(201, { numero: "MLH-42", id: 1 }));
    expect(await enviarAoHelpdesk(pedido, env, buscar)).toEqual({ enviado: true, numero: "MLH-42" });
    const [url, init] = buscar.mock.calls[0];
    expect(url).toBe("https://helpdesk.exemplo.test/api/integracao/chamados");
    expect(init.headers["x-integracao-chave"]).toBe("segredo");
  });

  it("400/422 é recusa definitiva; 5xx e rede tentam de novo", async () => {
    expect(await enviarAoHelpdesk(pedido, env, vi.fn().mockResolvedValue(resposta(422)))).toMatchObject({
      enviado: false,
      definitivo: true,
    });
    const r500 = await enviarAoHelpdesk(pedido, env, vi.fn().mockResolvedValue(resposta(500)));
    expect(r500).toMatchObject({ enviado: false });
    expect(r500).not.toHaveProperty("definitivo");
    const rede = await enviarAoHelpdesk(pedido, env, vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    expect(rede).toEqual({ enviado: false, motivo: "Não foi possível falar com o Help-Desk." });
  });
});
