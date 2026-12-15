# Abre o homelab. 1) Se a rede 10.10.20.x já responde, abre a homepage.
# 2) Se não, e estás em casa, oferece-se para criar a rota permanente (pede admin uma vez).
# 3) Se não der, abre túneis SSH para os serviços principais e uma página com os links.
$ErrorActionPreference = 'SilentlyContinue'
$Host.UI.RawUI.WindowTitle = 'Homelab'
$hostWifi = '192.168.1.245'
$homepage = 'http://10.10.20.120:3000'

function Test-Port($ip, $port, $ms = 800) {
    $c = New-Object Net.Sockets.TcpClient
    $ok = $c.BeginConnect($ip, $port, $null, $null).AsyncWaitHandle.WaitOne($ms) -and $c.Connected
    $c.Close(); return $ok
}

Write-Host "`n  Homelab`n" -ForegroundColor Cyan

if (Test-Port '10.10.20.120' 3000) {
    Write-Host '  Ligação direta OK. A abrir a homepage...' -ForegroundColor Green
    Start-Process $homepage; Start-Sleep 2; exit
}

if (Test-Port $hostWifi 22) {
    Write-Host '  O servidor está na rede, mas o PC não sabe chegar à rede 10.10.20.x.'
    $r = Read-Host '  Criar a rota permanente agora? Pede permissão de administrador uma única vez (S/n)'
    if ($r -notmatch '^[nN]') {
        Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList `
            "-NoProfile -Command route -p add 10.10.20.0 mask 255.255.255.0 $hostWifi metric 1"
        Start-Sleep 2
        if (Test-Port '10.10.20.120' 3000 2000) {
            Write-Host '  Rota criada. A abrir a homepage...' -ForegroundColor Green
            Start-Process $homepage; Start-Sleep 2; exit
        }
        Write-Host '  A rota não resolveu. Vou usar túneis SSH.' -ForegroundColor Yellow
    }
} else {
    Write-Host '  Não estou na rede de casa: vou usar túneis SSH pelo servidor.' -ForegroundColor Yellow
}

# --- Túneis SSH (porta local = porta do serviço)
$svc = [ordered]@{
    'Homepage'        = @('10.10.20.120', 3000)
    'Trocar GPU'      = @('10.10.20.120', 8099)
    'ComfyUI'         = @('10.10.20.101', 8188)
    'Chat (Open WebUI)' = @('10.10.20.102', 3010)
    'API do LLM'      = @('10.10.20.102', 8080)
    'Jellyfin'        = @('10.10.20.120', 8096)
    'Immich'          = @('10.10.20.120', 2283)
    'Seerr'           = @('10.10.20.120', 5055)
    'Vane (pesquisa IA)' = @('10.10.20.120', 3001)
    'Proxmox'         = @('10.10.20.100', 8006)
}
$sshArgs = @('-N', '-o', 'ExitOnForwardFailure=yes', '-o', 'ServerAliveInterval=30')
$rows = ''
foreach ($k in $svc.Keys) {
    $ip, $p = $svc[$k]
    $local = $p
    if ($k -like 'Chat*') { $p = 3000 }   # o Open WebUI usa a 3000, igual à homepage: localmente fica na 3010
    $sshArgs += @('-L', "$($local):$($ip):$($p)")
    $proto = if ($k -eq 'Proxmox') { 'https' } else { 'http' }
    $rows += "<li><a href='$($proto)://localhost:$local'>$k</a> <small>localhost:$local</small></li>"
}
$sshArgs += 'pvew'

$page = Join-Path $env:TEMP 'homelab-links.html'
@"
<!doctype html><meta charset=utf-8><title>Homelab (túnel)</title>
<style>body{font-family:system-ui;background:#0f172a;color:#e2e8f0;max-width:560px;margin:40px auto}
a{color:#93c5fd;font-size:20px}li{margin:10px 0}small{color:#64748b;margin-left:8px}</style>
<h1>Homelab via túnel SSH</h1><p>Mantém a janela do túnel aberta.</p><ul>$rows</ul>
"@ | Set-Content -Encoding UTF8 $page

Write-Host '  A abrir os túneis (fecha esta janela para os desligar)...'
$p = Start-Process ssh -ArgumentList $sshArgs -NoNewWindow -PassThru
Start-Sleep 3
if ($p.HasExited) { Write-Host '  Falhou: verifica se o servidor está ligado.' -ForegroundColor Red; Read-Host '  Enter para sair'; exit 1 }
Start-Process $page
Write-Host '  Túneis ativos. Links em homelab-links.html.' -ForegroundColor Green
$p.WaitForExit()
