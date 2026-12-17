"""Comparar modelos locales de Ollama ante la misma consulta universitaria híbrida.

Uso:
    python comparar_modelos.py
"""
import time

import ollama

from config import MODELOS_PARA_COMPARAR
from rag.responder import responder

PREGUNTA = (
    "¿Cuánto cuesta el semestre de Ingeniería de Datos en Popayán y hasta qué fecha "
    "hay plazo de matrícula ordinaria en 2027-1 según la Resolución 042?"
)

descargados = {m.model for m in ollama.list().models}
disponibles = [m for m in MODELOS_PARA_COMPARAR if m in descargados]
if not disponibles:
    raise SystemExit("No hay modelos de MODELOS_PARA_COMPARAR descargados en Ollama.")

print(f"\nPregunta: {PREGUNTA}\n")
for modelo in disponibles:
    inicio = time.time()
    respuesta, fuentes = responder(PREGUNTA, modelo=modelo)
    segundos = time.time() - inicio
    print(f"=== {modelo} ({segundos:.1f} s) ===")
    print(respuesta)
    print(f"Fuentes: {', '.join(fuentes)}\n")
