@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import flask" 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m unittest -v
if errorlevel 1 goto failed
if not defined STACKSTEP_PORT set "STACKSTEP_PORT=5000"
echo Open http://127.0.0.1:%STACKSTEP_PORT% in your browser. Press Ctrl+C to stop.
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo StackStep could not start. Check the message above.
pause
exit /b 1
