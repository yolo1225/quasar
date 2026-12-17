@echo off
setlocal
set "PROJECT_ROOT=%~dp0"
set "BACKEND_DIR=%PROJECT_ROOT%fastApiUserTest"
set "FRONTEND_DIR=%PROJECT_ROOT%xhl_project"
set "BACKEND_SCRIPT=%TEMP%\bigtask03-backend-%RANDOM%-%RANDOM%.ps1"
set "FRONTEND_SCRIPT=%TEMP%\bigtask03-frontend-%RANDOM%-%RANDOM%.ps1"

if not exist "%BACKEND_DIR%\.venv\Scripts\python.exe" (
  echo [ERROR] Backend Python environment not found:
  echo         %BACKEND_DIR%\.venv\Scripts\python.exe
  echo Create the project virtual environment first.
  pause
  exit /b 1
)
if not exist "%FRONTEND_DIR%\package.json" (
  echo [ERROR] Frontend project not found: %FRONTEND_DIR%
  pause
  exit /b 1
)
if not exist "%BACKEND_DIR%\.env" (
  echo [ERROR] Backend configuration missing: %BACKEND_DIR%\.env
  echo Copy .env.example to .env and configure it first.
  pause
  exit /b 1
)
if not exist "%FRONTEND_DIR%\.env" (
  echo [ERROR] Frontend configuration missing: %FRONTEND_DIR%\.env
  echo Copy .env.example to .env and configure it first.
  pause
  exit /b 1
)

(
  echo $ErrorActionPreference = 'Continue'
  echo $backendDir = $env:BACKEND_DIR
  echo Set-Location -LiteralPath $backendDir
  echo $python = Join-Path $backendDir '.venv\Scripts\python.exe'
  echo Write-Host '=== BigTask03 FastAPI backend ===' -ForegroundColor Cyan
  echo Write-Host "Working directory: $backendDir"
  echo ^& $python config.py
  echo $configExit = $LASTEXITCODE
  echo if ^($configExit -ne 0^) { Write-Host '[ERROR] Fix the backend configuration before migrating.' -ForegroundColor Red; Read-Host 'Press Enter to close this window'; exit $configExit }
  echo Write-Host 'Applying SQLite migrations...'
  echo ^& $python -m alembic upgrade head
  echo $migrationExit = $LASTEXITCODE
  echo if ^($migrationExit -ne 0^) { Write-Host "[ERROR] Database migration failed with exit code $migrationExit" -ForegroundColor Red; Write-Host 'Fix the error above, then run: .\.venv\Scripts\python.exe -m alembic upgrade head'; Write-Host 'Backend was not started.' -ForegroundColor Yellow; Read-Host 'Press Enter to close this window'; exit $migrationExit }
  echo Write-Host 'Starting FastAPI on http://127.0.0.1:8000 ...'
  echo ^& $python main.py
  echo $serverExit = $LASTEXITCODE
  echo if ^($serverExit -ne 0^) { Write-Host "[ERROR] FastAPI stopped with exit code $serverExit" -ForegroundColor Red } else { Write-Host '[INFO] FastAPI stopped.' -ForegroundColor Yellow }
  echo Read-Host 'Press Enter to close this window'
) > "%BACKEND_SCRIPT%"

(
  echo $ErrorActionPreference = 'Continue'
  echo $frontendDir = $env:FRONTEND_DIR
  echo Set-Location -LiteralPath $frontendDir
  echo Write-Host '=== BigTask03 Quasar frontend ===' -ForegroundColor Cyan
  echo Write-Host "Working directory: $frontendDir"
  echo $node = Get-Command node.exe -ErrorAction SilentlyContinue
  echo if ^($node^) { ^& $node.Source --version }
  echo if ^(-not $node -or $LASTEXITCODE -ne 0^) { $nodeBin = 'D:\develop\nvm\v22.22.0'; if ^(Test-Path ^(Join-Path $nodeBin 'node.exe'^)^) { $env:PATH = "$nodeBin;$env:PATH" } }
  echo $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
  echo if ^(-not $npm^) { $nodeBin = 'D:\develop\nvm\v22.22.0'; if ^(Test-Path ^(Join-Path $nodeBin 'npm.cmd'^)^) { $env:PATH = "$nodeBin;$env:PATH"; $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue } }
  echo if ^(-not $npm^) { Write-Host '[ERROR] npm.cmd was not found on PATH.' -ForegroundColor Red; Write-Host 'Install Node.js or add its installation directory to PATH.'; Read-Host 'Press Enter to close this window'; exit 1 }
  echo Write-Host "Using npm: $($npm.Source)"
  echo Write-Host 'Starting Quasar development server...'
  echo ^& $npm.Source run dev
  echo $serverExit = $LASTEXITCODE
  echo if ^($serverExit -ne 0^) { Write-Host "[ERROR] Frontend stopped with exit code $serverExit" -ForegroundColor Red } else { Write-Host '[INFO] Frontend stopped.' -ForegroundColor Yellow }
  echo Read-Host 'Press Enter to close this window'
) > "%FRONTEND_SCRIPT%"

start "BigTask03 Backend" powershell.exe -NoExit -ExecutionPolicy Bypass -File "%BACKEND_SCRIPT%"
if errorlevel 1 (
  echo [ERROR] Failed to open backend terminal.
  pause
  exit /b 1
)
start "BigTask03 Frontend" powershell.exe -NoExit -ExecutionPolicy Bypass -File "%FRONTEND_SCRIPT%"
if errorlevel 1 (
  echo [ERROR] Failed to open frontend terminal.
  pause
  exit /b 1
)
echo Backend and frontend terminals have been opened.
echo Keep both terminals open while testing. Close them to stop the services.
exit /b 0
