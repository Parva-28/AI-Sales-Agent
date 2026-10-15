<#
Runs KHOJ.AI from this PC on a phone — iPhone or Android, no app store and no Mac needed.

  powershell -ExecutionPolicy Bypass -File scripts/phone.ps1
  powershell -ExecutionPolicy Bypass -File scripts/phone.ps1 -Domain your-name.ngrok-free.app
  powershell -ExecutionPolicy Bypass -File scripts/phone.ps1 -Domain your-name.ngrok-free.app -Native

1. Opens a public HTTPS tunnel to port 8000: ngrok when it has your authtoken (the same
   address every run with -Domain, so a home-screen icon keeps working), otherwise a
   cloudflared quick tunnel (no account; a new address each run).
2. Builds the web app for one address: the backend serves the app and its API together,
   so there is one tunnel and no CORS. -Native also copies the app into the Android and
   iOS projects, pointed at this address (use it with -Domain, or the build stops working
   when the address changes).
3. Starts the backend in its own window with DEBUG=false — a public address must not
   accept unsigned Twilio or email webhooks — and with PUBLIC_BASE_URL and FRONTEND_URL set
   to the tunnel, so Twilio and texted booking links reach it too.
4. Prints the link. On the phone, open it, then add it to the home screen.

Close the backend and tunnel windows to stop. backend/.env is not changed.
#>
param(
    [string]$Domain = $env:NGROK_DOMAIN,
    [switch]$Native,
    [switch]$SkipBuild
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

function Find-Tool([string]$name, [string[]]$candidates) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    foreach ($c in $candidates) {
        $found = Get-ChildItem $c -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) { return $found.FullName }
    }
    return $null
}

function Wait-For([scriptblock]$check, [int]$seconds, [string]$what) {
    for ($i = 0; $i -lt $seconds; $i++) {
        $result = & $check
        if ($result) { return $result }
        Start-Sleep -Seconds 1
    }
    throw "Timed out waiting for $what."
}

if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 8000 is in use, probably by a backend that is already running. Stop it (Ctrl+C in its window), then run this again.'
}

$ngrok = Find-Tool 'ngrok' @("$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Ngrok.Ngrok*\ngrok.exe")
$cloudflared = Find-Tool 'cloudflared' @('C:\Program Files (x86)\cloudflared\cloudflared.exe', 'C:\Program Files\cloudflared\cloudflared.exe')
$ngrokConfig = Join-Path $env:LOCALAPPDATA 'ngrok\ngrok.yml'
$ngrokReady = $ngrok -and (Test-Path $ngrokConfig) -and (Select-String -Path $ngrokConfig -Pattern 'authtoken' -Quiet)
$logs = Join-Path $env:TEMP 'khoj-phone'
New-Item -ItemType Directory -Force $logs | Out-Null

# ── 1. Tunnel ──
# 127.0.0.1, not localhost: on Windows localhost can resolve to IPv6, where the backend is not listening.
if ($Domain -and -not $ngrokReady) {
    throw "-Domain needs ngrok with your authtoken. Run once: ngrok config add-authtoken <token from https://dashboard.ngrok.com/get-started/your-authtoken>"
}
if ($ngrokReady) {
    $ngrokArgs = @('http', '127.0.0.1:8000', '--log', (Join-Path $logs 'ngrok.log'))
    if ($Domain) { $ngrokArgs += "--url=https://$($Domain -replace '^https?://', '' -replace '/.*$', '')" }
    $tunnel = Start-Process $ngrok -ArgumentList $ngrokArgs -PassThru -WindowStyle Minimized
    $url = Wait-For {
        if ($tunnel.HasExited) { throw "ngrok stopped; see $logs\ngrok.log" }
        try { (Invoke-RestMethod 'http://127.0.0.1:4040/api/tunnels').tunnels | Where-Object proto -eq 'https' | Select-Object -First 1 -ExpandProperty public_url } catch { $null }
    } 30 'the ngrok address'
} elseif ($cloudflared) {
    $log = Join-Path $logs 'cloudflared.log'
    Remove-Item $log -ErrorAction SilentlyContinue
    $tunnel = Start-Process $cloudflared -ArgumentList 'tunnel', '--no-autoupdate', '--url', 'http://127.0.0.1:8000', '--logfile', $log -PassThru -WindowStyle Minimized
    $url = Wait-For {
        if ($tunnel.HasExited) { throw "cloudflared stopped; see $log" }
        if (Test-Path $log) {
            $m = Select-String -Path $log -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -First 1
            if ($m) { $m.Matches[0].Value }
        }
    } 60 'the cloudflared address'
    if ($Native) { Write-Warning 'A cloudflared address changes every run, so a -Native build stops working once this tunnel closes. Use ngrok with -Domain for a lasting phone build.' }
} else {
    throw 'No tunnel tool found. Install one: winget install Cloudflare.cloudflared   (or: winget install ngrok.ngrok)'
}
Write-Host "Tunnel: $url"

# ── 2. Build ──
if (-not $SkipBuild) {
    if ($Native) {
        $env:VITE_API_BASE_URL = "$url/api/v1"
        npm run build
        if ($LASTEXITCODE) { throw 'The web build for the native apps failed.' }
        npx cap sync
        if ($LASTEXITCODE) { throw 'npx cap sync failed.' }
    }
    # The build the backend serves calls its API on the same address, whatever the tunnel is.
    $env:VITE_API_BASE_URL = '/api/v1'
    npm run build
    if ($LASTEXITCODE) { throw 'The web build failed.' }
}

# ── 3. Backend ──
$backend = Join-Path $root 'backend'
$start = "Set-Location '$backend'; `$env:DEBUG = 'false'; `$env:PUBLIC_BASE_URL = '$url'; `$env:FRONTEND_URL = '$url'; " +
         ".\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList '-NoExit', '-Command', $start | Out-Null
Wait-For { try { (Invoke-RestMethod "$url/api/v1/health" -Headers @{ 'ngrok-skip-browser-warning' = '1' }).status } catch { $null } } 120 'the backend through the tunnel' | Out-Null

Write-Host ''
Write-Host "KHOJ.AI is live for your phone at:  $url" -ForegroundColor Green
Write-Host '  iPhone:  open it in Safari, then Share -> Add to Home Screen.'
Write-Host '  Android: open it in Chrome, then menu -> Add to Home screen (or Install app).'
if (-not $ngrokReady) { Write-Host '  This address changes every run. For one that stays the same, set up ngrok and use -Domain.' }
Write-Host '  Stop: close the backend window and the tunnel window.'
