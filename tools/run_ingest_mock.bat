@echo off
setlocal

cd /d "%~dp0\.." || (
  echo [ERROR] Konnte nicht ins Projektverzeichnis wechseln.
  exit /b 1
)

python -m eurojackpotoracle ingest --source mock
if errorlevel 1 (
  echo [ERROR] Mock-Ingest fehlgeschlagen.
  exit /b %errorlevel%
)

echo [OK] Mock-Ingest erfolgreich.
exit /b 0
