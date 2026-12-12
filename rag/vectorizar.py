"""Paso 3. Convertir texto en vectores (embeddings) con un modelo de Ollama.

Un embedding es una lista de números que representa el SIGNIFICADO de un texto.
Dos textos que dicen lo mismo con otras palabras quedan con vectores parecidos.

Prueba:  python -m rag.vectorizar
"""
import math

import ollama

from config import MODELO_EMBEDDINGS


def vectorizar(textos):
    """Recibe una lista de textos y devuelve una lista de vectores."""
    respuesta = ollama.embed(model=MODELO_EMBEDDINGS, input=textos)
    return respuesta.embeddings


def similitud(a, b):
    """Similitud coseno: 1 = mismo significado, 0 = nada que ver."""
    producto = sum(x * y for x, y in zip(a, b))
    norma_a = math.sqrt(sum(x * x for x in a))
    norma_b = math.sqrt(sum(y * y for y in b))
    return producto / (norma_a * norma_b)


if __name__ == "__main__":
    frases = ["Quiero devolver una leche que salió dañada",
              "¿Me reembolsan un producto en mal estado?",
              "¿Cómo se preparan unas crispetas?"]
    vectores = vectorizar(frases)
    print(f"\nCada frase se convierte en un vector de {len(vectores[0])} números.")
    print(f"Los primeros cinco de la frase 1: {[round(x, 4) for x in vectores[0][:5]]}\n")
    print(f"Frase 1 vs frase 2 (mismo tema, otras palabras): {similitud(vectores[0], vectores[1]):.3f}")
    print(f"Frase 1 vs frase 3 (otro tema):                  {similitud(vectores[0], vectores[2]):.3f}")
