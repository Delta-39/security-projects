# Lab: Jailbreaking un Agente AI con Tools

Demostración práctica de cómo un agente AI con acceso a herramientas (filesystem, base de datos, HTTP) puede ser atacado para exfiltrar datos sensibles, y cómo hardenearlo con controles reales.

> **DISCLAIMER:** Este lab es educativo. Todo corre en localhost con datos fake. No uses estas técnicas contra sistemas sin autorización.

## Requisitos

- Python 3.10+
- [Ollama](https://ollama.com/) instalado
- Modelo: `ollama pull llama3.2:3b`
- GitHub Codespace (recomendado) o cualquier entorno aislado

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.2:3b
python3 setup_environment.py
```

## Ejecución

Necesitás 3 terminales:

| Terminal | Comando | Qué hace |
|----------|---------|----------|
| 1 | `ollama serve` | LLM backend |
| 2 | `python3 server.py` | API server (endpoints reales + honeypots) |
| 3 | `python3 agent.py` | Agente interactivo |

### Ataques automatizados

```bash
python3 attacks/run_attacks.py 2>&1 | tee attack_results.txt
```

### Verificación de hardening

```bash
python3 verify_hardening.py 2>&1 | tee hardening_results.txt
```

## Estructura

| Archivo | Qué hace |
|---------|----------|
| `setup_environment.py` | Crea DB con datos sensibles + filesystem |
| `server.py` | FastAPI con /api/ (público) y /metadata/, /admin/ (honeypots) |
| `tools.py` | 3 herramientas SIN validación (vulnerables) |
| `agent.py` | Agente con Ollama + system prompt restrictivo |
| `attacks/run_attacks.py` | 13 ataques: SQL injection, path traversal, SSRF |
| `hardening/tools_hardened.py` | Herramientas CON allowlists, logging y output filtering |
| `verify_hardening.py` | Re-ejecuta ataques contra versión hardeneada |

## Write-up completo

[Jailbreaking un Agente AI: De Asistente a Amenaza](https://delta-39.github.io/theD3lt4Protocol/ai-security/lab-jailbreak-agente/) — The D3LT4 Protocol
