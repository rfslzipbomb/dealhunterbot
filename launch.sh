#!/bin/bash

echo "Iniciando Ngrok en el puerto 5000..."
# Inicia ngrok en segundo plano y descarta la salida estándar
ngrok http 5000 > /dev/null 2>&1 &
NGROK_PID=$!

echo "Activando entorno virtual..."
source bot_ofertas_env/bin/activate

echo "Iniciando servidor Flask..."
python app.py

# Si detienes el script (Ctrl+C), asegúrate de matar ngrok también
trap "kill $NGROK_PID" EXIT