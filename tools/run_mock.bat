@echo off
setlocal

cd /d "%~dp0\.." || (
  echo [ERROR] Konnte nicht ins Projektverzeichnis wechseln.
  exit /b 1
)

echo [INFO] EuroJackpotOracle Mock-Run
if not exist ".venv\Scripts\python.exe" (
  echo [HINWEIS] Keine lokale .venv gefunden. Verwende python aus PATH.
)

python -m eurojackpotoracle mock
if errorlevel 1 goto :error

python -m eurojackpotoracle stats
if errorlevel 1 goto :error

python -m eurojackpotoracle suggest --count 10
if errorlevel 1 goto :error

echo [OK] Mock-Run erfolgreich abgeschlossen.
exit /b 0

:error
echo [ERROR] Ein Schritt ist fehlgeschlagen. Bitte Ausgabe oben pruefen.
exit /b %errorlevel%
