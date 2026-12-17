# nginx da VM (proxy de todos os domínios)

A VM do nginx atende todos os domínios da empresa: um arquivo por domínio em `sites-enabled/` (uns são links para `sites-available/`, outros são o próprio arquivo), trechos reaproveitáveis em `/etc/nginx/snippets/`, `map` em `/etc/nginx/conf.d/`. **A skill não roda nada lá.** Gera os comandos, a pessoa roda com `sudo`, e a skill confere de fora. O projeto guarda uma cópia do vhost em `ops/nginx/` (é só registro: mudar o repositório não muda o servidor, e vice-versa).

Placeholders usados abaixo (troque antes de entregar os comandos): `<ARQUIVO>` (nome em `sites-enabled/`), `<UPSTREAM>` (endereço e porta da app), `<REDE_INTERNA>` e `<REDE_VPN>` (faixas em CIDR), `<CONTATO>` (e-mail do security.txt), `<DATA>` (aaaammdd).

## Armadilhas (todas aconteceram em dez/2026)

1. **`add_header` não se soma entre níveis.** Uma `location` com `add_header` próprio (ex.: `X-Robots-Tag`, `Cache-Control`, CORS) ignora todos os do `server`. Repita o `include` do snippet dentro dela.
2. **`sed -i` sem `--follow-symlinks`** troca o link de `sites-enabled/` por uma cópia solta, e o arquivo de `sites-available/` para de valer. Use sempre `--follow-symlinks`, ou edite o caminho real.
3. **Rodar a inclusão duas vezes duplica a linha** (e cada cabeçalho sai em dobro no próximo reload). Todo comando de inclusão termina com um `grep -c` e você diz quantas linhas tem que aparecer.
4. **O `sed` grava no disco antes do `nginx -t`.** Se o teste falhar, o servidor continua com a versão anterior na memória, mas o próximo reload (de qualquer mudança) falha. Desfaça antes de seguir.
5. **`server_tokens off` dentro de um `server` só vale para ele.** Ponha no bloco `http` do `nginx.conf` (no Ubuntu existe a linha comentada `# server_tokens off;`).
6. **Duas CSPs:** a app manda a dela e o nginx outra. Use o `map` (`assets/nginx/subdominio-csp.conf`): variável vazia = o nginx não envia o cabeçalho.
7. **App com cabeçalhos mais rígidos que o padrão** (CSP completa, Permissions-Policy toda fechada): não inclua o snippet, ele trocaria os dela pelos dele.
8. **Teste de bloqueio feito de dentro da rede passa** (DNS interno devolve IP privado, e o `allow` da rede interna libera). Teste de fora: celular no 4G, sem VPN.
9. **Varredura de robô no log não é serviço:** caminhos como `/pscan-...-nonexistent.txt`, `/.env`, `/wp-login.php`, `/form.html`, `POST /webhook` sem identificador. Um 200 em `/.env` numa SPA é a página inicial (mesmo tamanho em bytes), não vazamento.

## Levantamento (pedir à pessoa)

```bash
ls -l /etc/nginx/sites-enabled/; grep -nE "server_tokens|server_name|listen|add_header|include|location" /etc/nginx/nginx.conf /etc/nginx/sites-enabled/*
```

Com a saída: quais domínios têm `listen 443`, quais locations têm `add_header` próprio, se `server_tokens` está no `http`, o que já usa snippet.

## Modelos de comando

Entregue sempre um bloco por comando, nesta ordem, e diga o resultado esperado de cada `grep`.

**Backup** (antes de qualquer mudança):
```bash
sudo cp -a /etc/nginx /root/nginx-bak-<DATA>-<assunto>
```

**Versão escondida em todos os domínios:**
```bash
sudo sed -i 's/^\(\s*\)# server_tokens off;/\1server_tokens off;/' /etc/nginx/nginx.conf
grep -n 'server_tokens' /etc/nginx/nginx.conf
```

**Criar os arquivos** (`map` e snippet de `assets/nginx/`): `sudo tee <destino> > /dev/null <<'EOF' ... EOF`, com o conteúdo do modelo já preenchido. Sozinhos eles não mudam nada no ar.

**Antes de criar, veja se já existem** (`ls /etc/nginx/snippets/ /etc/nginx/conf.d/`). Desde dez/2026 a VM já tem `snippets/subdominio-seguranca.conf` e `conf.d/subdominio-csp.conf`, usados por vários domínios, com `camera=(self), microphone=(self), geolocation=(self)` (alguns sistemas usam foto). **Não sobrescreva**: só inclua. Domínio que precisa de algo diferente ganha um snippet próprio (`<app>-seguranca.conf`).

