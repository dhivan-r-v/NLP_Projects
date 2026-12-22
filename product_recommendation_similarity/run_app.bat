@echo off
rem First run: creates the Python environment and installs the packages.
rem Later runs: starts the app straight away.
cd /d "%~dp0"

if not exist ".venv\installed.txt" (
    echo Setting up. This happens once and can take a few minutes.
    py -3.12 -m venv .venv || goto :failed
    .venv\Scripts\python.exe -m pip install -r requirements.txt || goto :failed
    echo done> ".venv\installed.txt"
)

echo Open http://localhost:8005 in your browser. Press Ctrl+C here to stop.
.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8005
goto :eof

:failed
echo Setup did not finish. Check that Python 3.12 is installed and that you are online.
pause
exit /b 1
