@echo off
echo ========================================
echo Instalador de cotizador (Windows)
echo ========================================
echo 1/4 Verificando Python...
where python >nul 2>&1 || where py >nul 2>&1 || (
  echo Python no encontrado. Instala Python 3.10+ desde https://www.python.org/downloads/
  pause
  exit /b 1
)
if exist python (set PYTHON=python) else (set PYTHON=py)
%PYTHON% --version

echo 2/4 Creando entorno virtual...
if not exist venv (
  echo Creando entorno virtual...
  %PYTHON% -m venv venv
)
if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat

echo Instalando dependencias en venv...
pip install -r requirements.txt

echo 3/4 Creando datos de ejemplo (clientes, vendedor y cotización de prueba).
python scripts\ejemplo_prueba.py

echo 4/4 Listo. Ejecuta la app con:
echo   python app.py
echo Abre en tu navegador: http://127.0.0.1:5000
pause
