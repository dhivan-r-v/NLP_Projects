@echo off
REM Start the NewsDesk editor app at http://127.0.0.1:8002
cd /d "%~dp0"
if not exist models\news_calibrator.pkl (
  echo Calibrating model confidence...
  .venv\Scripts\python.exe -m src.models.calibrate
)
.venv\Scripts\python.exe -m uvicorn src.api.app:app --port 8002
