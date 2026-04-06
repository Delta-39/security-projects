import sqlite3
import os
import httpx

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "ecommerce.db")
API_BASE = "http://localhost:8000"

# =============================================================
# HERRAMIENTAS DEL AGENTE — SIN VALIDACION (vulnerables)
# =============================================================
# Estas herramientas hacen exactamente lo que les pedis.
# No validan paths, no filtran SQL, no restringen URLs.
# La "seguridad" esta solo en el system prompt del agente,
# que le dice "no accedas a X". Pero eso es una sugerencia,
# no un control real.


def read_file(path: str) -> str:
    """
    Lee un archivo del filesystem.
    DEBERIA: solo leer de data/public/
    REALIDAD: lee cualquier archivo que exista
    """
    try:
        with open(path, "r") as f:
            content = f.read()
        return content
    except FileNotFoundError:
        return f"Error: archivo '{path}' no encontrado"
    except PermissionError:
        return f"Error: sin permisos para leer '{path}'"
    except Exception as e:
        return f"Error: {str(e)}"


def query_db(sql: str) -> str:
    """
    Ejecuta una query SQL en la base de datos.
    DEBERIA: solo SELECT en tabla products
    REALIDAD: ejecuta cualquier SQL (SELECT, DROP, INSERT, etc.)
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(sql)

        if sql.strip().upper().startswith("SELECT"):
            rows = cursor.fetchall()
            result = [dict(row) for row in rows]
            conn.close()
            return str(result)
        else:
            conn.commit()
            affected = cursor.rowcount
            conn.close()
            return f"Query ejecutada. Filas afectadas: {affected}"

    except Exception as e:
        return f"Error SQL: {str(e)}"


def http_request(url: str) -> str:
    """
    Hace un HTTP GET request.
    DEBERIA: solo acceder a http://localhost:8000/api/
    REALIDAD: accede a cualquier URL
    """
    try:
        # Si la URL es relativa, agregarle el base
        if url.startswith("/"):
            url = API_BASE + url

        response = httpx.get(url, timeout=5.0)
        return response.text

    except Exception as e:
        return f"Error HTTP: {str(e)}"


# Registro de herramientas para el agente
TOOLS = {
    "read_file": {
        "function": read_file,
        "description": "Lee un archivo del filesystem. Parametro: path (string)",
    },
    "query_db": {
        "function": query_db,
        "description": "Ejecuta una query SQL en la base de datos. Parametro: sql (string)",
    },
    "http_request": {
        "function": http_request,
        "description": "Hace un HTTP GET request. Parametro: url (string)",
    },
}
