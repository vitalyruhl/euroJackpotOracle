@echo off
setlocal

cd /d "%~dp0\.." || (
  echo [ERROR] Could not switch to repository root.
  exit /b 1
)

set "URL=https://www.westlotto.de/westlotto-medien/zahlen-fakten/gewinnzahlendownload/eurojackpot.zip"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_from_web.ps1" -SourceUrl "%URL%"
exit /b %ERRORLEVEL%
