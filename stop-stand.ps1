$ErrorActionPreference = "Stop"
$listeners = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if (-not $listeners) { Write-Host "Stand is not running on port 8000."; exit 0 }
$listeners | ForEach-Object {
    $process = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
    if ($null -ne $process) { Stop-Process -Id $process.Id -Force; Write-Host "Stand stopped: PID $($process.Id)." -ForegroundColor Green }
}
