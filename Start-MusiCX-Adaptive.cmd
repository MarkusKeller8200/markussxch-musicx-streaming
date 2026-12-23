@echo off
setlocal
title MusiCX - Adaptiver Start
cd /d "%~dp0"
python.exe -u "%~dp0musicx_launcher.py" adaptive-tabs
if errorlevel 1 (
  echo MusiCX - Adaptiver Start fehlgeschlagen. Bitte Meldung oben pruefen.
  pause
  exit /b 1
)
exit /b 0
