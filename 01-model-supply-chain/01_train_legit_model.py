import torch
import torch.nn as nn
import numpy as np

# =============================================================
# PASO 1: Definir la arquitectura de la red neuronal
# =============================================================
# Una red neuronal es basicamente una funcion matematica con
# "capas" que transforman datos de entrada en una prediccion.
#
# Nuestra red recibe una imagen de 28x28 pixeles (= 784 numeros)
# y dice que digito es (0-9, o sea 10 opciones).
#
# Es como un embudo:
#   784 numeros entran -> se comprimen a 128 -> salen 10 scores
#   El score mas alto = la prediccion del modelo

class SimpleClassifier(nn.Module):
    def __init__(self):
        super().__init__()
        # Capa 1: de 784 inputs a 128 neuronas
        self.layer1 = nn.Linear(784, 128)
        # Funcion de activacion: "si el valor es negativo, ponelo en 0"
        # Sin esto la red seria una funcion lineal aburrida
        self.relu = nn.ReLU()
        # Capa 2: de 128 neuronas a 10 outputs (uno por digito)
        self.layer2 = nn.Linear(128, 10)

    def forward(self, x):
        # Este metodo define como fluyen los datos por la red
        x = self.layer1(x)   # Transformar 784 -> 128
        x = self.relu(x)     # Activacion (quitar negativos)
        x = self.layer2(x)   # Transformar 128 -> 10
        return x


# =============================================================
# PASO 2: Crear datos fake para entrenar
# =============================================================
# Normalmente usarias el dataset MNIST real (70K imagenes de
# digitos escritos a mano). Pero para este lab no necesitamos
# un modelo bueno, solo uno que exista y se pueda guardar.
# Asi que generamos datos random.

print("[*] Generando datos de entrenamiento fake...")
# 1000 "imagenes" de 784 pixeles cada una (valores entre 0 y 1)
X_train = torch.randn(1000, 784)
# 1000 labels random (digitos del 0 al 9)
y_train = torch.randint(0, 10, (1000,))

print(f"    Datos: {X_train.shape[0]} muestras, {X_train.shape[1]} features")
print(f"    Labels: {y_train.shape[0]} valores (0-9)")


# =============================================================
# PASO 3: Entrenar el modelo
# =============================================================
# Entrenar = ajustar los numeros internos (pesos) de la red
# para que sus predicciones se acerquen a las labels reales.
#
# - Loss function: mide que tan equivocado esta el modelo
# - Optimizer: ajusta los pesos para reducir el error
# - Epoch: una pasada completa por todos los datos

print("\n[*] Entrenando modelo...")
model = SimpleClassifier()

# CrossEntropyLoss: la loss function estandar para clasificacion
criterion = nn.CrossEntropyLoss()
# Adam: el optimizer mas usado, ajusta los pesos automaticamente
# lr=0.001 = learning rate, que tan grandes son los ajustes
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

# Entrenar por 5 epochs (5 pasadas por los datos)
for epoch in range(5):
    optimizer.zero_grad()        # Limpiar gradientes anteriores
    outputs = model(X_train)     # Pasar datos por la red
    loss = criterion(outputs, y_train)  # Calcular error
    loss.backward()              # Calcular como ajustar pesos
    optimizer.step()             # Aplicar ajustes

    print(f"    Epoch {epoch+1}/5 -- Loss: {loss.item():.4f}")


# =============================================================
# PASO 4: Guardar el modelo con torch.save()
# =============================================================
# Aca esta la clave de todo el lab:
# torch.save() usa PICKLE por detras para serializar el modelo.
# Pickle convierte objetos Python a bytes (para guardar en disco).
# El problema: pickle puede guardar Y EJECUTAR codigo arbitrario.
#
# Este modelo es legitimo, pero en el paso 2 del lab vamos a
# crear uno que tiene codigo malicioso escondido.

MODEL_PATH = "legit_model.pt"
torch.save(model.state_dict(), MODEL_PATH)
print(f"\n[+] Modelo guardado en: {MODEL_PATH}")


# =============================================================
# PASO 5: Verificar que funciona cargandolo
# =============================================================
print("\n[*] Verificando: cargando el modelo guardado...")
loaded_model = SimpleClassifier()
loaded_model.load_state_dict(torch.load(MODEL_PATH, weights_only=True))
loaded_model.eval()  # Modo evaluacion (no entrenamiento)

# Hacer una prediccion con un dato random
test_input = torch.randn(1, 784)
with torch.no_grad():  # No calcular gradientes (no estamos entrenando)
    prediction = loaded_model(test_input)
    predicted_digit = prediction.argmax().item()

print(f"    Input random -> Prediccion: digito {predicted_digit}")
print(f"\n[+] Modelo legitimo funcionando correctamente.")

import os
print(f"[*] Archivo: {MODEL_PATH} ({os.path.getsize(MODEL_PATH)} bytes)")
