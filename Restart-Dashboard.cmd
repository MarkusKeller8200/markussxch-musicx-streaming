@echo off
setlocal
cd /d "%~dp0"
echo Nur das MusiCX-Dashboard wird neu gestartet.
python.exe -u musicx_launcher.py restart-dashboard
if errorlevel 1 (
  echo Bitte Meldung oben pruefen.
  pause
  exit /b 1
)
