@echo off
cd /d "%~dp0"
echo Starting SafeZone Disaster Management App...
echo Open http://127.0.0.1:5000 in your browser.
".venv\Scripts\python.exe" run.py
pause
