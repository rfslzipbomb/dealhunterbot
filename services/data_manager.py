import json
import os

# Definimos la ruta relativa al directorio raíz donde se ejecuta app.py
RUTA_JSON = 'perfil_usuario.json'

# Esquema estructural de contingencia
# Garantiza que las propiedades de lista existan siempre para evitar fallos de data binding
ESQUEMA_POR_DEFECTO = {
    "telegram_id": "",
    "configuracion": {
        "modo_wishlist_activo": False,
        "umbral_descuento_minimo": 40
    },
    "preferencias_curaduria": {
        "titulos_referencia": [],
        "temas_clave": []
    }
}

def cargar_perfil():
    """
    Lee el archivo local. Si no existe o está corrupto, despliega el esquema base,
    lo guarda en disco y lo devuelve para mantener la continuidad del sistema.
    """
    if not os.path.exists(RUTA_JSON):
        print("⚠️ [DATA_MANAGER] Archivo JSON no encontrado. Generando esquema estructural base...")
        guardar_perfil(ESQUEMA_POR_DEFECTO)
        return ESQUEMA_POR_DEFECTO

    try:
        with open(RUTA_JSON, 'r', encoding='utf-8') as archivo:
            datos = json.load(archivo)
            
            # Validación rápida de integridad estructural
            if "preferencias_curaduria" not in datos:
                datos["preferencias_curaduria"] = ESQUEMA_POR_DEFECTO["preferencias_curaduria"]
                
            return datos
            
    except json.JSONDecodeError:
        print("❌ [DATA_MANAGER] Error crítico: El archivo JSON está corrupto. Restaurando esquema base...")
        guardar_perfil(ESQUEMA_POR_DEFECTO)
        return ESQUEMA_POR_DEFECTO

def guardar_perfil(datos):
    """
    Sobrescribe el archivo local con el estado actual del diccionario,
    asegurando la codificación correcta de caracteres especiales.
    """
    try:
        with open(RUTA_JSON, 'w', encoding='utf-8') as archivo:
            # indent=2 formatea el archivo para que sea legible por humanos
            # ensure_ascii=False permite guardar tildes y caracteres nativos
            json.dump(datos, archivo, indent=2, ensure_ascii=False)
    except IOError as e:
        print(f"❌ [DATA_MANAGER] Fallo de escritura en el sistema de archivos: {e}")