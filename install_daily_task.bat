@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_daily_task.ps1"
if errorlevel 1 (
  echo.
  echo Task registration failed. See the message above.
  pause
  exit /b 1
)
echo.
pause
endlocal
