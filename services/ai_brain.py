import os
import json
from dotenv import load_dotenv

# Usamos la NUEVA librería exactamente como en tu script funcional
from google import genai

load_dotenv()

def generar_recomendaciones_personalizadas(perfil_usuario, ofertas_crudas):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ [AI_BRAIN] Falta GEMINI_API_KEY en .env")
        return None

    cliente = genai.Client(api_key=api_key)
    
    # Fusionamos el rol y los datos en un solo prompt contundente
    prompt = f"""
    Actúa como un curador de videojuegos analítico.
    
    Reglas de procesamiento:
    1. Revisa EXHAUSTIVAMENTE toda la lista de ofertas.
    2. Selecciona TODAS las ofertas que conecten mecánicamente o temáticamente con el usuario. Si hay 5, devuelve 5. Si hay 12, devuelve 12. No te limites a una sola.
    3. Ignora por completo las que no encajen.
    4. REGLA DE SILENCIO CRÍTICA: Si NINGUNA de las ofertas en la lista coincide con el perfil del usuario, tu respuesta debe ser ESTRICTAMENTE y ÚNICAMENTE la palabra: SILENCIO_ABSOLUTO. No añades ni una letra más.
    
    FORMATO ESTRICTO (A PRUEBA DE ERRORES):
    - ESCRIBE ÚNICAMENTE EN TEXTO PLANO.
    - PROHIBIDO usar Markdown (cero asteriscos, cero guiones bajos, cero numerales).
    - PROHIBIDO usar HTML (nada de <b>, <i>, <br>).
    - Estructura la salida usando saltos de línea y emojis. Usa exactamente esta plantilla por cada juego:
    
    🎮 [Título del Juego]
    💰 Precio: [Precio exacto y porcentaje de descuento]
    🏬 Tienda: [Nombre de la tienda]
    🧠 Curaduría: [Breve justificación de 1-2 líneas del match]
    
    --- VARIABLES DEL USUARIO ---
    Títulos: {perfil_usuario.get('titulos_referencia', [])}
    Temáticas: {perfil_usuario.get('temas_clave', [])}
    
    --- OFERTAS (ITAD) ---
    {json.dumps(ofertas_crudas, indent=2)}
    """
    
    print("🧠 [AI_BRAIN] Enviando payload a Gemini (Nuevo SDK)...")
    try:
        respuesta = cliente.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt,
        )
        return respuesta.text.strip()
    except Exception as e:
        print(f"⚠️ [AI_BRAIN] Error fatal en Gemini: {e}")
        return None

def extraer_etiquetas_de_perfil(texto_narrativo):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
        
    cliente = genai.Client(api_key=api_key)
    
    prompt = f"""
    Actúa como un curador y estructurador de datos analítico. Recibirás un manifiesto del usuario.
    
    Tu tarea:
    1. Redacta un párrafo breve (máximo 3 líneas) interpretando el perfil general del usuario y validando sus intereses.
    2. Extrae entre 3 y 6 "temas clave" o "géneros" definitivos.
    
    Regla estricta: Devuelve ÚNICAMENTE un objeto JSON válido con dos llaves: "interpretacion" (string) y "etiquetas" (array de strings).
    
    Manifiesto del usuario: "{texto_narrativo}"
    """
    
    print("🧠 [AI_BRAIN] Extrayendo metadatos (Nuevo SDK)...")
    try:
        respuesta = cliente.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt,
        )
        
        # Limpiador de Markdown robusto
        texto_crudo = respuesta.text.replace("```json", "").replace("```", "").strip()
        datos_extraidos = json.loads(texto_crudo)
        
        if isinstance(datos_extraidos, dict) and "etiquetas" in datos_extraidos:
            print("✅ [AI_BRAIN] Sintaxis superada y JSON validado.")
            return datos_extraidos
            
        return None
    except json.JSONDecodeError as e:
        print(f"⚠️ [AI_BRAIN] Gemini no devolvió un JSON puro: {e}")
        return None
    except Exception as e:
        print(f"⚠️ [AI_BRAIN] Error de red en Gemini: {e}")
        return None