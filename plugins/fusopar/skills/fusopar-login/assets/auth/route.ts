/*
 * Route handler do Auth.js. Vai em app/auth/entra/[...nextauth]/route.ts.
 * Igual ao do Portal RH (src/app/auth/entra/[...nextauth]/route.ts).
 */
import { NextRequest } from "next/server";
import { handlers } from "@/auth";
import { BASE_PATH } from "@/lib/base-path";

// O Next entrega a request ao route handler SEM o basePath, mas o Auth.js
// usa o próprio basePath (com o prefixo) para ler a request e para montar o
// redirect_uri enviado à Microsoft. Recoloca o prefixo antes de delegar.
// Sem basePath (site na raiz do domínio) isto não faz nada.
function withBasePath(req: NextRequest): NextRequest {
  const url = new URL(req.url);
  if (url.pathname.startsWith(BASE_PATH)) return req;
  url.pathname = `${BASE_PATH}${url.pathname}`;
  return new NextRequest(url, {
    method: req.method,
    headers: req.headers,
    body: req.body,
    duplex: req.body ? "half" : undefined,
  });
}

export async function GET(req: NextRequest) {
  return handlers.GET(withBasePath(req));
}

export async function POST(req: NextRequest) {
  return handlers.POST(withBasePath(req));
}
