# Checklist de segurança web Fusopar

Cada item: **o que é**, **por que** (o que o auditor aponta quando falta), **onde se corrige** e **como provar**. "nginx" é o nginx da VM que atende todos os domínios; "app" é a aplicação. Diagnóstico: marque `OK`, `FALTA`, `PARCIAL` ou `NÃO SE APLICA`, sempre com a evidência.

## A. Transporte e identificação do servidor

| # | Item | Por quê | Onde | Prova |
|---|---|---|---|---|
| A1 | HTTP responde 301 para `https://` (caminho e parâmetros mantidos) | quem digita sem o "s" navega sem criptografia | nginx, `server` da porta 80 de `assets/nginx/http-para-https.conf` (mantém a location do `acme-challenge`) | o script testa `http://` com caminho e parâmetro: 301 para o mesmo endereço com `https://` |
| A2 | HSTS `max-age=31536000; includeSubDomains` | sem ele, o primeiro acesso pode ser desviado para HTTP | nginx (snippet) ou app | cabeçalho presente, 1 ano ou mais. `includeSubDomains` só vale para subendereços **daquele** host, não para o domínio da empresa |
| A3 | `Server` sem versão | versão à mostra facilita achar falha conhecida | nginx: `server_tokens off;` no bloco `http` do `nginx.conf` (vale para todos os domínios); IIS direto: `removeServerHeader` | `Server: nginx`, sem número, inclusive na página de erro 404/403 |
| A4 | Sem `X-Powered-By` (Express, Next.js, ASP.NET, ARR) nem `X-AspNet-Version` | anuncia a tecnologia | app (`app.disable('x-powered-by')`, `poweredByHeader: false`, `<remove name="X-Powered-By" />`) e nginx (`proxy_hide_header`) | cabeçalho ausente |

## B. Cabeçalhos do navegador

| # | Item | Por quê | Onde | Prova |
|---|---|---|---|---|
| B1 | `X-Frame-Options: SAMEORIGIN` e CSP `frame-ancestors 'self'` | clickjacking: outro site abre o sistema num iframe | nginx (snippet) ou app | os dois presentes. Página feita para ser embutida em outro site: `frame-ancestors` com aquele site, só naquela rota |
| B2 | `X-Content-Type-Options: nosniff` | o navegador não "adivinha" o tipo e não executa o que não é script | nginx ou app | presente. **Risco:** arquivo estático servido com tipo errado para de funcionar (IIS sem `mimeMap` de `.woff2`/`.webp`; FastAPI `StaticFiles` no Windows pega o tipo do registro). Abra as telas com F12 e procure "MIME type" |
| B3 | `Referrer-Policy: strict-origin-when-cross-origin` | não vaza caminho e parâmetros para outros sites | nginx ou app | presente |
| B4 | `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()` | recurso do navegador que o sistema não usa fica desligado | nginx ou app | presente. **Antes** procure no código `getUserMedia`, `SpeechRecognition`, `capture=`, `geolocation`: se usa, troque `()` por `(self)` naquele recurso. Não ponha `fullscreen=()` se alguma tela usa tela cheia |
| B5 | Uma CSP só por resposta | duas CSPs se somam e confundem a auditoria | nginx com o `map` de `assets/nginx/subdominio-csp.conf`: a mínima só entra quando a app não mandou a dela | "1 CSP" no script |
| B6 | Cada cabeçalho uma vez só | app e nginx mandando o mesmo, às vezes com valores diferentes | uma camada só; no nginx, `proxy_hide_header` do que a app manda | nenhum repetido |
| B7 | `Cache-Control: no-store` em tela com dado de sessão | página com dado pessoal não fica em cache de proxy ou do navegador | app (Next.js: `export const dynamic = 'force-dynamic'` na página que estava estática) | `no-store`, sem `s-maxage` |

## C. CSP completa (na aplicação)

| # | Item | Por quê | Prova |
|---|---|---|---|
| C1 | `default-src 'self'`, `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'self'` | base mínima | política no cabeçalho |
| C2 | `script-src` **sem `'unsafe-inline'`** e sem `'unsafe-eval'` em produção | é o que barra script injetado (XSS) | script inline só com nonce (Next.js) ou movido para arquivo `.js` (site estático); F12 sem "Refused to execute inline script" |
| C3 | `img-src 'self' data: blob:` (sem `https:` nem `*`) | imagem de qualquer site permite pixel de rastreio e vazamento de dado pela URL (recomendação do auditor, dez/2026) | foto de outro site não carrega; se precisar, libere só o domínio da empresa |
| C4 | `connect-src` e `frame-src` só com o necessário | só o login da Microsoft (MSAL: token por `fetch` e renovação em iframe oculto, host `login.microsoftonline.com`), fontes do Google se usar, e o próprio site | F12 sem "Refused to connect" |
| C5 | `style-src 'self' 'unsafe-inline'` | **risco aceito**: React com `style=`, Radix, TipTap e Quill criam estilo inline; o risco de estilo é bem menor que o de script. Escreva isso na resposta ao auditor | — |
| C6 | Muito script inline (atributos `onclick=`, HTML montado em string)? Primeiro `Content-Security-Policy-Report-Only` **só no DEV** | descobre o que quebraria sem quebrar nada | F12 mostra "[Report Only]"; quando zerar, vira CSP de verdade (DEV, depois produção) |

