"""Ver cómo el modelo de embeddings convierte conceptos universitarios en vectores.

Uso:
    python ver_vector.py
"""
import ollama

from config import MODELO_EMBEDDINGS
from rag.vectorizar import similitud

PALABRAS = ["beca", "auxilio educativo", "parqueadero"]

print(f"\nModelo de embeddings: {MODELO_EMBEDDINGS}\n")

vectores = []
for texto in PALABRAS:
    respuesta = ollama.embed(model=MODELO_EMBEDDINGS, input=texto)
    vector = respuesta.embeddings[0]
    vectores.append(vector)
    muestra = ", ".join(f"{x:.3f}" for x in vector[:6])
    print(f"Texto: {texto}")
    print(f"  Dimensiones: {len(vector)}")
    print(f"  Vector:      [{muestra}, ... ]")
    if len(vectores) > 1:
        print(f"  Similitud con \"{PALABRAS[0]}\": {similitud(vectores[0], vector):.3f}")
    print()
