# Safely add or update a key in backend/.env — no hand-editing, nothing pasted into chat.
#
#   powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 TAVILY_API_KEY tvly-xxxxx
#   powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 -List
#
param(
    [Parameter(Position = 0)][string]$Name,
    [Parameter(Position = 1)][string]$Value,
    [switch]$List
)

$envPath = Join-Path $PSScriptRoot "..\backend\.env"
if (-not (Test-Path $envPath)) {
    $example = Join-Path $PSScriptRoot "..\backend\.env.example"
    Copy-Item $example $envPath
    Write-Host "Created backend/.env from .env.example"
}

$lines = @(Get-Content $envPath)

if ($List) {
    Write-Host "Keys currently set in backend/.env:" -ForegroundColor Cyan
    foreach ($line in $lines) {
        if ($line -match '^\s*([A-Z0-9_]+)\s*=\s*(.*)$') {
            $k = $Matches[1]; $v = $Matches[2].Trim()
            $state = if ($v -and $v -notmatch '^(your_|<)') { "set" } else { "empty" }
            $shown = if ($state -eq "set" -and $k -match 'KEY|TOKEN|SECRET|SID') {
                if ($v.Length -gt 6) { $v.Substring(0, 6) + "..." } else { "***" }
            } else { $v }
            "{0,-26} {1,-6} {2}" -f $k, $state, $shown
        }
    }
    exit 0
}

if (-not $Name -or -not $Value) {
    Write-Host "Usage: set-key.ps1 <KEY_NAME> <value>   |   set-key.ps1 -List" -ForegroundColor Yellow
    exit 1
}

$Name = $Name.ToUpper()
$Value = $Value.Trim().Trim('"').Trim("'")
$found = $false
$out = foreach ($line in $lines) {
    if ($line -match "^\s*$Name\s*=") { $found = $true; "$Name=$Value" } else { $line }
}
if (-not $found) { $out = $out + "$Name=$Value" }

Set-Content -Path $envPath -Value $out -Encoding utf8
Write-Host "$Name saved to backend/.env" -ForegroundColor Green
Write-Host "Restart the backend for it to take effect." -ForegroundColor DarkGray
