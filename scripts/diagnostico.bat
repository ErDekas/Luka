@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Luka todavia no esta instalado. Ejecuta primero scripts\instalar.bat
  pause
  exit /b 1
)
".venv\Scripts\python.exe" main.py --diagnostico
echo.
pause
