#Requires -Version 5.1
<#
.SYNOPSIS
  Один запуск FinForge: моки (:8001) + backend (:8000) + frontend (:5173).
#>
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogDir = Join-Path $Root ".run"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Stop-PortListener([int]$Port) {
    Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object {
            $proc = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
            if ($null -ne $proc) {
                Write-Host "Освобождаю порт $Port (PID $($proc.Id), $($proc.ProcessName))..." -ForegroundColor Yellow
                Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
            }
        }
}

function Find-Python {
    foreach ($candidate in @("python", "py")) {
        try {
            $ver = & $candidate --version 2>&1
            if ($LASTEXITCODE -eq 0 -and "$ver" -match "Python 3\.(1[2-9]|[2-9]\d)") {
                return $candidate
            }
            if ($LASTEXITCODE -eq 0 -and "$ver" -match "Python 3\.") {
                return $candidate
            }
        } catch { }
    }
    throw "Нужен Python 3.12+. Установите с https://www.python.org/downloads/"
}

function Ensure-Venv([string]$Dir, [string]$Python) {
    $venvPython = Join-Path $Dir ".venv\Scripts\python.exe"
    if (-not (Test-Path $venvPython)) {
        Write-Host "Создаю venv в $Dir..." -ForegroundColor Yellow
        & $Python -m venv (Join-Path $Dir ".venv")
        if ($LASTEXITCODE -ne 0) { throw "Не удалось создать venv в $Dir" }
    }
    & $venvPython -m pip install -q -r (Join-Path $Dir "requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "pip install failed in $Dir" }
    return $venvPython
}

function Wait-Http([string]$Url, [string]$Name, [int]$Attempts = 40) {
    for ($i = 0; $i -lt $Attempts; $i++) {
        try {
            $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
            if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 500) { return }
        } catch { Start-Sleep -Milliseconds 400 }
    }
    throw "$Name не ответил на $Url"
}

Write-Host "`n=== FinForge: запуск стека ===" -ForegroundColor Cyan

$Python = Find-Python
Write-Host "Python: $(& $Python --version)"

Stop-PortListener 8001
Stop-PortListener 8000
Stop-PortListener 5173

$mocksPy = Ensure-Venv (Join-Path $Root "mocks") $Python
$backendPy = Ensure-Venv (Join-Path $Root "backend") $Python

$frontendDir = Join-Path $Root "frontend"
Push-Location $frontendDir
try {
    if (-not (Test-Path "node_modules")) {
        Write-Host "npm install (frontend)..." -ForegroundColor Yellow
        npm install
        if ($LASTEXITCODE -ne 0) { throw "npm install failed" }
    }
} finally {
    Pop-Location
}

$env:MOCKS_BASE_URL = "http://127.0.0.1:8001"
$env:MOCKS_SERVICE_TOKEN = "demo-service-token"

$mocksLog = Join-Path $LogDir "mocks.log"
$backendLog = Join-Path $LogDir "backend.log"
$frontendLog = Join-Path $LogDir "frontend.log"

$mocksProc = Start-Process -FilePath $mocksPy `
    -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001") `
    -WorkingDirectory (Join-Path $Root "mocks") `
    -RedirectStandardOutput $mocksLog `
    -RedirectStandardError $mocksLog `
    -WindowStyle Hidden `
    -PassThru

Wait-Http "http://127.0.0.1:8001/health" "Mocks"
Write-Host "✓ Моки     http://127.0.0.1:8001" -ForegroundColor Green

$backendProc = Start-Process -FilePath $backendPy `
    -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload") `
    -WorkingDirectory (Join-Path $Root "backend") `
    -RedirectStandardOutput $backendLog `
    -RedirectStandardError $backendLog `
    -WindowStyle Hidden `
    -PassThru

Wait-Http "http://127.0.0.1:8000/health" "Backend"
Write-Host "✓ Backend  http://127.0.0.1:8000" -ForegroundColor Green

$npmCmd = (Get-Command npm).Source
$frontendProc = Start-Process -FilePath $npmCmd `
    -ArgumentList @("run", "dev", "--", "--host", "127.0.0.1", "--port", "5173") `
    -WorkingDirectory $frontendDir `
    -RedirectStandardOutput $frontendLog `
    -RedirectStandardError $frontendLog `
    -WindowStyle Hidden `
    -PassThru

Wait-Http "http://127.0.0.1:5173/" "Frontend"
Write-Host "✓ Frontend http://127.0.0.1:5173" -ForegroundColor Green

@(
    @{ name = "mocks"; pid = $mocksProc.Id },
    @{ name = "backend"; pid = $backendProc.Id },
    @{ name = "frontend"; pid = $frontendProc.Id }
) | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $LogDir "pids.json")

Write-Host @"

Кабинет:     http://127.0.0.1:5173
API docs:    http://127.0.0.1:8000/docs
Mocks docs:  http://127.0.0.1:8001/docs
Логи:        $LogDir

Остановка:   .\stop-all.ps1
Демо:        кнопка «Разрыв (-860к ₽)» → 3 инструмента → овердрафт → код 1234

"@ -ForegroundColor Cyan
