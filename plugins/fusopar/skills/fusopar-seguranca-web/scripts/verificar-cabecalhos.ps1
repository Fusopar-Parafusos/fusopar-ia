#Requires -Version 5.1
<#
.SYNOPSIS
    Verificação de segurança web de um domínio, de fora (padrão Fusopar, dez/2026).
.DESCRIPTION
    Só GET, sem seguir redirecionamento e sem login. Mostra obtido x esperado por endereço, grava JSON em
    .\resultados\<rótulo>\ e compara com a execução anterior (antes x depois).
.PARAMETER Base         Endereço com https, sem barra no fim.
.PARAMETER Caminhos     Telas e APIs públicas (cabeçalhos completos).
.PARAMETER Restritos    Só rede interna/VPN: dentro deve abrir, fora deve dar 403.
.PARAMETER Abertos      Rotas que serviços de fora chamam (webhooks): nunca 403.
.PARAMETER Publicos     Também testa robots.txt e /.well-known/security.txt.
.PARAMETER PermissionsComSelf  Aceita camera=(self) e microphone=(self) (sistema com voz ou foto).
.PARAMETER Rede         Auto (pelo DNS: IP privado = dentro), Interna ou Externa.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\verificar-cabecalhos.ps1 -Base <https://dominio> -Caminhos "/","/login" -Publicos
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Base,
    [string[]]$Caminhos = @('/'),
    [string[]]$Restritos = @(),
    [string[]]$Abertos = @(),
    [switch]$Publicos,
    [switch]$PermissionsComSelf,
    [ValidateSet('Auto', 'Interna', 'Externa')][string]$Rede = 'Auto',
    [string]$Rotulo = '',
    [switch]$NaoSalvar
)
$ErrorActionPreference = 'Stop'
$curl = Join-Path $env:SystemRoot 'System32\curl.exe'
$Base = $Base.TrimEnd('/')
$hostBase = ([uri]$Base).Host
# Com -File, "/a","/b" chega como um texto só: separa pela vírgula.
function Split-Lista($l) { , @($l | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ }) }
$Caminhos = Split-Lista $Caminhos; $Restritos = Split-Lista $Restritos; $Abertos = Split-Lista $Abertos
if (-not $Rotulo) { $Rotulo = $hostBase }

$dentro = ($Rede -eq 'Interna')
if ($Rede -eq 'Auto') {
    try {
        $ips = @([Net.Dns]::GetHostAddresses($hostBase) | ForEach-Object { $_.IPAddressToString })
        $dentro = @($ips | Where-Object { $_ -match '^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)' }).Count -gt 0
    } catch { }
}
$Rotulo = $Rotulo + $(if ($Restritos.Count) { if ($dentro) { '-interna' } else { '-externa' } } else { '' })
$restritoFora = ($Restritos.Count -gt 0 -and -not $dentro -and $Restritos -contains '/')

function Invoke-Pedido([string]$Url) {
    $cab = [IO.Path]::GetTempFileName(); $corpo = [IO.Path]::GetTempFileName()
    try {
        $codigo = & $curl -s --max-time 20 -A 'verificacao-seguranca' -D $cab -o $corpo -w '%{http_code}' $Url
        if ($LASTEXITCODE -ne 0) { return $null }
        $lista = foreach ($l in (Get-Content $cab)) { if ($l -match '^([A-Za-z0-9-]+):\s*(.*)$') { [pscustomobject]@{ Nome = $matches[1]; Valor = $matches[2].Trim() } } }
        $texto = if ((Get-Item $corpo).Length) { [IO.File]::ReadAllText($corpo) } else { '' }
        [pscustomobject]@{ Status = [int]"$codigo"; Cab = @($lista); Corpo = $texto }
    } finally { Remove-Item $cab, $corpo -ErrorAction SilentlyContinue }
}
function Get-Valores($Resp, [string]$Nome) { , @($Resp.Cab | Where-Object { $_.Nome -eq $Nome } | ForEach-Object { $_.Valor }) }
function Format-Lista($v) { $v = @($v); if ($v.Count -eq 0) { '(ausente)' } else { $v -join ' | ' } }

$res = New-Object System.Collections.Generic.List[object]
function Add-R($Alvo, $Item, [bool]$Ok, $Obtido, $Esperado, [switch]$Aviso) {
    $st = if ($Ok) { 'OK' } elseif ($Aviso) { 'AVISO' } else { 'FALHA' }
    $res.Add([pscustomobject]@{ Alvo = $Alvo; Item = $Item; Status = $st; Obtido = "$Obtido"; Esperado = $Esperado })
}

