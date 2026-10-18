@echo off
cd /d "%~dp0"
py -m venv .venv
if errorlevel 1 goto failed
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if errorlevel 1 goto failed
python run_demo.py
:failed
pause
