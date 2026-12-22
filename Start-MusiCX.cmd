@echo off
setlocal
title MusiCX - Start
python.exe -u "%~dp0musicx_launcher.py" start
if errorlevel 1 (
  echo MusiCX - Start fehlgeschlagen. Bitte Meldung oben pruefen.
  pause
  exit /b 1
)
echo MusiCX - Start abgeschlossen. Dieses Fenster kann geschlossen werden.
pause
