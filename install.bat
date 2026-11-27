@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ========================================
echo  Instalador de Cotizador (Windows)
echo ========================================
echo.

rem 1) Buscar Python 3
set "PYTHON="
where py >nul 2>&1 && set "PYTHON=py -3"
if not defined PYTHON (
  where python >nul 2>&1 && set "PYTHON=python"
)
if not defined PYTHON (
  echo [ERROR] No se encontro Python 3.
  echo Instala Python 3.10 o superior desde:
  echo   https://www.python.org/downloads/windows/
  echo Marca la opcion "Add Python to PATH" y vuelve a ejecutar install.bat.
  echo.
  pause
  exit /b 1
)

echo Python encontrado:
%PYTHON% --version
if errorlevel 1 (
  echo [ERROR] Python no responde. Reinstala Python 3.10+ y marca "Add to PATH".
  pause
  exit /b 1
)
echo.

rem 2) Crear entorno virtual .venv
if not exist ".venv\Scripts\python.exe" (
  echo Creando entorno virtual en .venv ...
  %PYTHON% -m venv .venv
  if errorlevel 1 (
    echo [ERROR] No se pudo crear el entorno virtual.
    echo Prueba manualmente: py -3 -m venv .venv
    pause
    exit /b 1
  )
) else (
  echo Reutilizando el entorno virtual .venv existente.
)
set "VENV_PY=%CD%\.venv\Scripts\python.exe"
echo.

rem 3) Instalar dependencias dentro del entorno virtual
echo Actualizando pip...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 goto :pip_error

echo Instalando dependencias del proyecto...
"%VENV_PY%" -m pip install -r requirements.txt
if errorlevel 1 goto :pip_error
echo.

rem 4) Verificar que las dependencias quedaron disponibles
"%VENV_PY%" -c "import flask, docx, reportlab, PIL" >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Las dependencias no quedaron instaladas correctamente.
  echo Revisa tu conexion a internet y ejecuta de nuevo install.bat.
  pause
  exit /b 1
)
echo Dependencias verificadas correctamente.
echo.

rem 5) Crear datos de ejemplo
echo Creando datos de ejemplo (clientes, vendedor, productos y cotizacion)...
"%VENV_PY%" scripts\ejemplo_prueba.py
if errorlevel 1 (
  echo [AVISO] No se pudieron crear los datos de ejemplo.
  echo La aplicacion igualmente puede iniciar; revisa el mensaje anterior.
)
echo.

echo ========================================
echo  Instalacion completada
echo ========================================
echo Para abrir la aplicacion haz doble clic en:
echo   run.bat
echo.
echo O ejecuta manualmente:
echo   ".venv\Scripts\python.exe" app.py
echo y abre: http://127.0.0.1:5000
echo.
pause
exit /b 0

:pip_error
echo.
echo [ERROR] Fallo la instalacion de dependencias.
echo Verifica tu conexion a internet y ejecuta de nuevo install.bat.
echo.
pause
exit /b 1
