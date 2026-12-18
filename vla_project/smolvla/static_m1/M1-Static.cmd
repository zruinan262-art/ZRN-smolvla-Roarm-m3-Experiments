@echo off
setlocal
set "ROOT=F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\static\static-20261217T123105Z"
set "TEMP=%ROOT%\tmp"
set "TMP=%TEMP%"
set "PY=F:\VLA_Resources\Camera\CAM-001\Software\win-camera-env\Scripts\python.exe"
cd /d "%ROOT%\windows" || exit /b 1
"%PY%" -I -B -X utf8 "windows_static.py"
if errorlevel 1 pause
endlocal
