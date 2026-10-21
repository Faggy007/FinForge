$ErrorActionPreference = "Stop"
$listeners = Get-NetTCPConnection -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue
if (-not $listeners) { Write-Host "Mocks are not running on port 8001."; exit 0 }
$listeners | ForEach-Object {
    $process = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
    if ($null -ne $process) { Stop-Process -Id $process.Id -Force; Write-Host "Mocks stopped: PID $($process.Id)." -ForegroundColor Green }
}
