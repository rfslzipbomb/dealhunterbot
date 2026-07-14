import os
import time
import requests
import telebot
from flask import Flask, request, jsonify
from dotenv import load_dotenv

from services import data_manager, ai_brain
from services import itad_client

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

bot = telebot.TeleBot(TELEGRAM_TOKEN)
app = Flask(__name__)

# ==========================================
# RUTINAS DE INICIALIZACIÓN
# ==========================================
def configurar_webhook_automatico():
    print("Buscando túnel HTTPS activo (Ngrok)...")
    time.sleep(2) 
    
    try:
        response = requests.get("http://127.0.0.1:4040/api/tunnels")
        tunnels = response.json().get("tunnels", [])
        
        url_publica = next((t.get("public_url") for t in tunnels if t.get("proto") == "https"), None)
                
        if not url_publica:
            print("⚠️ No se encontró túnel HTTPS. Abortando registro de webhook.")
            return

        webhook_url = f"{url_publica}/webhook"
        telegram_api_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/setWebhook"
        
        req = requests.post(telegram_api_url, data={"url": webhook_url})
        if req.json().get("ok"):
            print(f"✅ Webhook enlazado exitosamente: {webhook_url}")
        else:
            print(f"❌ Error API Telegram: {req.json().get('description')}")
            
    except requests.exceptions.ConnectionError:
        print("⚠️ No se detectó la API local de Ngrok en el puerto 4040.")

# ==========================================
# CONTROLADORES DE TELEGRAM (BOT HANDLERS)
# ==========================================
@bot.message_handler(commands=['ofertas'])
def procesar_ofertas(message):
    bot.reply_to(message, "⏳ Inicializando motor de curaduría. Extrayendo datos de la red...")
    
    perfil = data_manager.cargar_perfil()
    if not perfil:
        bot.reply_to(message, "⚠️ No hay un perfil estructurado. Usa /set_perfil primero.")
        return
        
    preferencias = perfil.get('preferencias_curaduria', {})
    
    # 1. Obtenemos los datos vivos desde IsThereAnyDeal
    ofertas_crudas = itad_client.obtener_ofertas_masivas(limite=60)
    
    if not ofertas_crudas:
        bot.send_message(message.chat.id, "❌ No se pudieron recuperar ofertas en este momento.")
        return
    
    # 2. Pasamos el data lake y las preferencias al cerebro de IA
    bot.send_message(message.chat.id, "🧠 Procesando cruces temáticos y mecánicos...")
    respuesta_ia = ai_brain.generar_recomendaciones_personalizadas(preferencias, ofertas_crudas)
    
    # 3. Renderizamos la salida visual
    bot.send_message(message.chat.id, respuesta_ia, parse_mode='Markdown')

@bot.message_handler(commands=['add_juego'])
def comando_agregar_juego(message):
    titulo = message.text.replace('/add_juego', '').strip()
    
    if not titulo:
        bot.reply_to(message, "Uso analítico: `/add_juego [Nombre]`", parse_mode='Markdown')
        return
        
    perfil = data_manager.cargar_perfil()
    
    # Validamos que la propiedad siga siendo una lista operable
    matriz_titulos = perfil.setdefault('preferencias_curaduria', {}).setdefault('titulos_referencia', [])
    
    if isinstance(matriz_titulos, list) and titulo not in matriz_titulos:
        matriz_titulos.append(titulo)
        data_manager.guardar_perfil(perfil)
        bot.reply_to(message, f"✅ **{titulo}** asimilado en la matriz de seguimiento.", parse_mode='Markdown')
    else:
        bot.reply_to(message, f"El objeto **{titulo}** ya existe en los parámetros de la lista.", parse_mode='Markdown')

@bot.message_handler(commands=['set_perfil'])
def comando_definir_perfil(message):
    manifiesto = message.text.replace('/set_perfil', '').strip()
    
    if not manifiesto:
        bot.reply_to(message, "Requiere entrada de texto. Ejemplo: `/set_perfil Me atraen las estructuras sistémicas...`", parse_mode='Markdown')
        return

    msg_procesando = bot.reply_to(message, "⏳ Compilando parámetros narrativos...")
    
    # Recibimos el objeto completo (diccionario)
    resultado_nlp = ai_brain.extraer_etiquetas_de_perfil(manifiesto)
    
    if not resultado_nlp:
        bot.edit_message_text("❌ Error estructural al compilar el perfil. Intenta ser más descriptivo.", chat_id=message.chat.id, message_id=msg_procesando.message_id)
        return
        
    perfil = data_manager.cargar_perfil()
    matriz_temas = perfil.setdefault('preferencias_curaduria', {}).setdefault('temas_clave', [])
    
    nuevas_etiquetas = resultado_nlp.get("etiquetas", [])
    interpretacion_ia = resultado_nlp.get("interpretacion", "Perfil asimilado.")
    
    # Mantenemos la integridad estructural del JSON añadiendo elementos uno por uno
    if isinstance(matriz_temas, list):
        for etiqueta in nuevas_etiquetas:
            if etiqueta not in matriz_temas:
                matriz_temas.append(etiqueta)
        data_manager.guardar_perfil(perfil)
    
    # Ensamblamos la respuesta visual (UX)
    respuesta_final = f"✅ **Perfil actualizado.**\n\n_{interpretacion_ia}_\n\n**Variables renderizadas:**\n"
    for tag in nuevas_etiquetas:
        respuesta_final += f"• {tag}\n"
        
    bot.edit_message_text(respuesta_final, chat_id=message.chat.id, message_id=msg_procesando.message_id, parse_mode='Markdown')

# ==========================================
# ENRUTAMIENTO FLASK
# ==========================================
@app.route('/webhook', methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return '', 200
    return jsonify({"error": "Parámetro de datos inválido"}), 403

if __name__ == '__main__':
    configurar_webhook_automatico()
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)