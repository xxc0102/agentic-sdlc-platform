@echo off
setlocal

set "WSL_DISTRO=Ubuntu"
set "START_DIR=%~dp0"
set "START_CHAINLIT=true"
rem scripts/windows-start-agentic-sdlc.sh runs scripts/start-with-sub2api-codex.sh with START_CHAINLIT=true.
if "%START_DIR:~-1%"=="\" set "START_DIR=%START_DIR:~0,-1%"

where wt.exe >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    start "" wt.exe new-tab --title "Agentic SDLC Platform" wsl.exe -d %WSL_DISTRO% --cd "%START_DIR%" -- bash scripts/windows-start-agentic-sdlc.sh
) else (
    start "" cmd.exe /k wsl.exe -d %WSL_DISTRO% --cd "%START_DIR%" -- bash scripts/windows-start-agentic-sdlc.sh
)

echo Waiting for Agentic SDLC HTTP services...
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
  "$urls = @('http://127.0.0.1:8000/api/health','http://127.0.0.1:8501/auth/config','http://127.0.0.1:8233');" ^
  "$deadline = (Get-Date).AddMinutes(4);" ^
  "foreach ($url in $urls) {" ^
  "  $ready = $false;" ^
  "  while ((Get-Date) -lt $deadline) {" ^
  "    try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 $url | Out-Null; $ready = $true; break } catch { Start-Sleep -Seconds 2 }" ^
  "  }" ^
  "  if (-not $ready) { Write-Host ('Service not ready: ' + $url); exit 1 }" ^
  "}" ^
  "Write-Host 'Agentic SDLC HTTP services are ready.'"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Agentic SDLC did not become ready. Check the Windows Terminal tab for startup logs.
    pause
    endlocal
    exit /b 1
)

start "" "http://127.0.0.1:8000/console"
start "" "http://127.0.0.1:8501"
start "" "http://127.0.0.1:8233"

endlocal
