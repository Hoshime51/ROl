@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo Iniciando Valdeluz...
echo.
start http://localhost:5000
timeout /t 2 > nul
python server.py
pause
