@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo Project virtual environment was not found at .venv\Scripts\python.exe
  echo Open PowerShell in this folder and run: py -m venv .venv
  echo Then run: .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)

start "Explore India - Server" /D "%~dp0" "%PYTHON%" -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8000/"
endlocal
