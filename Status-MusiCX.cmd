@echo off
setlocal
cd /d "%~dp0"
python.exe -u musicx_launcher.py status
if errorlevel 1 (
  echo MusiCX - Status-Tabs konnten nicht geoeffnet werden.
  pause
  exit /b 1
)
