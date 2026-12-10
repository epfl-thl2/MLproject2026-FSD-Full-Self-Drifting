@echo off
setlocal
set "MINIMAP_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%MINIMAP_PYTHON%" set "MINIMAP_PYTHON=python"
"%MINIMAP_PYTHON%" "%~dp0launch_minimap.py" --local-primary %*
set "MINIMAP_EXIT=%ERRORLEVEL%"
echo.
echo Local road and minimap experiment ended with exit code %MINIMAP_EXIT%.
pause
exit /b %MINIMAP_EXIT%
