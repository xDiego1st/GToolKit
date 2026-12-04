@echo off
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
title Pindai uji coba gratis Pro saja

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY ( echo [X] Python tidak ditemukan. & pause & exit /b 1 )

echo Hanya memindai. Halaman checkout tidak akan dibuka.
echo.
echo --- Perangkat online ---
%PY% "pro_trials.py" --list-devices
echo.
set /p "SERIAL=Nomor Seri: "
if "%SERIAL%"=="" ( echo. & echo [X] Nomor seri wajib diisi. & pause & exit /b 1 )
echo.
%PY% "pro_trials.py" --scan --serial %SERIAL%
echo.
pause
