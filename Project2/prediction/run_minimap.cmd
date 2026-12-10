@echo off
setlocal
set "MINIMAP_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%MINIMAP_PYTHON%" set "MINIMAP_PYTHON=python"
"%MINIMAP_PYTHON%" "%~dp0launch_minimap.py" %*
set "MINIMAP_EXIT=%ERRORLEVEL%"
echo.
echo Minimap experiment ended with exit code %MINIMAP_EXIT%.
pause
exit /b %MINIMAP_EXIT%
