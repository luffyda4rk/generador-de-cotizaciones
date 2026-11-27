#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "== Instalador de Cotizador (Linux / macOS) =="
echo

if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] Python 3 no está instalado."
  echo "Instala Python 3.10+ desde https://www.python.org/downloads/"
  echo "En Debian/Ubuntu: sudo apt install python3 python3-venv"
  exit 1
fi

echo "Python encontrado: $(python3 --version)"

if [ ! -x ".venv/bin/python" ]; then
  echo "Creando entorno virtual en .venv ..."
  if ! python3 -m venv .venv; then
    echo
    echo "[ERROR] No se pudo crear el entorno virtual."
    echo "En Debian/Ubuntu instala el paquete python3-venv:"
    echo "  sudo apt install python3-venv"
    exit 1
  fi
else
  echo "Reutilizando el entorno virtual .venv existente."
fi

VENV_PY="$(pwd)/.venv/bin/python"

echo "Actualizando pip..."
"$VENV_PY" -m pip install --upgrade pip

echo "Instalando dependencias..."
"$VENV_PY" -m pip install -r requirements.txt

echo "Verificando dependencias..."
"$VENV_PY" -c "import flask, docx, reportlab, PIL"

echo "Creando datos de ejemplo (clientes, vendedor, productos y cotización)..."
"$VENV_PY" scripts/ejemplo_prueba.py

echo
echo "== Instalación completada =="
echo "Inicia la aplicación con:"
echo "  ./run.sh"
echo "o con:"
echo "  .venv/bin/python app.py"
echo "Abre en tu navegador: http://127.0.0.1:5000"
