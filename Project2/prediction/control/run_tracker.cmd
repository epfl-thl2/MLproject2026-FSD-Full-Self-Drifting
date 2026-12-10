@echo off
setlocal
set "TRACKER_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%TRACKER_PYTHON%" set "TRACKER_PYTHON=python"
"%TRACKER_PYTHON%" "%~dp0launch_tracker.py" %*
set "TRACKER_EXIT=%ERRORLEVEL%"
echo.
echo Experimental road tracking ended with exit code %TRACKER_EXIT%.
pause
exit /b %TRACKER_EXIT%