function Test-Cabecalhos($Alvo, $R) {
    $hsts = Get-Valores $R 'Strict-Transport-Security'
    $idade = if ($hsts.Count -and $hsts[0] -match 'max-age\s*=\s*"?(\d+)') { [int64]$matches[1] } else { 0 }
    Add-R $Alvo 'HSTS' ($idade -ge 31536000) (Format-Lista $hsts) 'max-age=31536000; includeSubDomains'
    $csp = Get-Valores $R 'Content-Security-Policy'
    Add-R $Alvo 'CSP' ($csp.Count -eq 1) (Format-Lista $csp) "uma CSP, com pelo menos frame-ancestors 'self'"
    if ($csp.Count -eq 1 -and $csp[0] -match 'script-src') {
        $sc = ([regex]::Match($csp[0], 'script-src[^;]*')).Value
        Add-R $Alvo 'CSP sem script inline livre' ($sc -notmatch "'unsafe-inline'|'unsafe-eval'") $sc "script-src sem 'unsafe-inline' e sem 'unsafe-eval'" -Aviso
    }
    $xfo = Get-Valores $R 'X-Frame-Options'
    Add-R $Alvo 'X-Frame-Options / frame-ancestors' (($xfo -match '^(DENY|SAMEORIGIN)$').Count -gt 0 -or ($csp -join ' ') -match 'frame-ancestors') (Format-Lista $xfo) 'SAMEORIGIN ou frame-ancestors'
    $n = Get-Valores $R 'X-Content-Type-Options'
    Add-R $Alvo 'X-Content-Type-Options' (($n -join '') -eq 'nosniff') (Format-Lista $n) 'nosniff'
    $rp = Get-Valores $R 'Referrer-Policy'
    Add-R $Alvo 'Referrer-Policy' (($rp -join ',') -match '(strict-origin-when-cross-origin|no-referrer|same-origin|strict-origin)$') (Format-Lista $rp) 'strict-origin-when-cross-origin'
    $pp = (Get-Valores $R 'Permissions-Policy') -join ', '
    $v = if ($PermissionsComSelf) { '\((self)?\)' } else { '\(\)' }
    Add-R $Alvo 'Permissions-Policy' ($pp -match "camera=$v" -and $pp -match "microphone=$v" -and $pp -match 'geolocation=\((self)?\)') $pp 'camera=(), microphone=(), geolocation=() (ou (self) com -PermissionsComSelf)'
    $xpb = (Get-Valores $R 'X-Powered-By') + (Get-Valores $R 'X-AspNet-Version')
    Add-R $Alvo 'Sem X-Powered-By' ($xpb.Count -eq 0) (Format-Lista $xpb) 'ausente'
    $srv = Get-Valores $R 'Server'
    Add-R $Alvo 'Server sem versão' (@($srv | Where-Object { $_ -match '\d|\(' }).Count -eq 0) (Format-Lista $srv) 'sem número de versão'
    $rep = foreach ($c in 'Strict-Transport-Security', 'X-Frame-Options', 'X-Content-Type-Options', 'Referrer-Policy', 'Permissions-Policy') { if ((Get-Valores $R $c).Count -gt 1) { $c } }
    Add-R $Alvo 'Cabeçalhos repetidos' (@($rep).Count -eq 0) (Format-Lista $rep) 'nenhum repetido' -Aviso
}

# --- execução ---
Write-Host "`nVerificação de segurança: $Base" -ForegroundColor White
if ($Restritos.Count) { Write-Host $(if ($dentro) { 'Rede: INTERNA/VPN (restritos devem abrir; o bloqueio só se prova de fora, sem VPN)' } else { 'Rede: EXTERNA (restritos devem dar 403)' }) -ForegroundColor Yellow }

