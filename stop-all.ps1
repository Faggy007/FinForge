#Requires -Version 5.1
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogDir = Join-Path $Root ".run"
$PidFile = Join-Path $LogDir "pids.json"

function Stop-PortListener([int]$Port) {
    Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object {
            $proc = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
            if ($null -ne $proc) {
                Write-Host "Stop PID $($proc.Id) on :$Port ($($proc.ProcessName))" -ForegroundColor Yellow
                Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
            }
        }
}

if (Test-Path $PidFile) {
    try {
        $pids = Get-Content $PidFile -Raw | ConvertFrom-Json
        foreach ($item in @($pids)) {
            if ($item.pid) {
                Stop-Process -Id $item.pid -Force -ErrorAction SilentlyContinue
                Write-Host "Stopped $($item.name) PID $($item.pid)"
            }
        }
    } catch { }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

Stop-PortListener 5173
Stop-PortListener 8000
Stop-PortListener 8001
Write-Host "Стек FinForge остановлен." -ForegroundColor Green
