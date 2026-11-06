/*
 * Prefixo público do site. Vai em src/lib/base-path.ts. Os sites internos da
 * Fusopar dividem o domínio intelligence.fusopar.com.br, cada um num
 * subcaminho (/portalrh, /portalrh-dev...). Site na raiz do domínio: "".
 *
 * Tem que ser NEXT_PUBLIC_ e lido como `process.env.NOME` literal: o Next grava
 * o valor no build. Mudar exige rebuild. Use o mesmo valor em `basePath` no
 * next.config.ts.
 */
export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
