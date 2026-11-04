@echo off
setlocal
cd /d "%~dp0.."
echo ============================================
echo   Instalacion de Luka
echo ============================================

rem Preferimos Python 3.12, 3.11 o 3.10: PyAudio suele tener instalador para ellos
set "PY="
for %%V in (3.12 3.11 3.10) do (
  if not defined PY (
    py -%%V --version >nul 2>&1 && set "PY=py -%%V"
  )
)
if not defined PY set "PY=python"
echo Python elegido: %PY%
%PY% --version
if errorlevel 1 (
  echo.
  echo No encuentro Python. Instalalo desde https://www.python.org/downloads/
  echo y marca la casilla Add python.exe to PATH durante la instalacion.
  pause
  exit /b 1
)

rem Entorno virtual: si existe pero esta roto, se recrea
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" --version >nul 2>&1
  if errorlevel 1 (
    echo El entorno .venv esta danado o es de otra carpeta. Lo recreo...
    rmdir /s /q .venv
  )
)
if not exist ".venv\Scripts\python.exe" (
  echo Creando entorno virtual .venv ...
  %PY% -m venv .venv
  if errorlevel 1 (
    echo No pude crear el entorno virtual.
    pause
    exit /b 1
  )
)

set "VPY=.venv\Scripts\python.exe"
"%VPY%" -m pip install --upgrade pip >nul 2>&1

echo.
echo [1/3] Instalando paquetes base...
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo ERROR: no se pudieron instalar los paquetes base. Revisa los mensajes de arriba.
  pause
  exit /b 1
)

echo.
echo [2/3] Instalando soporte de microfono...
"%VPY%" -m pip install -r requirements-micro.txt
if errorlevel 1 (
  echo.
  echo AVISO: PyAudio no se pudo instalar con este Python.
  echo Luka funcionara sin microfono, usando la caja de texto.
  echo Para usar el microfono instala Python 3.12 y vuelve a ejecutar este script.
)

echo.
set /p LOCAL=[3/3] Instalar tambien voz y oido locales, Piper y faster-whisper, aprox 1 GB? [s/N]: 
if /i "%LOCAL%"=="s" (
  "%VPY%" -m pip install -r requirements-audio-local.txt
  if errorlevel 1 echo AVISO: no se pudo instalar el audio local.
)

echo.
echo ============================================
echo   Listo. Siguientes pasos:
echo   1. Instala Ollama y un modelo: GUIA_INSTALACION.md, paso 2
echo   2. Comprueba todo con: scripts\diagnostico.bat
echo   3. Arranca con doble clic en: iniciar_luka.bat
echo   4. Para que arranque con Windows: scripts\activar_arranque.bat
echo ============================================
pause
