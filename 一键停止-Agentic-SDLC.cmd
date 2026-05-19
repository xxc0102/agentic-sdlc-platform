@echo off
setlocal

set "WSL_DISTRO=Ubuntu"
set "START_DIR=%~dp0"
if "%START_DIR:~-1%"=="\" set "START_DIR=%START_DIR:~0,-1%"

wsl.exe -d %WSL_DISTRO% --cd "%START_DIR%" -- bash scripts/dev-stop.sh
pause

endlocal
