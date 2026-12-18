@echo off
setlocal
chcp 65001 >nul
set "ROOT=F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\static\rx-20261217T130004Z"
set "PY=F:\VLA_Resources\Camera\CAM-001\Software\win-camera-env\Scripts\python.exe"
cd /d "%ROOT%\windows" || exit /b 1
"%PY%" -I -B -X utf8 "windows_rx.py"
pause
endlocal
