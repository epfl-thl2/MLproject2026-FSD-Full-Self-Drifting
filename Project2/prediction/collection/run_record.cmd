@echo off
setlocal
set "MANUAL_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%MANUAL_PYTHON%" set "MANUAL_PYTHON=python"
"%MANUAL_PYTHON%" "%~dp0record_lap.py" --from-countdown %*
set "MANUAL_EXIT=%ERRORLEVEL%"
echo.
echo Manual recording ended with exit code %MANUAL_EXIT%.
pause
exit /b %MANUAL_EXIT%
