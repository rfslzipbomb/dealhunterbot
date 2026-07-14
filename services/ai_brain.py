import os
import json
import google.genai as genai
from dotenv import load_dotenv

# Inicialización de credenciales
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def generar_recomendaciones_personalizadas(perfil_usuario, ofertas_crudas):
    """
    Filtra el data lake de ofertas basándose en el perfil estructural del usuario.
    """
    instrucciones = """
    Eres un curador de videojuegos analítico. Recibirás un perfil de usuario (juegos y temas favoritos) y un JSON con ofertas.
    
    Reglas de procesamiento:
    1. Selecciona ÚNICAMENTE los juegos que conecten mecánicamente o temáticamente con el perfil del usuario.
    2. Ignora cualquier título que no encaje, sin importar el descuento.
    3. Redacta una alerta muy breve justificando el match analítico, el precio y el descuento.
    
    Salida: Markdown estricto. Sin introducciones ni texto periférico.
    """
    
    modelo = genai.GenerativeModel(
        model_name="gemini-3.1-flash-lite",
        system_instruction=instrucciones
    )
    
    prompt_dinamico = f"""
    --- VARIABLES DEL USUARIO ---
    Títulos: {perfil_usuario.get('titulos_referencia', [])}
    Temáticas: {perfil_usuario.get('temas_clave', [])}
    
    --- OFERTAS (ITAD) ---
    {json.dumps(ofertas_crudas, indent=2)}
    """
    
    print("🧠 [AI_BRAIN] Evaluando cruces de curaduría...")
    respuesta = modelo.generate_content(prompt_dinamico)
    return respuesta.text

def extraer_etiquetas_de_perfil(texto_narrativo):
    """
    Convierte lenguaje natural en un perfil interpretado y una estructura de lista.
    """
    instrucciones = """
    Eres un curador y estructurador de datos analítico. Recibirás un manifiesto sobre los gustos de un usuario.
    
    Tu tarea:
    1. Redacta un párrafo breve (máximo 3 líneas) interpretando el perfil general del usuario y validando sus intereses.
    2. Extrae entre 3 y 6 "temas clave" o "géneros" definitivos.
    
    Regla estricta: Devuelve ÚNICAMENTE un objeto JSON válido con dos llaves: "interpretacion" (string) y "etiquetas" (array de strings).
    Ejemplo: 
    {
      "interpretacion": "Tu enfoque muestra una clara inclinación hacia la gestión de sistemas complejos y narrativas aisladas, buscando control dentro del caos.",
      "etiquetas": ["Gestión de recursos", "Física reactiva", "Aislamiento"]
    }
    """
    
    modelo = genai.GenerativeModel(
        model_name="gemini-3.1-flash-lite",
        system_instruction=instrucciones
    )
    
    print("🧠 [AI_BRAIN] Extrayendo metadatos e interpretación del manifiesto...")
    respuesta = modelo.generate_content(texto_narrativo)
    
    try:
        # Parseamos el objeto completo
        datos_extraidos = json.loads(respuesta.text.strip())
        
        # Validamos que el objeto contenga nuestras dos variables esperadas
        if isinstance(datos_extraidos, dict) and "etiquetas" in datos_extraidos:
            return datos_extraidos
        return None
    except json.JSONDecodeError:
        print("⚠️ [AI_BRAIN] Fallo estructural: El modelo no devolvió un JSON estricto.")
        return None