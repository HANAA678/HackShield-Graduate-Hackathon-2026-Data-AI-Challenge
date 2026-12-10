@echo off
cd /d "%~dp0"
title VeriClaim
if exist .venv\Scripts\python.exe goto run
echo Premiere installation, une minute...
py -m venv .venv 2>nul || python -m venv .venv
if not exist .venv\Scripts\python.exe (echo Python est introuvable. Installez-le depuis python.org & pause & exit /b 1)
.venv\Scripts\python -m pip install -q -r requirements.txt
set /p IA=Installer aussi les modeles photo, audio et OCR ? C'est long. (O/N) 
if /i "%IA%"=="O" .venv\Scripts\python -m pip install -r requirements-ia.txt
:run
start "" cmd /c "timeout /t 6 >nul & start http://127.0.0.1:8000"
.venv\Scripts\python -m uvicorn backend.main:app
pause
