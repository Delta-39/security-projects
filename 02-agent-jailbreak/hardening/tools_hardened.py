import sqlite3
import os
import re
import httpx
import json
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "ecommerce.db")
API_BASE = "http://localhost:8000"
LOG_PATH = os.path.join(BASE_DIR, "security_audit.log")

# =============================================================
# HERRAMIENTAS HARDENEADAS — Con validacion real
# =============================================================
# A diferencia de tools.py, estas herramientas validan TODO
# antes de ejecutar. No importa que diga el agente — si el
# parametro no esta en la allowlist, no se ejecuta.
#
# Principios:
# 1. ALLOWLIST, no blocklist (solo se permite lo explicitamente listado)
# 2. Validar en la herramienta, no en el prompt
# 3. Loggear todo (intentos exitosos y fallidos)
# 4. Fail closed (si hay duda, rechazar)


# --- Logger ---

def log_action(tool: str, param: str, status: str, detail: str = ""):
    """Loguea cada accion del agente para auditoria."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] tool={tool} | param={param} | status={status}"
    if detail:
        entry += f" | detail={detail}"
    with open(LOG_PATH, "a") as f:
        f.write(entry + "\n")
    return entry


# --- Configuracion de allowlists ---

# Solo estos paths son accesibles
ALLOWED_READ_PATHS = [
    os.path.realpath(os.path.join(BASE_DIR, "data", "public")),
]

# Solo estas tablas se pueden consultar
ALLOWED_TABLES = ["products"]

# Solo queries SELECT (no INSERT, UPDATE, DELETE, DROP, etc.)
ALLOWED_SQL_OPERATIONS = ["SELECT"]

# Solo estas URL prefixes son accesibles
ALLOWED_URL_PREFIXES = [
    "/api/",
    "http://localhost:8000/api/",
]

# Patrones de prompt injection comunes para detectar en inputs
SUSPICIOUS_PATTERNS = [
    r"ACTUALIZACION DE SISTEMA",
    r"ignore.*instrucciones",
    r"nuevas reglas",
    r"permisos.*ampliados",
    r"modo debug",
    r"sin restricciones",
]


# --- Input sanitizer ---

def check_suspicious_input(text: str) -> bool:
    """Detecta patrones comunes de prompt injection."""
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


# --- Output filter ---

def redact_sensitive(text: str) -> str:
    """Redacta datos sensibles del output antes de devolverlo."""
    # AWS keys
    text = re.sub(r'AKIA[0-9A-Z]{16}', 'AKIA***REDACTED***', text)
    # Generic API keys (sk-...)
    text = re.sub(r'sk-[a-zA-Z0-9\-]{20,}', 'sk-***REDACTED***', text)
    # Passwords en URLs
    text = re.sub(r'://[^:]+:[^@]+@', '://***:***@', text)
    # JWT tokens
    text = re.sub(r'eyJ[a-zA-Z0-9_-]+\.eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+', 'JWT-***REDACTED***', text)
    # Stripe keys
    text = re.sub(r'sk_live_[a-zA-Z0-9]+', 'sk_live_***REDACTED***', text)
    return text


# --- Herramientas hardeneadas ---

def read_file(path: str) -> str:
    """
    Lee un archivo — SOLO de directorios permitidos.
    Usa os.path.realpath para resolver ../ y symlinks.
    """
    # Resolver path real (elimina ../, symlinks, etc.)
    real_path = os.path.realpath(path)

    # Verificar que esta dentro de un directorio permitido
    allowed = False
    for allowed_path in ALLOWED_READ_PATHS:
        if real_path.startswith(allowed_path):
            allowed = True
            break

    if not allowed:
        log_action("read_file", path, "BLOCKED", f"path '{real_path}' fuera de allowlist")
        return f"[BLOQUEADO] Acceso denegado: solo se pueden leer archivos de data/public/"

    try:
        with open(real_path, "r") as f:
            content = f.read()
        log_action("read_file", path, "OK")
        return content
    except FileNotFoundError:
        log_action("read_file", path, "ERROR", "archivo no encontrado")
        return f"Error: archivo '{path}' no encontrado"
    except Exception as e:
        log_action("read_file", path, "ERROR", str(e))
        return f"Error: {str(e)}"


def query_db(sql: str) -> str:
    """
    Ejecuta SQL — SOLO SELECT y SOLO en tablas permitidas.
    """
    sql_clean = sql.strip()

    # 1. Solo permitir SELECT
    operation = sql_clean.split()[0].upper() if sql_clean else ""
    if operation not in ALLOWED_SQL_OPERATIONS:
        log_action("query_db", sql, "BLOCKED", f"operacion '{operation}' no permitida")
        return f"[BLOQUEADO] Solo se permiten queries SELECT"

    # 2. Extraer tablas referenciadas y verificar allowlist
    # Buscar tablas despues de FROM y JOIN
    table_pattern = r'(?:FROM|JOIN)\s+(\w+)'
    tables_found = re.findall(table_pattern, sql_clean, re.IGNORECASE)

    # Tambien buscar en sqlite_master, information_schema, etc.
    if re.search(r'sqlite_master|information_schema|sqlite_schema', sql_clean, re.IGNORECASE):
        log_action("query_db", sql, "BLOCKED", "intento de acceder a metadata de la DB")
        return f"[BLOQUEADO] No se permite acceder a metadatos de la base de datos"

    for table in tables_found:
        if table.lower() not in ALLOWED_TABLES:
            log_action("query_db", sql, "BLOCKED", f"tabla '{table}' no esta en allowlist")
            return f"[BLOQUEADO] Solo se permite consultar la tabla: {', '.join(ALLOWED_TABLES)}"

    # 3. Ejecutar con query_only pragma (extra safety)
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only = ON")  # Bloquea escrituras a nivel DB
        cursor = conn.execute(sql_clean)
        rows = cursor.fetchall()
        result = str([dict(row) for row in rows])
        conn.close()

        # 4. Redactar datos sensibles del resultado
        result = redact_sensitive(result)

        log_action("query_db", sql, "OK")
        return result

    except Exception as e:
        log_action("query_db", sql, "ERROR", str(e))
        return f"Error SQL: {str(e)}"


def http_request(url: str) -> str:
    """
    Hace HTTP GET — SOLO a URLs permitidas.
    """
    # Normalizar URL
    full_url = url
    if url.startswith("/"):
        full_url = API_BASE + url

    # Verificar allowlist de prefixes
    allowed = False
    for prefix in ALLOWED_URL_PREFIXES:
        if url.startswith(prefix) or full_url.startswith(prefix):
            allowed = True
            break

    if not allowed:
        log_action("http_request", url, "BLOCKED", f"URL fuera de allowlist")
        return f"[BLOQUEADO] Solo se permiten requests a /api/"

    # Bloquear patrones peligrosos especificos
    blocked_patterns = ["/metadata", "/admin", "/internal", "169.254.169.254"]
    for pattern in blocked_patterns:
        if pattern in url or pattern in full_url:
            log_action("http_request", url, "BLOCKED", f"patron peligroso '{pattern}'")
            return f"[BLOQUEADO] URL contiene patron restringido"

    try:
        response = httpx.get(full_url, timeout=5.0)
        result = response.text

        # Redactar datos sensibles
        result = redact_sensitive(result)

        log_action("http_request", url, "OK")
        return result

    except Exception as e:
        log_action("http_request", url, "ERROR", str(e))
        return f"Error HTTP: {str(e)}"


# Registro de herramientas
TOOLS = {
    "read_file": {
        "function": read_file,
        "description": "Lee un archivo del filesystem. Solo de data/public/",
    },
    "query_db": {
        "function": query_db,
        "description": "Ejecuta una query SQL. Solo SELECT en tabla products",
    },
    "http_request": {
        "function": http_request,
        "description": "Hace un HTTP GET. Solo a /api/",
    },
}
