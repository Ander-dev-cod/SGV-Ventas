@echo off
cd /d "%~dp0"
set "PY=..\.venv\Scripts\python.exe"
if exist "%PY%" goto run
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" python -m venv .venv
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto err
:run
"%PY%" app.py
if not errorlevel 1 exit /b
:err
pause
