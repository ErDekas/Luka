@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Luka todavia no esta instalado. Ejecuta primero scripts\instalar.bat
  pause
  exit /b 1
)
rem pythonw = sin ventana de consola. Los mensajes y errores quedan en luka.log
start "" ".venv\Scripts\pythonw.exe" main.py %*
