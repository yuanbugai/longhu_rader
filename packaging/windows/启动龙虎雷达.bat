@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
"%~dp0LonghuRadar.exe" --local
if errorlevel 1 (
  echo.
  echo The service stopped. See the message above.
  pause
)
endlocal
