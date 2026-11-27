@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo No se encontro el entorno virtual .venv
  echo Ejecutando el instalador...
  echo.
  call install.bat
  if errorlevel 1 exit /b 1
)

echo ========================================
echo  Cotizador
echo ========================================
echo Iniciando en http://127.0.0.1:5000
echo Deja esta ventana abierta mientras usas la aplicacion.
echo Para detenerla presiona Ctrl+C.
echo.
start "" http://127.0.0.1:5000
".venv\Scripts\python.exe" app.py
echo.
echo La aplicacion se detuvo.
pause
