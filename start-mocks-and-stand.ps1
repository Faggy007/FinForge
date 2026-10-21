$ErrorActionPreference = "Stop"

function Stop-PortListener([int]$Port) {
    Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | ForEach-Object {
        $process = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
        if ($null -ne $process) {
            Write-Host "Stopping stale process $($process.ProcessName) (PID $($process.Id)) on port $Port..." -ForegroundColor Yellow
            Stop-Process -Id $process.Id -Force
        }
    }
}

function Ensure-Dependencies([string]$Python, [string]$Root) {
    $vendor = Join-Path $Root ".vendor"
    if (-not (Test-Path -LiteralPath (Join-Path $vendor "fastapi"))) {
        Write-Host "Installing dependencies in $Root..." -ForegroundColor Yellow
        & $Python -m pip install --target $vendor -r (Join-Path $Root "requirements.txt")
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    return $vendor
}

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$mocksRoot = Join-Path $projectRoot "mocks"
$standRoot = Join-Path $projectRoot "stand"
$runtimePython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path -LiteralPath $runtimePython)) { throw "Python runtime not found: $runtimePython" }

$mocksVendor = Ensure-Dependencies $runtimePython $mocksRoot
$standVendor = Ensure-Dependencies $runtimePython $standRoot
Stop-PortListener 8000
Stop-PortListener 8001

$mockProcess = $null
try {
    $mockProcess = Start-Process -FilePath $runtimePython `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001") `
        -WorkingDirectory $mocksRoot `
        -WindowStyle Hidden `
        -PassThru `
        -Environment @{ PYTHONPATH = $mocksVendor }

    $ready = $false
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        if ($mockProcess.HasExited) { throw "Mock server stopped during startup" }
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8001/health" -TimeoutSec 1
            if ($health.status -eq "ok") { $ready = $true; break }
        } catch { Start-Sleep -Milliseconds 250 }
    }
    if (-not $ready) { throw "Mock server did not become ready on port 8001" }

    Write-Host "Mock services: http://127.0.0.1:8001" -ForegroundColor Green
    Write-Host "Test stand:    http://127.0.0.1:8000" -ForegroundColor Cyan
    $env:PYTHONPATH = $standVendor
    $env:MOCKS_BASE_URL = "http://127.0.0.1:8001"
    Set-Location -LiteralPath $standRoot
    & $runtimePython -m uvicorn app.main:app --host 127.0.0.1 --port 8000
} finally {
    if ($null -ne $mockProcess -and -not $mockProcess.HasExited) { Stop-Process -Id $mockProcess.Id -Force }
    Stop-PortListener 8000
    Stop-PortListener 8001
}
