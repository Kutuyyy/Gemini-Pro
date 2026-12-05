@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Pindai trial Pro saja

set "PY="
for %%P in (py.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=py -3"
if not defined PY for %%P in (python.exe) do if not defined PY if exist "%%~$PATH:P" set "PY=python"
if not defined PY ( echo [X] Python tidak ditemukan. & pause & exit /b 1 )

echo Pindai saja. Kasir tidak akan dibuka.
echo.
echo --- Perangkat online ---
%PY% "trial_pro.py" --list-devices
echo.
set /p "SERIAL=Serial: "
if "%SERIAL%"=="" ( echo. & echo [X] Serial wajib diisi. & pause & exit /b 1 )
echo.
%PY% "trial_pro.py" --scan --serial %SERIAL%
echo.
pause