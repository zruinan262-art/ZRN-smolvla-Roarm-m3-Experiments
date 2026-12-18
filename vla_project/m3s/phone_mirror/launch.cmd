@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "M3PY=F:\VLA_Resources\Camera\CAM-001\Software\win-camera-env\Scripts\python.exe"
if not exist "%M3PY%" set "M3PY=%LocalAppData%\Python\pythoncore-3.14-64\python.exe"
if exist "%M3PY%" (
  "%M3PY%" -X utf8 -B "%~dp0receiver.py"
) else (
  py -3 -X utf8 -B "%~dp0receiver.py"
)
if errorlevel 1 pause
endlocal
