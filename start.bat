@echo off
REM ============================================================
REM   BrainBuilder - one-click launcher (Windows)
REM   Runs setup automatically on first launch, then starts both
REM   servers (FastAPI backend + Next.js frontend) and opens the app.
REM ============================================================
setlocal
cd /d "%~dp0"

echo.
echo  ===========================================
echo    BrainBuilder  -  starting
echo  ===========================================
echo.

REM --- first-run setup check -----------------------------------------
REM If frontend deps, the Vina engine, or backend Python deps are
REM missing, run the full setup before launching.
set NEED_SETUP=0
if not exist "frontend\node_modules" set NEED_SETUP=1
if not exist "backend\bin\vina.exe" set NEED_SETUP=1
python -c "import fastapi, uvicorn, rdkit, meeko" 1>nul 2>nul
if errorlevel 1 set NEED_SETUP=1

if "%NEED_SETUP%"=="1" (
  echo  First run / missing dependencies detected - running setup...
  echo.
  call "%~dp0setup.bat"
)

REM --- launch backend (port 8000) ------------------------------------
echo [run] Backend  -^> http://localhost:8000
start "BrainBuilder API" cmd /k "cd backend && python -m uvicorn app.main:app --reload --port 8000"

REM --- launch frontend (port 3000) -----------------------------------
echo [run] Frontend -^> http://localhost:3000
start "BrainBuilder UI" cmd /k "cd frontend && npm run dev"

REM --- wait for servers, then open the browser ----------------------
echo.
echo  Waiting for servers to come up...
timeout /t 8 /nobreak >nul
start "" http://localhost:3000

echo.
echo  BrainBuilder is launching in two terminal windows.
echo  Close those windows (or press Ctrl+C in them) to stop the servers.
echo.
endlocal
