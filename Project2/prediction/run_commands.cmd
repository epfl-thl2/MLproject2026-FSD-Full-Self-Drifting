@echo off
setlocal
set "COMMAND_PYTHON=D:\miniconda3\envs\fsd\python.exe"
if not exist "%COMMAND_PYTHON%" set "COMMAND_PYTHON=python"
"%COMMAND_PYTHON%" "%~dp0launch_commands.py" %*
set "COMMAND_EXIT=%ERRORLEVEL%"
echo.
echo Command demonstration ended with exit code %COMMAND_EXIT%.
pause
exit /b %COMMAND_EXIT%
