@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
echo Longhu Radar - live probability worker
echo Requires Python 3.14 and the packages in research\probability\requirements-live.txt
echo Keep this window open while using the live probability card.
echo.
py -3.14 research\probability\live_worker.py --interval 15
if errorlevel 1 (
  echo.
  echo Probability worker stopped or failed. See the message above.
  pause
)
endlocal
