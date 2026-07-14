import os
import requests
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()
ITAD_API_KEY = os.getenv("ITAD_API_KEY")

def obtener_ofertas_masivas(limite=50):
    """
    Extrae un bloque de las mejores ofertas generales desde la API v2 de IsThereAnyDeal.
    """
    if not ITAD_API_KEY:
        print("⚠️ [ITAD_CLIENT] Error: Falta la ITAD_API_KEY en el archivo .env")
        return []

    # Endpoint oficial para el listado general de ofertas
    url = "https://api.isthereanydeal.com/deals/v2"
    
    # Parámetros de configuración del request
    # 'country' define la moneda (US = USD, ES = EUR, etc.)
    params = {
        "key": ITAD_API_KEY,
        "country": "US",  
        "limit": limite,
        "sort": "time"    # Traemos las ofertas más recientes
    }

    print("📡 [ITAD_CLIENT] Solicitando data lake de ofertas a ITAD...")
    
    try:
        respuesta = requests.get(url, params=params)
        
        # Atrapa errores HTTP (401, 404, 500) sin colapsar el script
        respuesta.raise_for_status() 
        datos = respuesta.json()
        
        ofertas_limpias = []
        
        # La API v2 agrupa los resultados dentro de la llave 'list'
        for item in datos.get("list", []):
            titulo = item.get("title", "Desconocido")
            deal = item.get("deal", {})
            
            # Resolución de variables financieras
            precio_actual = deal.get("price", {}).get("amount", 0)
            descuento = deal.get("cut", 0)
            tienda = deal.get("shop", {}).get("name", "Desconocida")
            
            # Filtro de ruido: Descartamos micro-descuentos a nivel de código
            # para ahorrar tokens antes de enviar el JSON a Gemini
            if descuento >= 20:
                ofertas_limpias.append({
                    "titulo": titulo,
                    "tienda": tienda,
                    "precio_actual": precio_actual,
                    "descuento": f"{descuento}%"
                })
                
        print(f"✅ [ITAD_CLIENT] Se renderizaron {len(ofertas_limpias)} ofertas válidas para la curaduría.")
        return ofertas_limpias
        
    except requests.exceptions.RequestException as e:
        print(f"⚠️ [ITAD_CLIENT] Error de conexión en la capa de transporte: {e}")
        return []

# --- PRUEBA AISLADA ---
if __name__ == '__main__':
    resultados = obtener_ofertas_masivas(limite=5)
    for oferta in resultados:
        print(f"Juego: {oferta['titulo']} | Tienda: {oferta['tienda']} | Precio: ${oferta['precio_actual']} (-{oferta['descuento']})")