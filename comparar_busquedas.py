"""Compara dos formas de buscar sobre los mismos fragmentos.

    python comparar_busquedas.py
    python comparar_busquedas.py "Algo barato para el almuerzo" barato

1. Por palabra exacta, como un  WHERE texto LIKE '%palabra%'  de SQL.
2. Por significado, en la base vectorial.

Antes hay que haber corrido  python indexar.py
"""
import sys

from rag.base_vectorial import abrir_coleccion, buscar

pregunta = sys.argv[1] if len(sys.argv) > 1 else "Quiero regresar un yogur que huele feo"
palabra = sys.argv[2] if len(sys.argv) > 2 else "regresar"

textos = abrir_coleccion().get()["documents"]          # todos los fragmentos guardados
con_la_palabra = [t for t in textos if palabra.lower() in t.lower()]

print(f"\nPregunta del cliente: {pregunta}\n")
print(f"1. Por palabra exacta (como LIKE '%{palabra}%' en SQL):")
print(f"   {len(con_la_palabra)} de {len(textos)} fragmentos contienen la palabra '{palabra}'\n")
print("2. Por significado (base vectorial), los tres fragmentos más cercanos:")
for f in buscar(pregunta, k=3):
    print(f"   distancia {f['distancia']:.3f}  {f['documento']} ({f['ubicacion']})")
