@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ProTrials TUI - Tumpuk Uji Coba Gratis Google AI Pro

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ terlebih dahulu.
  pause & exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [ProTrials] Membuat virtual environment ^(.venv^) dan memasang dependensi...
  %PY% -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
)

.venv\Scripts\python.exe "pro_trials_tui.py" %*
if errorlevel 1 pause
