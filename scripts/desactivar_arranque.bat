@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0arranque.ps1" -Accion desactivar
echo.
pause
