import requests

def obtener_wishlist(identificador_steam):
    juegos_wishlist = []
    pagina = 0
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    # Auto-detección del tipo de ruta
    if identificador_steam.isdigit() and len(identificador_steam) == 17:
        tipo_ruta = "profiles"
    else:
        tipo_ruta = "id"

    print(f"📡 Solicitando wishlist para: {identificador_steam} (Ruta: /{tipo_ruta}/)...")

    while True:
        url = f"https://store.steampowered.com/wishlist/{tipo_ruta}/{identificador_steam}/wishlistdata/?p={pagina}"
        
        try:
            respuesta = requests.get(url, headers=headers)
            
            if 'application/json' not in respuesta.headers.get('Content-Type', ''):
                print(f"❌ Error crítico: Steam devolvió HTML (Status: {respuesta.status_code}).")
                print(f"URL intentada: {url}")
                break
                
            datos = respuesta.json()
            
            if not datos: 
                break
                
            if isinstance(datos, dict) and datos.get('success') == 2:
                print("❌ Error: El perfil de Steam es privado o el identificador no existe.")
                return []

            for app_id, info in datos.items():
                juegos_wishlist.append({
                    "steam_app_id": app_id,
                    "nombre": info.get("name", "Nombre desconocido")
                })
            
            pagina += 1
            
        except requests.exceptions.RequestException as e:
            print(f"⚠️ Error de conexión: {e}")
            break
            
    print(f"✅ Se obtuvieron {len(juegos_wishlist)} juegos de la wishlist.")
    return juegos_wishlist

if __name__ == '__main__':
    # Pon aquí tu nombre de usuario personalizado o tu ID de 17 dígitos
    ID_PRUEBA = "76561199104909202" 
    resultados = obtener_wishlist(ID_PRUEBA)
    
    for juego in resultados[:5]:
        print(f"ID: {juego['steam_app_id']} | Juego: {juego['nombre']}")