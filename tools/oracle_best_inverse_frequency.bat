@echo off
setlocal

cd /d "%~dp0\.." || (
  echo [ERROR] Failed to switch to project root.
  exit /b 1
)

set "PY_EXE=.venv\Scripts\python.exe"
if not exist "%PY_EXE%" set "PY_EXE=python"

%PY_EXE% -m eurojackpotoracle suggest-one --strategy inverse_frequency_weighted --candidates 1000 --plain
set "ERR=%ERRORLEVEL%"
if not "%ERR%"=="0" (
  echo [ERROR] Failed to run single-ticket suggestion.
  exit /b %ERR%
)

exit /b 0
