@echo off
setlocal
title MusiCX - Start
cd /d "%~dp0"
python.exe -u "%~dp0musicx_launcher.py" tabs
if errorlevel 1 (
  echo MusiCX - Start fehlgeschlagen. Bitte Meldung oben pruefen.
  pause
  exit /b 1
)
exit /b 0
