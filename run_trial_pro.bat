@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Tumpukan trial Pro

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.9+ dulu.
  pause & exit /b 1
)

echo ============================================================
echo   Trial Pro gratis bertumpuk (Google AI Pro)
echo ============================================================
echo.
echo   Yang dikerjakan skrip ini:
echo     1. pindai semua SKU trial Pro gratis yang dikenal
echo     2. urutkan menurut durasi (pendek dulu, panjang terakhir)
echo     3. buka SATU kasir dengan semuanya sudah terpilih
echo.
echo   TAGIHAN HARI INI: US$0.00
echo.
echo   Tuan harus menekan [Langganan] DUA KALI dengan tangan.
echo   JANGAN putus jaringan saat "sedang diproses".
echo ============================================================
echo.
echo --- Perangkat online ---
%PY% "trial_pro.py" --list-devices
echo.
echo Salin serial yang mau dipakai (contoh 127.0.0.1:16416)
set /p "SERIAL=Serial: "
if "%SERIAL%"=="" (
  echo.
  echo [X] Serial wajib diisi kalau ada lebih dari satu perangkat online.
  pause & exit /b 1
)
echo.

%PY% "trial_pro.py" --serial %SERIAL%

echo.
pause