**Incluir o snippet nos `server` da porta 443 de um domínio:**
```bash
incluir() { sudo sed -i --follow-symlinks 's#^\( *\)listen 443\b.*#&\n\1include snippets/subdominio-seguranca.conf;#' "/etc/nginx/sites-enabled/$1" && grep -c 'subdominio-seguranca' "/etc/nginx/sites-enabled/$1"; }
incluir <ARQUIVO>
```
O `grep -c` deve dar o número de `server` com `listen 443` daquele arquivo (em geral 1). Location com `add_header` próprio precisa de mais um `sed` depois da linha do `add_header` dela.

**Recarregar** (sempre assim):
```bash
sudo nginx -t && sudo systemctl reload nginx
```

**Desfazer um domínio:**
```bash
sudo sed -i --follow-symlinks '/subdominio-seguranca/d' /etc/nginx/sites-enabled/<ARQUIVO> && sudo nginx -t && sudo systemctl reload nginx
```

Ordem para vários domínios: do mais simples ao mais sensível, um por vez, abrindo o site depois de cada reload. Ferramenta com login (n8n) e sistema ASP.NET por último; avise os responsáveis antes.

## HTTP para HTTPS

Antes, veja se algum serviço chama por `http://` (um POST que recebe 301 pode não ser repetido):
```bash
sudo zgrep -h -E '"(GET|POST|PUT) /' /var/log/nginx/access.log* | awk '{print $1, $6, $7}' | sort | uniq -c | sort -rn | head -20
```
Só robô (ver armadilha 9)? Troque o `server` da porta 80 pelo de `assets/nginx/http-para-https.conf` (`return 301` para o mesmo endereço com https), mantendo a `location ^~ /.well-known/acme-challenge/` (renovação do certificado) com o `root` que já existe.

## Acesso só da rede interna e da VPN

Para interface de ferramenta (n8n, Grafana) e rotas internas (`/metrics`, `/interno/`).

1. **Quem chama de fora?** No log do domínio, separando a rede interna:
   ```bash
   sudo zgrep -h -E '"(GET|POST|PUT) /' /var/log/nginx/<log-do-dominio>* | awk '$1 !~ /^<prefixo da rede interna>/ {print $1, $7}' | sed -E 's#(/[a-z-]+/[^/?]{0,12}).*#\1…#' | sort | uniq -c | sort -rn | head -20
   ```
   Em dez/2026 no n8n: Business Events do D365 (servidores da Microsoft), MicroSIP de casa e de filial, bot do Teams. Esses caminhos (`/webhook/`, `/webhook-waiting/`) ficam abertos; nenhum chamava `/form/`.
2. **Faixa da VPN:** peça para a pessoa entrar pela VPN de fora, abrir o site e rodar `sudo tail -3 <log> | awk '{print $1}'`.
3. **Prova de que o nginx vê o IP real** antes de depender disso: feche só o `/metrics` e peça o teste no 4G (tem que dar 403). Se abrir, há NAT no caminho e `allow`/`deny` não serve.
4. Monte o `server` com `assets/nginx/rede-interna.conf` e o padrão:
   ```nginx
   location ^~ /webhook/ { include snippets/<app>-proxy.conf; }          # aberto
   location / {
       include snippets/<app>-rede-interna.conf;                         # allow interna, VPN; deny all
       include snippets/<app>-proxy.conf;
   }
   location = /metrics { include snippets/<app>-rede-interna.conf; proxy_pass <UPSTREAM>; }
   ```
5. Depois do reload: de dentro, tudo abre; no 4G sem VPN, `/` dá 403 e o webhook dá a resposta da própria ferramenta; com VPN, abre. Confira no log que as chamadas de fora seguem com 200 (nunca 403).
6. Backup antes; desfazer = copiar o backup de volta. Webhook bloqueado enquanto durou o erro **não volta**: o D365 repete Business Event que falhou, uma chamada do MicroSIP não.

## robots.txt e security.txt pelo nginx

Quando a app não serve esses arquivos: `assets/nginx/publicos.conf` incluído **só** no `server` da porta 443 daquele domínio.

## CSP só relatório no DEV

Quando DEV e produção estão no mesmo vhost (`/dev/`): `assets/nginx/csp-relatorio.conf` incluído **só nas locations do DEV** (em geral logo depois do `add_header X-Robots-Tag` delas). Não bloqueia nada; o navegador avisa "[Report Only]" no Console.
