@echo off
setlocal
set "CURVE_PID_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%CURVE_PID_PYTHON%" set "CURVE_PID_PYTHON=python"
"%CURVE_PID_PYTHON%" "%~dp0launch_curve_pid.py" %*
set "CURVE_PID_EXIT=%ERRORLEVEL%"
echo.
echo Curve PID experiment ended with exit code %CURVE_PID_EXIT%.
pause
exit /b %CURVE_PID_EXIT%
