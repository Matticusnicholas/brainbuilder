@echo off
REM ============================================================
REM   BrainBuilder - one-time setup (Windows)
REM   Installs all dependencies, downloads AutoDock Vina, and
REM   prepares the brain-receptor docking panel.
REM ============================================================
setlocal
cd /d "%~dp0"

echo.
echo  ===========================================
echo    BrainBuilder  -  setup
echo  ===========================================
echo.

REM --- 1. backend Python dependencies --------------------------------
echo [1/4] Installing backend Python dependencies...
pushd backend
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo  ! pip install failed. Make sure Python 3.11+ is installed and on PATH.
  popd & goto :end
)

REM --- 2. AutoDock Vina (real GPU/CPU docking engine) -----------------
echo [2/4] Downloading AutoDock Vina engine...
if not exist bin mkdir bin
if not exist bin\vina.exe (
  curl -L -o bin\vina.exe "https://github.com/ccsb-scripps/AutoDock-Vina/releases/download/v1.2.5/vina_1.2.5_win.exe"
) else (
  echo       vina.exe already present, skipping.
)

REM --- 3. prepare the brain-receptor docking panel -------------------
echo [3/4] Preparing receptors (downloads PDB structures, builds grids)...
python scripts\prepare_receptors.py
popd

REM --- 4. frontend dependencies --------------------------------------
echo [4/4] Installing frontend dependencies...
pushd frontend
call npm install
popd

echo.
echo  ===========================================
echo    Setup complete!  Run  start.bat  to launch.
echo  ===========================================
echo.

:end
endlocal
