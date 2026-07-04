@echo off
setlocal

cd /d "%~dp0\.." || (
  echo [ERROR] Konnte nicht ins Projektverzeichnis wechseln.
  exit /b 1
)

pytest
if errorlevel 1 (
  echo [ERROR] Tests fehlgeschlagen.
  exit /b %errorlevel%
)

echo [OK] Alle Tests erfolgreich.
exit /b 0
