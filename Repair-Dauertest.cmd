@echo off
setlocal
title MusiCX - Dauertest pruefen
cd /d "%~dp0"
python.exe -u "%~dp0musicx_launcher.py" repair-check
if errorlevel 1 (
  echo MusiCX - Dauertest nicht wiederhergestellt. Bitte Meldung oben pruefen.
  pause
  exit /b 1
)
exit /b 0
