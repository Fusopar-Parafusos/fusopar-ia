# Verificação

## Script de fora (`scripts/verificar-cabecalhos.ps1`)

PowerShell 5.1 com o `curl.exe` do Windows. Só faz GET, sem seguir redirecionamento e sem login. Para cada endereço mostra obtido × esperado e grava JSON em `resultados\<domínio>\` **na pasta de onde é rodado** (rode de uma pasta do projeto ou do usuário, não da pasta do plugin); a execução seguinte compara com a anterior (antes × depois). Listas vão separadas por vírgula.

```powershell
powershell -ExecutionPolicy Bypass -File "<pasta da skill>\scripts\verificar-cabecalhos.ps1" -Base <endereço com https> -Caminhos "/,/login" -Publicos
powershell -ExecutionPolicy Bypass -File "<pasta da skill>\scripts\verificar-cabecalhos.ps1" -Base <...> -Restritos "/,/metrics" -Abertos "/webhook/verificacao" -PermissionsComSelf
```

Conferido em 17/12/2026 contra o Consultor (22 OK), o intelligence com `-Publicos` (25 OK) e o n8n restrito, de dentro (43 OK) e forçando `-Rede Externa` de dentro (falha nos restritos, como esperado).

- `-Caminhos`: telas e APIs públicas (cabeçalhos completos).
- `-Restritos`: só rede interna/VPN. O script descobre pelo DNS se está dentro (IP privado) e muda o esperado: dentro = abre; fora = 403. Force com `-Rede Interna|Externa`.
- `-Abertos`: rotas que serviços de fora chamam; esperado: nunca 403.
- Sempre testa também: HTTP → 301 para HTTPS, caminho inexistente (404), `/.env` (404), `robots.txt` e `security.txt` (com `-Publicos`).
- `-PermissionsComSelf`: aceita `camera=(self)`/`microphone=(self)` (sistema que usa voz ou foto).

Rode **antes** de mudar (guarde o resultado) e **depois** de cada deploy ou reload.

## Teste de fora da rede

Bloqueio por IP só se prova de fora: notebook no 4G do celular, sem VPN (o script detecta "Rede: EXTERNA"). No celular, abrir o endereço restrito tem que mostrar `403 Forbidden` com `nginx` sem versão.

## Navegador (o que o script não pega)

Com F12 → Console aberto, passe pelas telas principais **logado**, no DEV:

- `Refused to load/execute/connect ...` → a CSP bloqueou algo; libere só aquele endereço.
- `[Report Only] Refused ...` → fase só relatório; anote e mande para ajustar a política.
- `MIME type ... is not executable` / `strict MIME type checking` → nosniff pegou arquivo com tipo errado.
- `Permissions policy violation` → recurso (câmera, microfone) desligado que a tela usa.
- Teste também: login e logout, envio de arquivo/foto, voz, impressão, tela cheia, telas abertas em iframe.

## Resposta ao auditor

Tabela por item do parecer: feito (com a evidência do script), risco aceito (com o motivo: `style-src 'unsafe-inline'`, `unsafe-eval` de ferramenta de terceiro restrita por rede, SSO que exige licença) ou pendente (com quem decide).
