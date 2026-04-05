import ast
from fickling.fickle import Pickled
import fickling

# =============================================================
# DETECCION CON FICKLING
# =============================================================
# Fickling analiza archivos pickle SIN ejecutarlos.
# Desensambla el pickle y busca llamadas peligrosas como:
# - os.system, subprocess.call, exec, eval
# - __reduce__ con funciones sospechosas
#
# Es como un decompiler: te muestra que haria el pickle
# si lo cargaras, pero sin correr el codigo.

files_to_scan = [
    ("malicious_file_creation.pkl", "Payload: File Creation"),
    ("malicious_env_stealer.pkl", "Payload: Env Stealer"),
    ("malicious_reverse_shell.pkl", "Payload: Reverse Shell"),
    ("malicious_trojan_model.pkl", "Payload: Trojan Model"),
    ("malicious_real_revshell.pkl", "Payload: Real Reverse Shell"),
]

print("=" * 60)
print("ANALISIS DE SEGURIDAD CON FICKLING")
print("=" * 60)

# Primero: scan rapido seguro/peligroso
print("\n--- SCAN RAPIDO ---\n")
for filename, description in files_to_scan:
    try:
        safe = fickling.is_likely_safe(filename)
        status = "[OK]  SEGURO" if safe else "[!!!] PELIGROSO"
        print(f"  {status} — {filename}")
    except Exception as e:
        print(f"  [ERROR] {filename}: {e}")


# Segundo: analisis detallado de cada payload
print(f"\n\n{'=' * 60}")
print("ANALISIS DETALLADO — QUE EJECUTARIA CADA PICKLE")
print("=" * 60)

for filename, description in files_to_scan:
    print(f"\n{'─' * 60}")
    print(f"[*] {filename} ({description})")
    print(f"{'─' * 60}")

    try:
        with open(filename, "rb") as f:
            p = Pickled.load(f)

            # Mostrar imports peligrosos
            unsafe = list(p.unsafe_imports())
            if unsafe:
                print(f"\n    Imports peligrosos encontrados:")
                for imp in unsafe:
                    # Extraer el nombre del modulo y la funcion
                    module = imp.module if hasattr(imp, 'module') else '?'
                    names = [a.name for a in imp.names] if hasattr(imp, 'names') else ['?']
                    print(f"      from {module} import {', '.join(names)}")

            # Mostrar el codigo que ejecutaria (decompilado)
            print(f"\n    Codigo que se ejecutaria al cargar:")
            print(f"    {'·' * 40}")
            # Convertir AST a codigo legible
            try:
                source = ast.unparse(p.ast)
                for line in source.split('\n'):
                    print(f"    {line}")
            except Exception:
                print(f"    {ast.dump(p.ast, indent=4)}")
            print(f"    {'·' * 40}")

    except Exception as e:
        print(f"    [ERROR] {e}")

print(f"\n{'=' * 60}")
print("CONCLUSION")
print("=" * 60)
print("""
Fickling analizo los archivos SIN ejecutarlos.
Pudo decompilar el pickle y mostrar el codigo exacto
que se ejecutaria con pickle.load().

Esto demuestra que:
  1. Los payloads son detectables ANTES de cargarlos
  2. fickling puede integrarse en pipelines de CI/CD
  3. Cualquier pickle de fuente no confiable debe escanearse
""")
