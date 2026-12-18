@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "WSL=%SystemRoot%\System32\wsl.exe"
set "LOG=%~dp0WSL-Check.txt"
echo Windows / Ubuntu-22.04 interop check. No serial port or system changes.
if not exist "%WSL%" (
  echo Missing wsl.exe.
  if /i not "%~1"=="--inline" pause
  exit /b 1
)
set "W2L=FAILED"
set "L2W=SKIPPED"
set "LOOKUP=SKIPPED"
"%WSL%" --distribution Ubuntu-22.04 --exec /bin/sh -c "exit 33"
if not "%ERRORLEVEL%"=="33" goto report
set "W2L=OK"
set "L2W=FAILED"
"%WSL%" --distribution Ubuntu-22.04 --exec /bin/sh -c "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoLogo -NoProfile -NonInteractive -Command 'exit 44'"
if "%ERRORLEVEL%"=="44" set "L2W=OK"
set "LOOKUP=FAILED"
"%WSL%" --distribution Ubuntu-22.04 --exec /bin/sh -c "command -v powershell.exe && exit 55"
if "%ERRORLEVEL%"=="55" set "LOOKUP=OK"
:report
(
  echo WINDOWS_TO_UBUNTU=%W2L%
  echo UBUNTU_TO_POWERSHELL=%L2W%
  echo POWERSHELL_IN_PATH=%LOOKUP%
) > "%LOG%"
type "%LOG%"
echo Done. No reboot or settings changes.
if /i not "%~1"=="--inline" pause
endlocal
