import os
import time
import requests
import telebot
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
from services import data_manager, ai_brain
from services import itad_client

load_dotenv()
TELEGRAM_TOKEN = "".join(os.getenv("TELEGRAM_TOKEN", "").split())

bot = telebot.TeleBot(TELEGRAM_TOKEN) if TELEGRAM_TOKEN else None
app = Flask(__name__)

# ==========================================
# RUTINAS DE INICIALIZACIÓN
# ==========================================
def configurar_webhook_automatico():
    if not TELEGRAM_TOKEN or bot is None:
        print("⚠️ TELEGRAM_TOKEN no configurado. Se omite el registro del webhook.")
        return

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
        
        req = requests.post(telegram_api_url, data={"url": webhook_url, "drop_pending_updates": True})
        if req.json().get("ok"):
            print(f"✅ Webhook enlazado exitosamente: {webhook_url}")
        else:
            print(f"❌ Error API Telegram: {req.json().get('description')}")
            
    except requests.exceptions.ConnectionError:
        print("⚠️ No se detectó la API local de Ngrok en el puerto 4040.")

# ==========================================
# MOTOR DE ALERTAS AUTOMATIZADAS
# ==========================================
def ejecutar_escaneo_de_alertas():
    print("🔄 [ALERTAS] Iniciando escaneo automatizado en segundo plano...")
    
    usuarios = data_manager.obtener_todos_los_usuarios()
    if not usuarios:
        print("⚠️ [ALERTAS] No hay usuarios en la base de datos. Abortando.")
        return
        
    # Extraemos el data lake una sola vez para ahorrar peticiones de red
    ofertas_crudas = itad_client.obtener_ofertas_masivas(limite=150)
    if not ofertas_crudas:
        print("❌ [ALERTAS] ITAD no devolvió datos. Abortando escaneo.")
        return
        
    for usuario_id in usuarios:
        perfil = data_manager.cargar_perfil(usuario_id)
        preferencias = perfil.get('preferencias_curaduria', {})
        
        # Saltamos a los usuarios que no han configurado su matriz
        if not preferencias.get('titulos_referencia') and not preferencias.get('temas_clave'):
            continue
            
        print(f"🧠 [ALERTAS] Analizando perfil del usuario {usuario_id}...")
        respuesta_ia = ai_brain.generar_recomendaciones_personalizadas(preferencias, ofertas_crudas)
        
        # Evaluamos la Regla del Silencio
        if not respuesta_ia or "SILENCIO_ABSOLUTO" in respuesta_ia:
            print(f"🔕 [ALERTAS] Nada interesante para el usuario {usuario_id}. Omitiendo notificación.")
            continue
            
        # Si hay coincidencias, despachamos el mensaje
        print(f"🔔 [ALERTAS] ¡Match encontrado! Enviando alerta al usuario {usuario_id}.")
        try:
            bot.send_message(usuario_id, f"🚨 <b>¡ALERTA DE OFERTAS COMPATIBLES!</b> 🚨\n\n{respuesta_ia}", parse_mode='HTML')
        except Exception as e:
            # Respaldo en texto plano si falla el HTML
            bot.send_message(usuario_id, f"🚨 ¡ALERTA DE OFERTAS COMPATIBLES! 🚨\n\n{respuesta_ia.replace('<b>', '').replace('</b>', '')}")
            
    print("✅ [ALERTAS] Escaneo finalizado.")

# ==========================================
# CONTROLADORES DE TELEGRAM (BOT HANDLERS)
# ==========================================
if bot is not None: 
    @bot.message_handler(commands=['add_juego'])
    def comando_agregar_juego(message):
        titulo = message.text.replace('/add_juego', '').strip()
        usuario_id = message.from_user.id

        if not titulo:
            bot.reply_to(
                message,
                "Uso analítico: `/add_juego [Nombre]`",
                parse_mode='Markdown'
            )
            return

        nuevo_registro = data_manager.agregar_juego(usuario_id, titulo)

        if nuevo_registro:
            bot.reply_to(
                message,
                f"✅ **{titulo}** asimilado en la matriz de seguimiento.",
                parse_mode='Markdown'
            )
        else:
            bot.reply_to(
                message,
                f"El objeto **{titulo}** ya existe en la base de datos.",
                parse_mode='Markdown'
            )

