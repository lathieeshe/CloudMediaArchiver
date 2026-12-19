@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Install Python from https://www.python.org/downloads/ and try again.
  pause
  exit /b 1
)
py download.py
pause
