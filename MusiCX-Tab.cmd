@echo off
setlocal
cd /d "%~dp0"
set "MUSICX_TAB=%~1"
title MusiCX - %MUSICX_TAB%
echo MusiCX - %MUSICX_TAB%
echo Arbeitsverzeichnis: "%CD%"
if /i "%~2"=="status" goto status
if /i "%MUSICX_TAB%"=="pilot" goto pilot
if /i "%MUSICX_TAB%"=="adaptive" goto adaptive
if /i "%MUSICX_TAB%"=="dashboard" goto dashboard
if /i "%MUSICX_TAB%"=="player" goto player
if /i "%MUSICX_TAB%"=="live_check" goto live_check
if /i "%MUSICX_TAB%"=="stream_probe" goto stream_probe
exit /b 1

:status
if /i "%MUSICX_TAB%"=="dashboard" python.exe -u musicx_launcher.py dashboard --watch
if /i "%MUSICX_TAB%"=="player" python.exe -u musicx_launcher.py player --watch
if errorlevel 1 goto failure
exit /b 0

:pilot
python.exe -u musicx_launcher.py pilot
if errorlevel 1 goto failure
echo Smart-Stream laeuft in Docker. Dieser Tab kann geschlossen werden.
goto finished

:adaptive
echo python pilot.py adaptive
python.exe -u pilot.py adaptive
if errorlevel 1 goto failure
exit /b 0

:dashboard
echo python dashboard.py
python.exe -u dashboard.py
if errorlevel 1 goto failure
exit /b 0

:player
echo python player.py
python.exe -u player.py
if errorlevel 1 goto failure
exit /b 0

:live_check
echo python live_check.py
python.exe -u live_check.py
if errorlevel 1 goto failure
goto finished

:stream_probe
if /i "%~2"=="resume" goto resume_probe
echo python stream_probe.py --count 10
python.exe -u stream_probe.py --count 10
if errorlevel 1 goto failure
goto finished

:resume_probe
echo python stream_probe.py --resume-latest
python.exe -u stream_probe.py --resume-latest
if errorlevel 1 goto failure

:finished
if exist "%LOCALAPPDATA%\MusiCX\pilot\%MUSICX_TAB%.stop" exit /b 0
pause
exit /b 0

:failure
echo MusiCX - %MUSICX_TAB% nicht erfolgreich beendet. Siehe Meldung oben.
pause
exit /b 1
