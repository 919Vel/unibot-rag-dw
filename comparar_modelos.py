"""La misma pregunta, con los mismos documentos, contestada por cada modelo.

    python comparar_modelos.py
    python comparar_modelos.py "Compré $85.000, ¿cuántos puntos gané?"

La búsqueda en la base vectorial es igual para todos: lo único que cambia es el
modelo que redacta. Compara los modelos de MODELOS_PARA_COMPARAR (config.py) que
estén descargados. Antes hay que haber corrido  python indexar.py
"""
import sys
import time

import ollama

from config import MODELOS_PARA_COMPARAR
from rag.responder import responder

PREGUNTA = "Vivo en Pasto y voy a pedir un domicilio de $130.000. ¿Cuánto pago de envío?"

pregunta = sys.argv[1] if len(sys.argv) > 1 else PREGUNTA
descargados = [m.model for m in ollama.list().models]
modelos = [m for m in MODELOS_PARA_COMPARAR if m in descargados]
if not modelos:
    raise SystemExit("No hay modelos para comparar. Descargue uno:  ollama pull gemma3:4b")

print(f"\nPregunta: {pregunta}")
for modelo in modelos:
    ollama.generate(model=modelo)                   # lo carga en memoria; ese tiempo no se cuenta
    inicio = time.time()
    respuesta, _ = responder(pregunta, modelo)
    print(f"\n--- {modelo}  ({time.time() - inicio:.1f} segundos)")
    print(respuesta)
    ollama.generate(model=modelo, keep_alive=0)     # libera la memoria antes del siguiente
