@echo off
setlocal

cd /d "%~dp0\.." || (
  echo [ERROR] Could not switch to repository root.
  exit /b 1
)

set "URL=https://www.westlotto.de/wlinfo/WL_InfoService?gruppe=ErgebnisDownload&client=wldl&jahr_von=2022&jahr_bis=2035&spielart=EJ&format=csv&weiter=weiter"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_from_web.ps1" -SourceUrl "%URL%"
exit /b %ERRORLEVEL%
