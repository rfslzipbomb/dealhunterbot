#!/bin/bash
set -euo pipefail

if [ ! -d .venv ]; then
  echo "❌ No se encontró el entorno virtual .venv."
  exit 1
fi

NGROK_PID=""
if command -v ngrok >/dev/null 2>&1; then
  echo "Iniciando Ngrok en el puerto 5000..."
  ngrok http 5000 > /dev/null 2>&1 &
  NGROK_PID=$!
fi

cleanup() {
  if [ -n "${NGROK_PID:-}" ] && kill -0 "$NGROK_PID" 2>/dev/null; then
    kill "$NGROK_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

echo "Activando entorno virtual..."
# shellcheck disable=SC1091
source .venv/bin/activate

echo "Iniciando servidor Flask..."
python app.py