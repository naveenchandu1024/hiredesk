@echo off
cd /d "%~dp0"
echo Starting HireDesk backend...
echo.
echo Backend will be available at: http://localhost:8000
echo API docs at: http://localhost:8000/docs
echo.
.venv\Scripts\uvicorn server:app --reload --host 0.0.0.0 --port 8000
