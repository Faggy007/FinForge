$ErrorActionPreference = "Stop"
$stopped = @()
foreach ($port in 8000, 8001) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | ForEach-Object {
        $process = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
        if ($null -ne $process) {
            Stop-Process -Id $process.Id -Force
            $stopped += "port $port / PID $($process.Id)"
        }
    }
}
if ($stopped.Count -eq 0) { Write-Host "Stand and mocks are already stopped." }
else { Write-Host "Stopped: $($stopped -join ', ')." -ForegroundColor Green }
