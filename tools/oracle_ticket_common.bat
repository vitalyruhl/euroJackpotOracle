@echo off
setlocal

set "STRATEGY=%~1"
set "DISPLAY_NAME=%~2"
set "EXIT_CODE=0"

echo =================================
echo  EuroJackpot Oracle
echo =================================
echo.
echo Heuristic: %DISPLAY_NAME%
echo Calculating best ticket...
echo.

if "%STRATEGY%"=="" (
    set "EXIT_CODE=2"
    echo Command failed with exit code %EXIT_CODE%.
    echo Missing strategy argument.
    goto :finish
)

cd /d "%~dp0\.."
if errorlevel 1 (
    set "EXIT_CODE=1"
    echo Command failed with exit code %EXIT_CODE%.
    goto :finish
)

if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=.venv\Scripts\python.exe"
) else (
    set "PYTHON_EXE=python"
)

"%PYTHON_EXE%" -m eurojackpotoracle suggest-one --strategy %STRATEGY% --candidates 1000 --ticket
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo Command failed with exit code %EXIT_CODE%.
)

:finish
echo.
echo Press any key to close this window...
pause >nul

exit /b %EXIT_CODE%
