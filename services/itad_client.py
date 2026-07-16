import os
import requests
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


def _obtener_api_key():
    return os.getenv("ITAD_API_KEY")


def obtener_ofertas_masivas(limite=50):
    """
    Extrae un bloque de las mejores ofertas generales desde la API v2 de IsThereAnyDeal.
    """
    api_key = _obtener_api_key()
    if not api_key:
        print("⚠️ [ITAD_CLIENT] Error: Falta la ITAD_API_KEY en el archivo .env")
        return []

    # Endpoint oficial para el listado general de ofertas
    url = "https://api.isthereanydeal.com/deals/v2"
    
    # Parámetros de configuración del request
    # 'country' define la moneda (US = USD, ES = EUR, etc.)
    params = {
        "key": api_key,
        "country": "US",  
        "limit": limite,
        "sort": "time"    # Traemos las ofertas más recientes
    }

    print("📡 [ITAD_CLIENT] Solicitando data lake de ofertas a ITAD...")
    
    try:
        # Añadimos timeout=10 para evitar el bloqueo infinito del servidor local
        respuesta = requests.get(url, params=params, timeout=10)
        respuesta.raise_for_status() 
        datos = respuesta.json()
        
        ofertas_limpias = []
        
        for item in datos.get("list", []):
            titulo = item.get("title", "Desconocido")
            deal = item.get("deal", {})
            
            # Extracción pura de datos
            precio_actual = deal.get("price", {}).get("amount", 0)
            descuento = deal.get("cut", 0)
            tienda = deal.get("shop", {}).get("name", "Desconocida")
            
            if descuento >= 20:  # Filtramos solo ofertas con al menos 20% de descuento
                ofertas_limpias.append({
                    "titulo": titulo,
                    "tienda": tienda,
                    # Blindaje de divisa: Forzamos el símbolo y el sufijo USD en la capa de datos
                    "precio_actual": f"${precio_actual:.2f} USD",
                    "descuento": f"{descuento}%"
                })
                
        print(f"✅ [ITAD_CLIENT] Se renderizaron {len(ofertas_limpias)} ofertas válidas para la curaduría.")
        return ofertas_limpias
        
    except requests.exceptions.Timeout:
        print("⚠️ [ITAD_CLIENT] Error: La API de IsThereAnyDeal tardó demasiado en responder (Timeout).")
        return []
    except requests.exceptions.HTTPError as err:
        print(f"❌ [ITAD_CLIENT] Error HTTP (Revisa tu API Key de ITAD): {err}")
        return []
    except requests.exceptions.RequestException as e:
        print(f"⚠️ [ITAD_CLIENT] Error de conexión en la capa de red: {e}")
        return []

# --- PRUEBA AISLADA ---
if __name__ == '__main__':
    resultados = obtener_ofertas_masivas(limite=5)
    for oferta in resultados:
        print(f"Juego: {oferta['titulo']} | Tienda: {oferta['tienda']} | Precio: ${oferta['precio_actual']} (-{oferta['descuento']})")