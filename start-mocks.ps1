$ErrorActionPreference = "Stop"

function Stop-PortListener([int]$Port) {
    $listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($listener in $listeners) {
        $process = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
        if ($null -ne $process) {
            Write-Host "Stopping stale process $($process.ProcessName) (PID $($process.Id)) on port $Port..." -ForegroundColor Yellow
            Stop-Process -Id $process.Id -Force
        }
    }
}

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$serviceRoot = Join-Path $projectRoot "mocks"
$vendorRoot = Join-Path $serviceRoot ".vendor"
$requirements = Join-Path $serviceRoot "requirements.txt"
$runtimePython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

if (-not (Test-Path -LiteralPath $runtimePython)) { throw "Python runtime not found: $runtimePython" }
if (-not (Test-Path -LiteralPath (Join-Path $vendorRoot "fastapi"))) {
    Write-Host "Installing dependencies for mocks..." -ForegroundColor Yellow
    & $runtimePython -m pip install --target $vendorRoot -r $requirements
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Stop-PortListener 8001
$env:PYTHONPATH = $vendorRoot
Set-Location -LiteralPath $serviceRoot
Write-Host "Mock services: http://127.0.0.1:8001" -ForegroundColor Green
Write-Host "Mock OpenAPI:  http://127.0.0.1:8001/docs" -ForegroundColor Green
& $runtimePython -m uvicorn app.main:app --host 127.0.0.1 --port 8001
