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

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$serviceRoot = Join-Path $projectRoot "stand"
$vendorRoot = Join-Path $serviceRoot ".vendor"
$requirements = Join-Path $serviceRoot "requirements.txt"
$runtimePython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

if (-not (Test-Path -LiteralPath $runtimePython)) { throw "Python runtime not found: $runtimePython" }
if (-not (Test-Path -LiteralPath (Join-Path $vendorRoot "fastapi"))) {
    Write-Host "Installing dependencies for stand..." -ForegroundColor Yellow
    & $runtimePython -m pip install --target $vendorRoot -r $requirements
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Stop-PortListener 8000
$env:PYTHONPATH = $vendorRoot
$env:MOCKS_BASE_URL = "http://127.0.0.1:8001"
Set-Location -LiteralPath $serviceRoot
Write-Host "Test stand:     http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "Mocks expected: http://127.0.0.1:8001" -ForegroundColor DarkCyan
& $runtimePython -m uvicorn app.main:app --host 127.0.0.1 --port 8000
