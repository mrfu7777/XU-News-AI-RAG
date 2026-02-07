# Windows 一键启动脚本（对应 start_dev.sh）
# 用法: 在项目根目录执行 .\start_dev.ps1  或  powershell -ExecutionPolicy Bypass -File start_dev.ps1

$ErrorActionPreference = "Stop"
$ROOT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ROOT_DIR

$BACKEND_PORT = 5001
$FRONTEND_PORT = 3000
$FRONTEND_PORT_ALT = 3001

$BACKEND_LOG = Join-Path $ROOT_DIR "backend\backend.log"
$FRONTEND_LOG = Join-Path $ROOT_DIR "frontend.log"

function Stop-ProcessOnPort {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
    if ($conn) {
        $pids = $conn.OwningProcess | Sort-Object -Unique
        foreach ($p in $pids) {
            Write-Host "Killing process on port $Port (PID: $p)..."
            Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
        }
    }
}

Write-Host "Stopping existing services..."
Stop-ProcessOnPort -Port $BACKEND_PORT
Stop-ProcessOnPort -Port $FRONTEND_PORT
Stop-ProcessOnPort -Port $FRONTEND_PORT_ALT

# 启动后端
$PYTHON_EXE = Join-Path $ROOT_DIR "backend\venv\Scripts\python.exe"
if (-not (Test-Path $PYTHON_EXE)) {
    Write-Host "Warning: Virtual environment not found at backend\venv. Using system python."
    $PYTHON_EXE = "python"
}

$backendApp = Join-Path $ROOT_DIR "backend\app.py"
Write-Host "Starting Backend..."
$env:PYTHONUNBUFFERED = "1"
$backendProc = Start-Process -FilePath $PYTHON_EXE -ArgumentList "-u", $backendApp `
    -WorkingDirectory (Join-Path $ROOT_DIR "backend") `
    -RedirectStandardOutput $BACKEND_LOG -RedirectStandardError $BACKEND_LOG `
    -PassThru -WindowStyle Hidden
Write-Host "Backend started (PID: $($backendProc.Id)). Logs: $BACKEND_LOG"

# 启动前端
Write-Host "Starting Frontend..."
$frontendDir = Join-Path $ROOT_DIR "frontend"
$frontendProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "npm run dev -- --host 0.0.0.0 --port 3000" `
    -WorkingDirectory $frontendDir `
    -RedirectStandardOutput $FRONTEND_LOG -RedirectStandardError $FRONTEND_LOG `
    -PassThru -WindowStyle Hidden
Write-Host "Frontend started (PID: $($frontendProc.Id)). Logs: $FRONTEND_LOG"

Write-Host ""
Write-Host "Services are starting up..."
Write-Host "Backend:  http://localhost:$BACKEND_PORT"
Write-Host "Frontend: http://localhost:$FRONTEND_PORT (or $FRONTEND_PORT_ALT)"
Write-Host ""
Write-Host "Tip: To stop services, run: Get-Process -Id $($backendProc.Id),$($frontendProc.Id) | Stop-Process"
