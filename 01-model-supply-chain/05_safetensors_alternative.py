import torch
import torch.nn as nn
from safetensors.torch import save_file, load_file
import os
import pickle

# =============================================================
# SAFETENSORS: LA ALTERNATIVA SEGURA
# =============================================================
# safetensors es un formato creado por Hugging Face que SOLO
# guarda tensores (datos numericos). No puede contener codigo
# Python, no usa pickle, y no ejecuta nada al cargarse.
#
# Es como la diferencia entre un .txt y un .exe:
# - pickle (.pt) = puede contener codigo ejecutable
# - safetensors (.safetensors) = solo datos, nunca codigo


# Paso 1: Crear un modelo con pesos reales
print("[*] Creando modelo con pesos reales...")

class SimpleClassifier(nn.Module):
    def __init__(self):
        super().__init__()
        self.layer1 = nn.Linear(784, 128)
        self.relu = nn.ReLU()
        self.layer2 = nn.Linear(128, 10)

    def forward(self, x):
        x = self.layer1(x)
        x = self.relu(x)
        x = self.layer2(x)
        return x

model = SimpleClassifier()


# Paso 2: Guardar con torch.save (pickle — INSEGURO)
print("\n[*] Guardando con torch.save() (usa pickle)...")
torch.save(model.state_dict(), "model_pickle.pt")
pickle_size = os.path.getsize("model_pickle.pt")
print(f"    model_pickle.pt — {pickle_size} bytes")
print(f"    Formato: pickle (PUEDE contener codigo)")


# Paso 3: Guardar con safetensors (SEGURO)
print("\n[*] Guardando con safetensors...")
save_file(model.state_dict(), "model_safe.safetensors")
safe_size = os.path.getsize("model_safe.safetensors")
print(f"    model_safe.safetensors — {safe_size} bytes")
print(f"    Formato: safetensors (SOLO datos numericos)")


# Paso 4: Comparar tamanios
print(f"\n[*] Comparacion de tamanio:")
print(f"    pickle:      {pickle_size:,} bytes")
print(f"    safetensors: {safe_size:,} bytes")
diff_pct = ((safe_size - pickle_size) / pickle_size) * 100
print(f"    Diferencia:  {diff_pct:+.1f}%")


# Paso 5: Cargar desde safetensors y verificar que funciona
print("\n[*] Cargando modelo desde safetensors...")
loaded_weights = load_file("model_safe.safetensors")

new_model = SimpleClassifier()
new_model.load_state_dict(loaded_weights)
new_model.eval()

# Verificar que las predicciones son identicas
test_input = torch.randn(1, 784)
with torch.no_grad():
    original_pred = model(test_input)
    loaded_pred = new_model(test_input)

match = torch.allclose(original_pred, loaded_pred)
print(f"    Predicciones identicas? {match}")


# Paso 6: Intentar meter un payload en safetensors
print("\n[*] Intentando inyectar codigo en safetensors...")
print("    safetensors solo acepta tensores (datos numericos).")
print("    No hay manera de meter __reduce__, exec, ni codigo.")

try:
    # Intentar guardar algo que no sea un tensor
    payload = {"malicious": "exec('import os; os.system(\"echo pwned\")')"}
    save_file(payload, "should_fail.safetensors")
    print("    [!!!] Esto no deberia pasar...")
except Exception as e:
    print(f"    [OK] Rechazo el payload: {type(e).__name__}")
    print(f"         {str(e)[:100]}")


# Paso 7: Mostrar defensa con weights_only=True de PyTorch
print("\n" + "=" * 60)
print("BONUS: weights_only=True (defensa de PyTorch 2.0+)")
print("=" * 60)
print("\n[*] Cargando modelo LEGITIMO con weights_only=True...")
try:
    loaded = torch.load("model_pickle.pt", weights_only=True)
    print("    [OK] Modelo legitimo carga sin problemas")
except Exception as e:
    print(f"    [ERROR] {e}")

print("\n[*] Cargando modelo MALICIOSO con weights_only=True...")
try:
    loaded = torch.load("malicious_trojan_model.pkl", weights_only=True)
    print("    [!!!] Esto no deberia pasar...")
except Exception as e:
    print(f"    [BLOQUEADO] PyTorch rechazo el archivo:")
    print(f"    {str(e)[:200]}")


# Resumen
print("\n" + "=" * 60)
print("RESUMEN")
print("=" * 60)
print("""
  pickle (.pt)         -> Puede contener codigo. PELIGROSO.
  safetensors          -> Solo datos. SEGURO.
  weights_only=True    -> Bloquea payloads en pickle.

  Regla: NUNCA uses torch.load() sin weights_only=True
  Mejor: Usa safetensors siempre que puedas.
""")