$todos = @($Caminhos | ForEach-Object { @{ C = $_; T = 'publico' } }) + @($Restritos | ForEach-Object { @{ C = $_; T = 'restrito' } }) + @($Abertos | ForEach-Object { @{ C = $_; T = 'aberto' } })
foreach ($a in $todos) {
    $r = Invoke-Pedido ($Base + $a.C)
    if (-not $r) { Add-R $a.C 'Resposta' $false 'sem resposta' 'resposta HTTP'; continue }
    if ($a.T -eq 'restrito') {
        $ok = if ($dentro) { $r.Status -ne 403 } else { $r.Status -eq 403 }
        Add-R $a.C 'Acesso só rede interna/VPN' $ok "HTTP $($r.Status)" $(if ($dentro) { 'abre aqui; de fora deve dar 403' } else { '403' })
    }
    if ($a.T -eq 'aberto') { Add-R $a.C 'Aberto para serviços de fora' ($r.Status -ne 403) "HTTP $($r.Status)" 'nunca 403 do nginx' }
    Test-Cabecalhos $a.C $r
}
# HTTP -> HTTPS
$r = Invoke-Pedido ("http://$hostBase/verificacao?a=1")
if ($r) {
    $loc = (Get-Valores $r 'Location') -join ''
    Add-R 'http://' 'Redireciona para HTTPS' (($r.Status -in 301, 308) -and $loc -like 'https://*verificacao?a=1') "HTTP $($r.Status) $loc" '301/308 para https, mesmo caminho'
}
# caminhos que não existem
$raizRestritaDentro = ($Restritos -contains '/' -and $dentro)
foreach ($c in "/verificacao-inexistente-$(Get-Random).txt", '/.env', '/wp-login.php') {
    $r = Invoke-Pedido ($Base + $c)
    if (-not $r) { continue }
    if ($raizRestritaDentro) {
        # Aplicação de terceiro restrita por rede: de dentro ela responde o que quiser; de fora tem que dar 403.
        Add-R $c 'Caminho inexistente' ($r.Status -ne 500) "HTTP $($r.Status) (rede interna: a ferramenta responde)" '403 quando testado de fora, sem VPN' -Aviso
    }
    elseif ($restritoFora) { Add-R $c 'Caminho inexistente' ($r.Status -eq 403) "HTTP $($r.Status)" '403 (só rede interna/VPN)' }
    else { Add-R $c 'Caminho inexistente' ($r.Status -in 401, 403, 404, 410) "HTTP $($r.Status)" '404 (ou 401/403 de sistema com login), nunca 200 com a página do app' }
}
if ($Publicos) {
    $r = Invoke-Pedido "$Base/robots.txt"
    Add-R '/robots.txt' 'robots.txt' ($r -and $r.Status -eq 200 -and $r.Corpo -match '(?im)^\s*Disallow:\s*/\s*$') "HTTP $($r.Status)" '200 com Disallow: /'
    $r = Invoke-Pedido "$Base/.well-known/security.txt"
    $exp = if ($r -and $r.Corpo -match '(?im)^Expires:\s*(\S+)') { try { [datetime]$matches[1] } catch { $null } } else { $null }
    $ok = $r -and $r.Status -eq 200 -and $r.Corpo -match '(?im)^Contact:\s*\S' -and $exp -and $exp -gt (Get-Date)
    Add-R '/.well-known/security.txt' 'security.txt' $ok "HTTP $($r.Status), Expires $exp" '200 com Contact e Expires no futuro (renovar antes de vencer)'
    if ($exp -and $exp -lt (Get-Date).AddDays(30)) { Add-R '/.well-known/security.txt' 'security.txt vence em menos de 30 dias' $false "$exp" 'renovar o Expires' -Aviso }
}

# --- saída, gravação e comparação ---
$cor = @{ OK = 'Green'; FALHA = 'Red'; AVISO = 'Yellow' }
foreach ($g in ($res | Group-Object Alvo)) {
    Write-Host "`n-- $($g.Name)"
    foreach ($x in $g.Group) {
        Write-Host ("  [{0,-5}] {1}" -f $x.Status, $x.Item) -ForegroundColor $cor[$x.Status]
        if ($x.Status -ne 'OK') { Write-Host "          obtido:   $($x.Obtido)"; Write-Host "          esperado: $($x.Esperado)" }
    }
}
$cont = $res | Group-Object Status | ForEach-Object { "$($_.Count) $($_.Name)" }
Write-Host "`nTotal: $($cont -join ', ')" -ForegroundColor White

$pasta = Join-Path (Join-Path (Get-Location).Path 'resultados') $Rotulo   # na pasta de onde se roda
$anterior = if (Test-Path $pasta) { Get-ChildItem $pasta -Filter '*.json' | Sort-Object Name | Select-Object -Last 1 } else { $null }
if ($anterior) {
    $antes = @{}; (Get-Content $anterior.FullName -Raw -Encoding UTF8 | ConvertFrom-Json) | ForEach-Object { $antes["$($_.Alvo)|$($_.Item)"] = $_.Status }
    $mud = foreach ($x in $res) { $k = "$($x.Alvo)|$($x.Item)"; if ($antes.ContainsKey($k) -and $antes[$k] -ne $x.Status) { "  $($x.Alvo) / $($x.Item): $($antes[$k]) -> $($x.Status)" } }
    Write-Host "`nMudou desde $($anterior.Name):" -ForegroundColor Cyan
    if ($mud) { $mud | ForEach-Object { Write-Host $_ } } else { Write-Host '  nada' }
}
if (-not $NaoSalvar) {
    New-Item -ItemType Directory -Force $pasta | Out-Null
    $arq = Join-Path $pasta ("verificacao-{0}.json" -f (Get-Date -Format 'yyyy-MM-dd_HHmmss'))
    $res | ConvertTo-Json -Depth 3 | Out-File -Encoding utf8 $arq
    Write-Host "Resultado salvo em: $arq"
}
