import sqlite3
import os

DB_PATH = 'cazador_ofertas.db'

def init_db():
    """Inicializa el esquema relacional si la base de datos no existe."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                telegram_id INTEGER PRIMARY KEY,
                modo_wishlist_activo BOOLEAN DEFAULT 0,
                umbral_descuento INTEGER DEFAULT 40
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS juegos_seguimiento (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER,
                titulo TEXT,
                FOREIGN KEY(telegram_id) REFERENCES usuarios(telegram_id),
                UNIQUE(telegram_id, titulo)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS temas_clave (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER,
                etiqueta TEXT,
                FOREIGN KEY(telegram_id) REFERENCES usuarios(telegram_id),
                UNIQUE(telegram_id, etiqueta)
            )
        ''')
        conn.commit()

def registrar_usuario(telegram_id):
    """Garantiza que el usuario exista en la base maestra."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute('''
            INSERT OR IGNORE INTO usuarios (telegram_id) VALUES (?)
        ''', (telegram_id,))
        conn.commit()

def agregar_juego(telegram_id, titulo):
    """Inserta un juego. Devuelve True si es nuevo, False si ya existía."""
    registrar_usuario(telegram_id)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute('''
                INSERT INTO juegos_seguimiento (telegram_id, titulo) VALUES (?, ?)
            ''', (telegram_id, titulo))
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False # El juego ya estaba en la lista

def agregar_temas(telegram_id, lista_etiquetas):
    """Inserta múltiples etiquetas de perfil ignorando las duplicadas."""
    registrar_usuario(telegram_id)
    
    # Trazador para ver qué llega desde app.py
    print(f"⚙️ [DATA_MANAGER] Intentando guardar etiquetas: {lista_etiquetas}")
    
    if not isinstance(lista_etiquetas, list):
        print("❌ [DATA_MANAGER] Error: La entrada no es una lista de Python.")
        return
        
    with sqlite3.connect(DB_PATH) as conn:
        for etiqueta in lista_etiquetas:
            try:
                # Forzamos la etiqueta a string por si Gemini devolvió otro tipo de objeto
                conn.execute('''
                    INSERT INTO temas_clave (telegram_id, etiqueta) VALUES (?, ?)
                ''', (telegram_id, str(etiqueta)))
            except sqlite3.IntegrityError:
                pass 
        conn.commit()
    print("✅ [DATA_MANAGER] Etiquetas guardadas en SQLite exitosamente.")

def cargar_perfil(telegram_id):
    """Reconstruye el diccionario exacto que necesita app.py y Gemini."""
    registrar_usuario(telegram_id)
    perfil = {
        "telegram_id": telegram_id,
        "configuracion": {},
        "preferencias_curaduria": {
            "titulos_referencia": [],
            "temas_clave": []
        }
    }
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        
        # Cargar configuración
        cursor.execute('SELECT modo_wishlist_activo, umbral_descuento FROM usuarios WHERE telegram_id = ?', (telegram_id,))
        row = cursor.fetchone()
        if row:
            perfil["configuracion"]["modo_wishlist_activo"] = bool(row[0])
            perfil["configuracion"]["umbral_descuento"] = row[1]
            
        # Cargar juegos
        cursor.execute('SELECT titulo FROM juegos_seguimiento WHERE telegram_id = ?', (telegram_id,))
        perfil["preferencias_curaduria"]["titulos_referencia"] = [fila[0] for fila in cursor.fetchall()]
        
        # Cargar temas
        cursor.execute('SELECT etiqueta FROM temas_clave WHERE telegram_id = ?', (telegram_id,))
        perfil["preferencias_curaduria"]["temas_clave"] = [fila[0] for fila in cursor.fetchall()]
        
    return perfil
def obtener_todos_los_usuarios():
    """Extrae una lista con los IDs de Telegram de todos los usuarios registrados."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT telegram_id FROM usuarios')
            return [fila[0] for fila in cursor.fetchall()]
    except sqlite3.Error as e:
        print(f"❌ [DATA_MANAGER] Error al extraer usuarios: {e}")
        return []
# Ejecutamos la inicialización automáticamente al importar el módulo
init_db()