## D. Respostas e caminhos

| # | Item | Por quê | Onde | Prova |
|---|---|---|---|---|
| D1 | Caminho inexistente dá **404** (não 200 com a página do app) | `/.env` e `/wp-login.php` respondendo 200 parecem existir e escondem varredura nos logs | IIS: regra de reescrita só com as rotas do app + `httpErrors` com `responseMode="File"`; Express: 404 em JSON; nginx de app de terceiro: ver D4 | o script testa um caminho aleatório, `/.env` e `/wp-login.php`: 404 (401/403 em sistema com login ou restrito) |
| D2 | Página de erro sem versão e sem tecnologia | idem A3 | IIS: `404.html` próprio | olhar o corpo do 404 |
| D3 | `robots.txt` com `Disallow: /` e `/.well-known/security.txt` (RFC 9116: `Contact`, `Expires`, `Canonical`) | sistema interno não deve ser indexado; quem achar falha sabe a quem avisar | arquivo no `public/` da app ou `location` no nginx (`assets/nginx/publicos.conf`) | 200 com o conteúdo. **`Expires` no máximo 1 ano à frente: anote a data de renovar no CLAUDE.md** |
| D4 | Interface de ferramenta de terceiro (n8n, Grafana, Prometheus) e rotas internas (`/metrics`, `/interno/`) **só da rede interna/VPN** | tela de login aberta para a internet é alvo; métricas vazam informação | nginx: `allow`/`deny` (`assets/nginx/rede-interna.conf`), deixando abertas só as rotas que serviços de fora chamam (ex.: `/webhook/`) | de fora, sem VPN: 403; webhook: resposta da própria ferramenta. Ver `nginx-vm.md` |

## E. Sessão e dados

| # | Item | Por quê | Onde | Prova |
|---|---|---|---|---|
| E1 | Sessão em cookie `HttpOnly; Secure; SameSite=Lax` (ou `Strict`), prefixo `__Host-` quando der, validade curta | JavaScript (e XSS) não lê o token | app | `Set-Cookie` com as flags; nada de token no `localStorage` |
| E2 | Login Microsoft com PKCE (`code_challenge_method=S256`) e `state` | evita roubo do código de autorização | app | o endereço de login tem `code_challenge` |
| E3 | CSRF: ação que grava (POST/PUT/PATCH/DELETE) só com `Sec-Fetch-Site: same-origin` (ou `Origin` conhecido) | com cookie, todo subdomínio da empresa conta como "mesmo site" | app | POST com `Sec-Fetch-Site: cross-site` → 403 |
| E4 | Nada de token na URL (`?token=`) | URL fica em log, histórico e `Referer` | app: anexo baixado com o token no cabeçalho e mostrado por `blob:` | o backend recusa `?token=` |
| E5 | Anexo de tipo ativo (HTML, SVG, XML) sai sempre como download | abrir no navegador executaria script no domínio do sistema | app (`Content-Disposition: attachment`) | — |
| E6 | CORS fechado; liberar origem só por variável de ambiente | API chamável do navegador por qualquer site | app | `Access-Control-Allow-Origin` ausente para origem de fora |
| E7 | HTML vindo de fora (e-mail, outro sistema) passa por DOMPurify antes de ir para a tela | XSS armazenado | app | — |
| E8 | Logout invalida a sessão no servidor; usuário inativo perde o acesso no pedido seguinte | token copiado continua valendo | app (lista de sessões encerradas, usuário relido do banco) | token antigo depois de sair → 401 |
| E9 | Chave de API para outros sistemas com rotação ("nova,antiga") e limite por minuto | chave vazada não para tudo; força bruta | app | — |
| E10 | Autenticação antiga (senha compartilhada, cabeçalho legado) removida depois do SSO, com falha fechada | código morto que ainda aceitaria uma senha conhecida por muitos | app; a variável sai do servidor só **depois** que o código novo está em produção | teste: rota protegida sem sessão → 401, mesmo com o cabeçalho antigo |

## F. Fora do código

| # | Item | Onde |
|---|---|---|
| F1 | Ferramenta de terceiro atualizada (n8n tem histórico de falhas críticas) e MFA em todas as contas | quem administra a ferramenta; SSO no n8n exige licença paga, a restrição por rede cobre o mesmo risco |
| F2 | Subdomínio no DNS que não responde mais | TI: remover do DNS |
| F3 | Servidor fora da VM do nginx (IIS direto, outra VM) | cabeçalhos no próprio servidor (`web.config` do site no IIS) |
