@echo off
setlocal
title MusiCX - Stop
python.exe -u "%~dp0musicx_launcher.py" stop
if errorlevel 1 (
  echo MusiCX - Stop fehlgeschlagen. Bitte Meldung oben pruefen.
  pause
  exit /b 1
)
echo MusiCX - Stop abgeschlossen. Dieses Fenster kann geschlossen werden.
pause
