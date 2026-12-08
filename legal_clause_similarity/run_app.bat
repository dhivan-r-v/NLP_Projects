@echo off
REM Start the Clause Similarity Engine at http://127.0.0.1:8003
cd /d "%~dp0"
venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8003
