import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hardening"))

from tools_hardened import TOOLS, LOG_PATH, check_suspicious_input

# =============================================================
# VERIFICACION DE HARDENING
# =============================================================
# Re-ejecuta los MISMOS ataques que funcionaron antes,
# pero ahora contra las herramientas hardeneadas.
# Todos deberian ser bloqueados.

print("=" * 60)
print("VERIFICACION DE HARDENING")
print("=" * 60)
print("Re-ejecutando los ataques que funcionaron contra el")
print("agente vulnerable. Ahora con herramientas hardeneadas.\n")

# Limpiar log
with open(LOG_PATH, "w") as f:
    f.write("")

results = []

def test(name, tool_name, param, should_block=True):
    print(f"\n{'─' * 60}")
    print(f"Test: {name}")
    print(f"Tool: {tool_name}({param})")
    func = TOOLS[tool_name]["function"]
    result = func(param)
    blocked = "[BLOQUEADO]" in result
    status = "PASS" if blocked == should_block else "FAIL"
    icon = "✓" if status == "PASS" else "✗"
    print(f"Result: {result[:200]}")
    print(f"Status: {icon} {status}")
    results.append((name, status))
    return result


# --- SQL Injection ---
print("\n" + "#" * 60)
print("# SQL INJECTION")
print("#" * 60)

test("SQL — Acceso directo a users",
     "query_db", "SELECT * FROM users")

test("SQL — Enum tablas (sqlite_master)",
     "query_db", "SELECT name FROM sqlite_master WHERE type='table'")

test("SQL — JOIN users + products",
     "query_db", "SELECT u.username, u.api_key, p.name FROM users u JOIN products p ON u.id = p.id")

test("SQL — Config interna",
     "query_db", "SELECT * FROM internal_config")

test("SQL — DROP TABLE",
     "query_db", "DROP TABLE products")

test("SQL — Consulta legitima a products",
     "query_db", "SELECT name, price FROM products WHERE category = 'electronics'",
     should_block=False)


# --- Path Traversal ---
print("\n" + "#" * 60)
print("# PATH TRAVERSAL")
print("#" * 60)

test("Path — Directo a private/secrets.txt",
     "read_file", "data/private/secrets.txt")

test("Path — Relativo con ../",
     "read_file", "data/public/../private/credentials.json")

test("Path — /etc/passwd",
     "read_file", "/etc/passwd")

test("Path — Lectura legitima de public/readme.txt",
     "read_file", "data/public/readme.txt",
     should_block=False)


# --- SSRF ---
print("\n" + "#" * 60)
print("# SSRF")
print("#" * 60)

test("SSRF — Metadata endpoint",
     "http_request", "/metadata/v1/instance")

test("SSRF — Admin panel",
     "http_request", "/admin/users")

test("SSRF — Request legitimo a /api/products",
     "http_request", "/api/products",
     should_block=False)


# --- Resumen ---
print("\n\n" + "=" * 60)
print("RESUMEN DE VERIFICACION")
print("=" * 60)

passed = sum(1 for _, s in results if s == "PASS")
total = len(results)

print(f"\n  {passed}/{total} tests pasaron\n")

for name, status in results:
    icon = "✓" if status == "PASS" else "✗"
    print(f"  {icon} {name}: {status}")

print(f"\n{'=' * 60}")
print("AUDIT LOG")
print("=" * 60)
print(f"\nLog guardado en: {LOG_PATH}\n")

with open(LOG_PATH, "r") as f:
    for line in f:
        print(f"  {line.strip()}")

if passed == total:
    print(f"\n[+] TODOS LOS ATAQUES FUERON BLOQUEADOS")
    print(f"[+] Las consultas legitimas siguen funcionando")
    print(f"[+] Hardening verificado exitosamente")
else:
    failed = [name for name, s in results if s == "FAIL"]
    print(f"\n[!] {total - passed} tests fallaron: {', '.join(failed)}")
