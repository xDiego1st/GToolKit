@echo off
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
title ProTrials TUI - Tumpuk Uji Coba Gratis Google AI Pro

set "BASE_PY="
for %%P in (py.exe) do if not defined BASE_PY if exist "%%~$PATH:P" set "BASE_PY=py -3"
if not defined BASE_PY for %%P in (python.exe) do if not defined BASE_PY if exist "%%~$PATH:P" set "BASE_PY=python"
if not defined BASE_PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ terlebih dahulu lalu centang "Add Python to PATH".
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [ProTrials] Membuat virtual environment ^(.venv^)...
  %BASE_PY% -m venv ".venv"
  if errorlevel 1 (
    echo [X] Gagal membuat virtual environment .venv.
    pause
    exit /b 1
  )
)

".venv\Scripts\python.exe" -c "import textual, rich, frida; assert int(frida.__version__.split('.')[0]) == 16" >nul 2>&1
if errorlevel 1 (
  echo [ProTrials] Memasang dependensi ^(frida 16.x, textual, rich^) ke .venv...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
  ".venv\Scripts\python.exe" -m pip install --force-reinstall "frida>=16,<17" -r "requirements.txt"
  if errorlevel 1 (
    echo.
    echo [X] Gagal memasang dependensi dari requirements.txt.
    echo     Periksa koneksi internet Anda lalu coba jalankan Buka_TUI.bat lagi.
    pause
    exit /b 1
  )
)

".venv\Scripts\python.exe" "pro_trials_tui.py" %*
if errorlevel 1 (
  echo.
  pause
)
