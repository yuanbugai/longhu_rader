@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo Python 3.10 or newer was not found in PATH.
  echo Install Python, then double-click start.bat again.
  echo.
  pause
  exit /b 1
)

python app.py
if errorlevel 1 (
  echo.
  echo The local service stopped with an error. See the message above.
  pause
)
endlocal
