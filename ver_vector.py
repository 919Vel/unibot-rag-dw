"""Ver cómo una palabra o una frase se convierte en un vector.

    python ver_vector.py

Escriba una palabra o una frase y presione Enter. Todo lo que escriba después se
compara con la primera: 1 es el mismo significado y 0 es ninguna relación.
"""
import ollama

from config import MODELO_EMBEDDINGS
from rag.vectorizar import similitud

print("Escriba una palabra o una frase. Lo siguiente se compara con la primera.")
print("Enter vacío: empezar de nuevo · todos: ver el vector completo · salir: terminar\n")

primero = None    # el primer texto y su vector: contra él se compara
vector = None     # el último vector calculado

while True:
    texto = input("Texto: ").strip()
    if texto.lower() == "salir":
        break
    if not texto:
        primero = None
        print("  Comparación nueva.\n")
        continue
    if texto.lower() == "todos" and vector:
        print(", ".join(f"{numero:.3f}" for numero in vector), "\n")
        continue

    respuesta = ollama.embed(model=MODELO_EMBEDDINGS, input=texto)   # texto -> vector
    vector = respuesta.embeddings[0]

    print(f"  Tokens:      {respuesta.prompt_eval_count}  (pedazos del texto, más una marca de inicio y otra de fin)")
    print(f"  Dimensiones: {len(vector)}")
    print(f"  Vector:      [{', '.join(f'{numero:.3f}' for numero in vector[:6])}, ... ]")
    if primero:
        print(f'  Parecido con "{primero[0]}": {similitud(primero[1], vector):.2f}')
    else:
        primero = (texto, vector)
    print()
