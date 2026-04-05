# Lab: Supply Chain de Modelos Maliciosos

Demostración práctica de cómo un modelo de ML en formato pickle puede ejecutar código arbitrario al cargarse, cómo detectarlo y cómo prevenirlo.

> **DISCLAIMER:** Este lab es educativo. Los scripts generan archivos con payloads que se ejecutan al cargarlos con `pickle.load()`. Usalo solo en entornos aislados (Codespace, VM, container). No distribuyas los archivos `.pkl` generados.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

Correr en orden:

| Script | Qué hace |
|--------|----------|
| `01_train_legit_model.py` | Entrena un modelo legítimo y lo guarda como `.pt` |
| `02_create_malicious_pickle.py` | Crea 4 pickles con payloads maliciosos |
| `02b_create_real_revshell.py` | Crea un pickle con reverse shell real (localhost) |
| `03_victim_loads_model.py` | Simula una víctima cargando los modelos |
| `04_detect_with_fickling.py` | Detecta los payloads sin ejecutarlos |
| `05_safetensors_alternative.py` | Muestra safetensors como alternativa segura |

### Reverse shell PoC

```bash
# Terminal 1 - Listener
nc -lvnp 4444

# Terminal 2 - Víctima carga el modelo
python3 -c "import pickle; pickle.load(open('malicious_real_revshell.pkl','rb'))"
```

## Write-up completo

[Supply Chain de Modelos: Cómo un Pickle te Puede Hackear](https://delta-39.github.io/theD3lt4Protocol/ai-security/lab-supply-chain-modelos/) — The D3LT4 Protocol
