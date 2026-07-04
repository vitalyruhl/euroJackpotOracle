@echo off
setlocal

cd /d "%~dp0\.." || (
  echo [ERROR] Could not switch to repository root.
  exit /b 1
)

set "URL=%~1"

if "%URL%"=="" (
  echo [INFO] No URL argument provided. Using EJO_SOURCE_URL or built-in default source.
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_from_web.ps1"
  exit /b %ERRORLEVEL%
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_from_web.ps1" -SourceUrl "%URL%"
exit /b %ERRORLEVEL%
