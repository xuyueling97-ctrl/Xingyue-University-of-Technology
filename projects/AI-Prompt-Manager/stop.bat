@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   AI Prompt Manager V0.1.0 - Safe Stop
echo ==================================================

where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js not found in PATH. Cannot verify the running instance.
  pause
  exit /b 1
)

node "scripts\stop.mjs"
if errorlevel 1 (
  echo.
  echo [ERROR] AI Prompt Manager could not be stopped safely. See details above.
  pause
  exit /b 1
)

echo.
echo [OK] You can close this window.
endlocal
