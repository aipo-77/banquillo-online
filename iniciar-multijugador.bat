@echo off
chcp 65001 >nul
title Banquillo - servidor multijugador
cd /d "%~dp0"
python --version >nul 2>&1
if %errorlevel%==0 (
  python server.py
  goto fin
)
py --version >nul 2>&1
if %errorlevel%==0 (
  py server.py
  goto fin
)
echo.
echo  No encuentro Python. Instalalo desde https://www.python.org/downloads/
echo  y marca la casilla "Add python.exe to PATH". Despues vuelve a abrir este archivo.
start https://www.python.org/downloads/
:fin
pause
