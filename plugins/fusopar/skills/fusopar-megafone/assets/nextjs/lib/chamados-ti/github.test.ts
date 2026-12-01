import { describe, expect, it, vi } from "vitest";
import { corpoDaIssue, desarmarMencoes, enviarAoGithub, githubLigado, issueDoPedido, marcaDoPedido } from "./github";
import { SISTEMA } from "./regras";

const pedido = {
  id: 7,
  tipo: "ERRO" as const,
  texto: "Imprimir não abre\n@fulano olha isso",
  pagina: "/painel/estoque",
  nome: "Ana",
  email: "ana@exemplo.test",
};
const env = { GITHUB_ISSUES_REPO: "Fusopar-Parafusos/painel-x", GITHUB_ISSUES_TOKEN: "tok" };
const comoFetch = (f: unknown) => f as typeof fetch;

describe("githubLigado", () => {
  it("precisa do repositório no formato dono/nome e do token", () => {
    expect(githubLigado({})).toBe(false);
    expect(githubLigado({ ...env, GITHUB_ISSUES_TOKEN: " " })).toBe(false);
    expect(githubLigado({ ...env, GITHUB_ISSUES_REPO: "https://github.com/x/y" })).toBe(false);
    expect(githubLigado(env)).toBe(true);
  });
});

describe("issue", () => {
  it("desarma menção sem estragar e-mail", () => {
    expect(desarmarMencoes("@ana e (@bia)")).toBe("@​ana e (@​bia)");
    expect(desarmarMencoes("ana@exemplo.test")).toBe("ana@exemplo.test");
  });

  it("título sem prefixo, etiquetas por tipo", () => {
    expect(issueDoPedido(pedido)).toMatchObject({ title: "Erro: Imprimir não abre", labels: ["megafone", "bug"] });
    expect(issueDoPedido({ ...pedido, tipo: "MELHORIA" }).labels).toEqual(["megafone", "enhancement"]);
  });

  it("corpo com citação, quem abriu com e-mail, tela e marca do pedido", () => {
    const c = corpoDaIssue({ ...pedido, numeroHelpdesk: "BUG-42" });
    expect(c).toContain("> Imprimir não abre\n> @​fulano olha isso");
    expect(c).toContain("**Quem abriu:** Ana <ana@exemplo.test>");
    expect(c).toContain("`/painel/estoque`");
    expect(c).toContain("nº 7 · Help-Desk BUG-42");
    expect(c).toContain(`megafone:${SISTEMA.idOrigem}-7`);
    expect(c).toContain(`megafone do ${SISTEMA.nome}`);
  });
});

describe("enviarAoGithub", () => {
  it("desligado não chama a API", async () => {
    const buscar = vi.fn();
    expect(await enviarAoGithub(pedido, {}, comoFetch(buscar))).toMatchObject({ enviado: false });
    expect(buscar).not.toHaveBeenCalled();
  });

  it("cria a issue com o token e lê o número", async () => {
    const buscar = vi.fn(async () => new Response(JSON.stringify({ number: 251 }), { status: 201 }));
    expect(await enviarAoGithub(pedido, env, comoFetch(buscar))).toEqual({ enviado: true, issue: 251 });
    const [url, init] = buscar.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("https://api.github.com/repos/Fusopar-Parafusos/painel-x/issues");
    expect(init.method).toBe("POST");
    expect((init.headers as Record<string, string>).authorization).toBe("Bearer tok");
  });

  it("no reenvio acha a issue já criada e não cria outra", async () => {
    const buscar = vi.fn(async () =>
      new Response(JSON.stringify([{ number: 260, body: `x ${marcaDoPedido(70)}` }, { number: 255, body: `x ${marcaDoPedido(7)}</sub>` }]), { status: 200 })
    );
    expect(await enviarAoGithub({ ...pedido, reenvio: true }, env, comoFetch(buscar))).toEqual({ enviado: true, issue: 255 });
    expect(buscar).toHaveBeenCalledTimes(1);
  });

  it("422 é definitivo; token errado e rede ficam pendentes", async () => {
    const recusado = vi.fn(async () => new Response("x", { status: 422 }));
    expect(await enviarAoGithub(pedido, env, comoFetch(recusado))).toEqual({ enviado: false, motivo: "GitHub respondeu 422.", definitivo: true });
    const semToken = vi.fn(async () => new Response("x", { status: 401 }));
    expect(await enviarAoGithub(pedido, env, comoFetch(semToken))).toEqual({ enviado: false, motivo: "GitHub respondeu 401." });
    const caiu = vi.fn(async () => {
      throw new TypeError("fetch failed");
    });
    expect(await enviarAoGithub(pedido, env, comoFetch(caiu))).toMatchObject({ enviado: false });
  });
});
