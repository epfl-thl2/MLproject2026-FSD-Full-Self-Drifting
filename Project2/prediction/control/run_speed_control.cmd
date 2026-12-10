@echo off
setlocal
set "CONTROL_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%CONTROL_PYTHON%" set "CONTROL_PYTHON=python"
"%CONTROL_PYTHON%" "%~dp0launch_minimap.py" --speed-control --laps 3 --max-seconds 1500 %*
set "CONTROL_EXIT=%ERRORLEVEL%"
echo.
echo Speed and yaw-rate control ended with exit code %CONTROL_EXIT%.
pause
exit /b %CONTROL_EXIT%
