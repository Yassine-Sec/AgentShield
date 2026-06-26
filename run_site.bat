@echo off
setlocal
title AgentShield v4.0 Launcher
color 0A

set "ROOT=%~dp0"
set "PYTHON_EXE="

if exist "%ROOT%.venv\Scripts\python.exe" set "PYTHON_EXE=%ROOT%.venv\Scripts\python.exe"
if not defined PYTHON_EXE if exist "C:\Users\lenovo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" set "PYTHON_EXE=C:\Users\lenovo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not defined PYTHON_EXE (
  where py >nul 2>nul
  if not errorlevel 1 set "PYTHON_EXE=py"
)
if not defined PYTHON_EXE (
  where python >nul 2>nul
  if not errorlevel 1 set "PYTHON_EXE=python"
)

echo ===================================================
echo      Shielding AI Agents - AgentShield v4.0
echo ===================================================
echo.

if not defined PYTHON_EXE (
  echo [ERROR] Python was not found.
  echo Create .venv or install Python, then run this launcher again.
  pause
  exit /b 1
)

echo Using Python: %PYTHON_EXE%
echo.

echo [1/3] Starting Backend API (FastAPI)...
start "AgentShield Backend" cmd /k "cd /d "%ROOT%" && "%PYTHON_EXE%" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

echo [2/3] Starting Async Worker (Celery)...
start "AgentShield Celery Worker" cmd /c "cd /d %~dp0 && celery -A app.celery_worker.celery_app worker --loglevel=info -P solo"

echo [3/3] Starting Frontend Portal (Vite)...
start "AgentShield Frontend" cmd /k "cd /d "%ROOT%frontend" && npm.cmd run dev"

echo.
echo Waiting for Backend API to answer /api/health...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ok=$false; for($i=0; $i -lt 30; $i++){ try { $r=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/api/health -TimeoutSec 2; if($r.StatusCode -eq 200){ $ok=$true; break } } catch { Start-Sleep -Seconds 1 } }; if(-not $ok){ exit 1 }"
if errorlevel 1 (
  echo.
  echo [WARN] Backend did not answer on http://127.0.0.1:8000/api/health yet.
  echo Check the "AgentShield Backend" window for the real error.
) else (
  echo Backend is running on http://127.0.0.1:8000
)

echo.
echo Opening AgentShield in your default browser...
start http://localhost:5173/

echo.
echo All systems launched. Keep the terminal windows open while working.
pause
