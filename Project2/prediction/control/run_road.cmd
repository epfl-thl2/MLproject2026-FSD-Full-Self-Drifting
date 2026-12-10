@echo off
setlocal
set "ROAD_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%ROAD_PYTHON%" set "ROAD_PYTHON=python"
"%ROAD_PYTHON%" "%~dp0launch_road.py" %*
set "ROAD_EXIT=%ERRORLEVEL%"
echo.
echo Road run ended with exit code %ROAD_EXIT%. See the printed output directory.
pause
exit /b %ROAD_EXIT%
