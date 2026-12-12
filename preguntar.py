"""Conversar con el asistente en la consola, sin Telegram.

    python preguntar.py
Sirve para probar el RAG antes de conectarlo a un canal de chat.
"""
import time

from rag.responder import responder

print("Asistente SuperFresco en consola. Escriba 'salir' para terminar.\n")
while True:
    pregunta = input("Usted: ").strip()
    if not pregunta:
        continue
    if pregunta.lower() == "salir":
        break
    inicio = time.time()
    respuesta, fuentes = responder(pregunta)
    print(f"\nFresi: {respuesta}")
    print(f"  ({time.time() - inicio:.1f} s · fuentes: {'; '.join(fuentes) or 'ninguna'})\n")
