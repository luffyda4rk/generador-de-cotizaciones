#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "== Instalador de cotizador (Linux / macOS) =="
echo "1/4 Verificando Python..."
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python no encontrado. Instala Python 3.10+ desde https://www.python.org/downloads/"
  exit 1
fi
python3 --version

echo "2/4 Creando entorno virtual..."
if ! python3 -m venv .venv; then
  echo "Sin venv disponible; usando pip --user --break-system-packages."
  pip install --user --break-system-packages -r requirements.txt
else
  source .venv/bin/activate
  echo "Instalando dependencias en .venv..."
  pip install -r requirements.txt
fi

echo "3/4 Creando datos de ejemplo (clientes, vendedor y cotización de prueba)."
python3 scripts/ejemplo_prueba.py

echo "4/4 Listo. Ejecuta la app con:"
echo "  python3 app.py"
echo "Abre en tu navegador: http://127.0.0.1:5000"
