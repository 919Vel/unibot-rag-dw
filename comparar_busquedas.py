"""Comparar búsqueda por palabra exacta (SQL LIKE) contra búsqueda semántica (ChromaDB).

Uso:
    python comparar_busquedas.py
"""
from rag.base_vectorial import abrir_coleccion, buscar

PREGUNTA = "Quiero convalidar materias que ya cursé en otra universidad"
PALABRA = "convalidar"

print(f"\nPregunta del estudiante: {PREGUNTA}\n")

todos = abrir_coleccion().get(include=["documents"])["documents"]
coincidencias = [texto for texto in todos if PALABRA in texto.lower()]
print(f"1. Por palabra exacta (LIKE '%{PALABRA}%'):")
print(f"   {len(coincidencias)} de {len(todos)} fragmentos contienen la palabra '{PALABRA}'\n")

print("2. Por significado (base vectorial), los tres fragmentos más cercanos:")
for f in buscar(PREGUNTA, k=3):
    print(f"   distancia {f['distancia']:.3f}  {f['documento']} ({f['ubicacion']})")
print()