@bot.message_handler(commands=['set_perfil'])
def comando_definir_perfil(message):
    manifiesto = message.text.replace('/set_perfil', '').strip()
    usuario_id = message.from_user.id
    
    if not manifiesto:
        bot.reply_to(message, "Requiere entrada de texto. Ejemplo: `/set_perfil Me atraen las estructuras sistémicas...`")
        return

    msg_procesando = bot.reply_to(message, "⏳ Compilando parámetros narrativos...")
    
    resultado_nlp = ai_brain.extraer_etiquetas_de_perfil(manifiesto)
    
    if not resultado_nlp:
        bot.edit_message_text("❌ Error estructural al compilar el perfil. Intenta ser más descriptivo.", chat_id=message.chat.id, message_id=msg_procesando.message_id)
        return
        
    nuevas_etiquetas = resultado_nlp.get("etiquetas", [])
    interpretacion_ia = resultado_nlp.get("interpretacion", "Perfil asimilado.")
    
    print(f"⚙️ [TELEBOT] NLP extrajo: {nuevas_etiquetas}") # <-- Chivato nuevo
    
    if nuevas_etiquetas:
        data_manager.agregar_temas(usuario_id, nuevas_etiquetas)
    
    respuesta_final = f"✅ **Perfil actualizado.**\n\n_{interpretacion_ia}_\n\n**Variables renderizadas:**\n"
    for tag in nuevas_etiquetas:
        respuesta_final += f"• {tag}\n"
        
    try:
        bot.edit_message_text(respuesta_final, chat_id=message.chat.id, message_id=msg_procesando.message_id, parse_mode='Markdown')
    except Exception as e:
        # Si Telegram rechaza el formato, mandamos la respuesta en crudo
        bot.edit_message_text(respuesta_final.replace('*', '').replace('_', ''), chat_id=message.chat.id, message_id=msg_procesando.message_id)

    @bot.message_handler(commands=['ofertas'])
    def procesar_ofertas(message):
        usuario_id = message.from_user.id
        print(f"⚙️ [TELEBOT] Comando /ofertas activado por el usuario {usuario_id}")

        bot.reply_to(message, "⏳ Inicializando motor de curaduría. Extrayendo datos de la red...")

        perfil = data_manager.cargar_perfil(usuario_id)
        preferencias = perfil.get('preferencias_curaduria', {})

        if not preferencias.get('titulos_referencia') and not preferencias.get('temas_clave'):
            bot.send_message(
                message.chat.id,
                "⚠️ Tu matriz está vacía. Usa /set_perfil o /add_juego primero."
            )
            return

        ofertas_crudas = itad_client.obtener_ofertas_masivas(limite=100)

        if not ofertas_crudas:
            bot.send_message(
                message.chat.id,
                "❌ No se pudieron recuperar ofertas en este momento."
            )
            return

        bot.send_message(message.chat.id, "🧠 Procesando cruces temáticos y mecánicos...")
        respuesta_ia = ai_brain.generar_recomendaciones_personalizadas(
            preferencias,
            ofertas_crudas
        )

        bot.send_message(message.chat.id, "🧠 Procesando cruces temáticos y mecánicos...")
        respuesta_ia = ai_brain.generar_recomendaciones_personalizadas(preferencias, ofertas_crudas)
    
    # Blindaje contra el analizador estricto de Markdown de Telegram
        try:
          bot.send_message(message.chat.id, respuesta_ia, parse_mode='Markdown')
        except Exception as e:
          print(f"⚠️ [TELEBOT] Telegram rechazó el Markdown. Reenviando texto plano. (Error: {e})")
          bot.send_message(message.chat.id, respuesta_ia) # Sin parse_mode

# ==========================================
# ENRUTAMIENTO FLASK
# ==========================================
@app.route('/webhook', methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        
        # --- AÑADE ESTA LÍNEA ---
        print("📩 [FLASK] Petición recibida desde Telegram.")
        
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return '', 200
    return jsonify({"error": "Parámetro de datos inválido"}), 403

if __name__ == '__main__':
    configurar_webhook_automatico()
    
    # Configuramos el planificador de alertas
    scheduler = BackgroundScheduler()
    # Ejecuta la función cada 12 horas. Para probarlo ahora mismo, cambia 'hours=12' por 'minutes=1'
    scheduler.add_job(ejecutar_escaneo_de_alertas, 'interval', hours=12)
    scheduler.start()
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown() # Apaga el reloj limpiamente si detienes el servidor