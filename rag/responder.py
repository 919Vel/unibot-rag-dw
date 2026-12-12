"""Paso 5. Responder: buscar los fragmentos y pedirle al modelo que redacte.

Esto es el RAG (Retrieval-Augmented Generation, generación aumentada por
recuperación): el modelo no responde "de memoria", responde leyendo los
fragmentos que encontró la búsqueda.

Este archivo no sabe nada de Telegram ni de WhatsApp: recibe una pregunta y
devuelve una respuesta. Por eso el mismo núcleo sirve para cualquier canal.

Prueba:  python -m rag.responder "¿Hasta cuándo puedo devolver una leche?"
"""
import sys

import ollama

from config import DISTANCIA_MAXIMA, MODELO_LLM
from rag.base_vectorial import buscar

INSTRUCCIONES = """Eres Fresi, el asistente virtual de SuperFresco, una cadena de supermercados de Colombia.
Atiendes a clientes por chat: responde en español, con tono amable, en un máximo de cinco frases.
Responde SOLO con la información del CONTEXTO. No inventes precios, plazos, horarios ni direcciones.
Si el CONTEXTO no trae la respuesta, dilo con franqueza e invita a escribir a servicio@superfresco.example."""

SIN_INFORMACION = ("No encuentro esa información en los documentos de SuperFresco. "
                   "Puede escribirnos a servicio@superfresco.example y con gusto le ayudamos.")


def armar_contexto(fragmentos):
    """Une los fragmentos encontrados en un solo texto para el modelo."""
    return "\n\n".join(f["texto"] for f in fragmentos)


def responder(pregunta, modelo=MODELO_LLM):
    """Devuelve (respuesta, fuentes) para una pregunta del cliente."""
    fragmentos = buscar(pregunta)                                  # R: recuperar
    if not fragmentos or fragmentos[0]["distancia"] > DISTANCIA_MAXIMA:  # nada se parece a la pregunta:
        return SIN_INFORMACION, []                                 # no se le pregunta al modelo
    mensajes = [
        {"role": "system", "content": INSTRUCCIONES},
        {"role": "user", "content": f"CONTEXTO:\n{armar_contexto(fragmentos)}\n\n"
                                    f"PREGUNTA DEL CLIENTE: {pregunta}"},   # A: aumentar
    ]
    salida = ollama.chat(model=modelo, messages=mensajes,
                         options={"temperature": 0.2}, think=False)  # G: generar
    fuentes = []
    for f in fragmentos:                                           # documentos usados, sin repetir
        fuente = f"{f['documento']} ({f['ubicacion']})"
        if fuente not in fuentes:
            fuentes.append(fuente)
    return salida.message.content.strip(), fuentes


if __name__ == "__main__":
    pregunta = sys.argv[1] if len(sys.argv) > 1 else "¿Hasta cuándo puedo devolver una leche dañada?"
    respuesta, fuentes = responder(pregunta)
    print(f"\nCliente: {pregunta}\n\nFresi: {respuesta}\n")
    print("Fuentes consultadas:")
    for fuente in fuentes or ["ninguna: la pregunta no se parece a ningún documento"]:
        print(f"  - {fuente}")
