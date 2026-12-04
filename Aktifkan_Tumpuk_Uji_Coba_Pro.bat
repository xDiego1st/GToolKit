@echo off
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
title Tumpuk Uji Coba Pro

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ terlebih dahulu.
  pause & exit /b 1
)

echo ============================================================
echo   Tumpuk Uji Coba Gratis Google AI Pro
echo ============================================================
echo.
echo   Yang dilakukan skrip ini:
echo     1. memindai semua SKU uji coba gratis Pro yang diketahui
echo     2. mengurutkan berdasarkan durasi ^(terpendek awal, terpanjang akhir^)
echo     3. membuka SATU checkout dengan semua uji coba ditumpuk
echo.
echo   TAGIHAN HARI INI: US$0.00
echo.
echo   Anda harus mengetuk [Berlangganan] DUA KALI secara manual.
echo   JANGAN putuskan koneksi internet saat "memproses".
echo ============================================================
echo.
echo --- Perangkat online ---
%PY% "pro_trials.py" --list-devices
echo.
echo Salin nomor seri yang diinginkan ^(contoh: 127.0.0.1:16448^)
set /p "SERIAL=Nomor Seri: "
if "%SERIAL%"=="" (
  echo.
  echo [X] Nomor seri wajib diisi jika beberapa perangkat online.
  pause & exit /b 1
)
echo.

%PY% "pro_trials.py" --serial %SERIAL%

echo.
pause
