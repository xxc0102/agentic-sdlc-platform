@echo off
setlocal

set "WSL_DISTRO=Ubuntu"
set "START_DIR=%~dp0"
set "CODEX_SCRIPT=/home/xxc/bin/codex-remote-18317-terminal"
if "%START_DIR:~-1%"=="\" set "START_DIR=%START_DIR:~0,-1%"

where wt.exe >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    start "" wt.exe new-tab --title "Codex HK New" wsl.exe -d %WSL_DISTRO% --cd "%START_DIR%" -- "%CODEX_SCRIPT%"
) else (
    start "" cmd.exe /k wsl.exe -d %WSL_DISTRO% --cd "%START_DIR%" -- "%CODEX_SCRIPT%"
)

endlocal
