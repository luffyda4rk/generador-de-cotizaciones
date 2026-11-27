#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
  echo "No se encontró el entorno virtual .venv."
  echo "Ejecutando el instalador..."
  echo
  ./install.sh
fi

echo "== Cotizador =="
echo "Iniciando en http://127.0.0.1:5000"
echo "Presiona Ctrl+C para detener la aplicación."
echo
exec .venv/bin/python app.py
