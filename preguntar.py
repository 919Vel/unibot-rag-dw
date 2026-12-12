"""Conversar con UniBot en la consola (Data Warehouse + RAG + Escaneados).

Uso:
    python preguntar.py
"""
from rag.responder import responder

print("UniBot — Asistente Universitario en consola. Escriba 'salir' para terminar.\n")

while True:
    try:
        pregunta = input("Estudiante: ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if not pregunta or pregunta.lower() in {"salir", "exit", "chao"}:
        break
    respuesta, fuentes = responder(pregunta)
    print(f"\nUniBot: {respuesta}")
    if fuentes:
        print("Fuentes:", " | ".join(fuentes))
    print()
