# Como aplicar por pilha

Regra de ouro: **cada cabeçalho em uma camada só**. Quando a app está atrás do nginx da VM, os cabeçalhos simples (HSTS, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy) podem ficar só no nginx, e a **CSP completa fica na app** (ela sabe o que a tela usa). O `map` do nginx põe a CSP mínima (`frame-ancestors 'self'`) só quando a app não mandou a dela.

Antes de mudar: procure no código o que a CSP e a Permissions-Policy vão afetar.

```
rg -n "https?://" --glob "*.{html,js,jsx,ts,tsx,css,py}" -o | sort | uniq -c     # origens externas
rg -n "getUserMedia|SpeechRecognition|capture=|geolocation"                       # câmera, microfone, GPS
rg -n "eval\(|new Function|setTimeout\(['\"]"                                     # precisa de unsafe-eval?
rg -n "<script>|on(click|change|load|submit)=" --glob "*.{html,jsx,tsx,py}" -c    # script inline
```

## Next.js (App Router, ex.: BI)

- **`next.config.mjs`**: `poweredByHeader: false` e `headers()` com HSTS, X-Frame-Options, nosniff, Referrer-Policy e Permissions-Policy em `/:path*`.
- **CSP com nonce no `middleware.ts`**: gere um nonce por requisição (16 bytes aleatórios em base64), monte a CSP com `script-src 'self' 'nonce-<nonce>'` e passe-a **no cabeçalho da requisição** repassada (`content-security-policy`) e num `x-nonce`; o Next 14 lê o nonce do cabeçalho da requisição e o põe nos scripts dele. Ponha a mesma CSP na resposta.
- Scripts inline próprios (tema antes de pintar, por exemplo) recebem `nonce={headers().get('x-nonce')}` no layout.
- **O que o middleware não cobre** (o `matcher` exclui `_next/static`, `api/auth`, arquivos de `public/` e a **raiz do `basePath`**, onde o middleware não roda) recebe a CSP **sem nonce** pelo `headers()` do `next.config`. Mantenha a lista do `matcher` e a do `next.config` em sincronia, com um comentário nos dois.
- No `next dev` a CSP precisa de `'unsafe-inline' 'unsafe-eval'` (o servidor de desenvolvimento injeta scripts): condicione por `NODE_ENV`.
- Página de redirecionamento sem script inline: `<meta http-equiv="refresh" content="0;url=...">` com o endereço escapado.
- Página estática com dado de sessão: `export const dynamic = 'force-dynamic'`.
- Exemplo da casa: BI (`src/lib/seguranca/csp.mjs`, `src/middleware.ts`, `next.config.mjs`), dez/2026.

## Express (API do Help Desk)

```js
app.disable('x-powered-by');
app.use((req, res, next) => {
  res.setHeader('Strict-Transport-Security', 'max-age=31536000; includeSubDomains');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'SAMEORIGIN');
  res.setHeader('Referrer-Policy', 'strict-origin-when-cross-origin');
  res.setHeader('Content-Security-Policy', "default-src 'none'; frame-ancestors 'self'"); // API não serve tela
  next();
});
const ORIGENS = (process.env.CORS_ORIGENS || '').split(',').map(s => s.trim()).filter(Boolean);
app.use(cors({ origin: ORIGENS.length ? ORIGENS : false }));
```

- 404 em JSON (`{ error }`) no fim das rotas, no lugar do "Cannot GET" do Express.
- Sessão em cookie `HttpOnly` (o login grava, só o backend apaga no logout); `fetch` da tela sem cabeçalho de login.
- CSRF: em POST/PUT/PATCH/DELETE com cookie, aceite só `Sec-Fetch-Site: same-origin`; sem esse cabeçalho (navegador antigo), só `Origin` da lista conhecida. Socket.io confere a `Origin`.
- Token nunca na URL; anexo baixado com o token no cabeçalho e mostrado por `blob:`; HTML/SVG/XML sempre como download.
- Exemplo da casa: Help Desk (`backend/src/app.js`, `sessao.js`, `routes/attachments.js`).

## IIS servindo site estático (React/Vite) — `web.config`

```xml
<httpProtocol>
  <customHeaders>
    <remove name="X-Powered-By" />
    <add name="Strict-Transport-Security" value="max-age=31536000; includeSubDomains" />
    <add name="X-Content-Type-Options" value="nosniff" />
    <add name="X-Frame-Options" value="SAMEORIGIN" />
    <add name="Referrer-Policy" value="strict-origin-when-cross-origin" />
    <add name="Permissions-Policy" value="camera=(), microphone=(), geolocation=()" />
    <add name="Content-Security-Policy" value="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; frame-ancestors 'self'; form-action 'self'; base-uri 'self'; object-src 'none'" />
  </customHeaders>
</httpProtocol>
```

- **Script inline sai para arquivo** (ex.: `public/tema.js` carregado no `index.html`): `script-src 'self'` sem nonce, porque o IIS estático não gera nonce.
- **404 de verdade**: a regra de reescrita para o `index.html` lista **só as rotas do app** (`^(?:|(?:login|dashboard|...)(?:/.*)?)$`) e um teste no CI falha se uma rota do `App.jsx` não estiver lá. Página de erro com `<httpErrors errorMode="Custom" existingResponse="Auto">` e `<error statusCode="404" path="404.html" responseMode="File" />`. **Não use `ExecuteURL`**: com página estática o IIS responde 200 e `/.env` volta a "existir".
- Tipos que o IIS não conhece (`.woff2`, `.webp`) em `<staticContent>` com `<remove>` + `<mimeMap>`; sem isso, 404, e com nosniff o navegador recusa.
- No `npm run dev` não há CSP (o Vite não lê o `web.config`): teste no DEV publicado.
- Exemplo da casa: Help Desk (`frontend/public/web.config`).

## FastAPI, Flask ou outra app atrás do IIS/httpPlatformHandler (ex.: Consultor)

- Cabeçalhos simples no nginx (snippet), CSP mínima pelo `map`. Se a app já manda `frame-ancestors` em alguma rota (página para embutir em outro site), o `map` respeita.
- HTML inteiro montado em string Python, com muito `onclick=`: comece pela **CSP só relatório no DEV** (`assets/nginx/csp-relatorio.conf`, só nas locations do DEV). Liste as origens externas que as telas usam e ponha na política. Só depois de zerar os avisos ela vira CSP de verdade.
- `StaticFiles` no Windows pega o tipo do arquivo do registro: com nosniff, confira no DEV que `.js` e `.css` saem com o tipo certo.
- Permissions-Policy: voz (`SpeechRecognition`) e foto (`capture=`) pedem `camera=(self), microphone=(self)`.
- Login unificado (SSO) entrou e sobrou senha compartilhada? Remova (variável, cabeçalho, telas de senha, testes), deixando a rota protegida **recusar sem sessão** mesmo que o middleware do SSO não rode. A variável sai do servidor só depois do deploy em produção (o código antigo não sobe sem ela).

## Ferramenta de terceiro (n8n, Grafana, Prometheus)

Não se mexe no código. Tudo é no nginx: cabeçalhos pelo snippet, interface só da rede interna/VPN, rotas que serviços de fora chamam (webhooks) abertas, `/metrics` fechado. Se a ferramenta exige `'unsafe-eval'` na CSP (o editor do n8n exige), é risco aceito: a restrição por rede cobre. Ver `nginx-vm.md`.
