"""Carga los documentos del cliente en la base vectorial (pasos 0 a 4).

Se corre una vez, y otra vez cada vez que cambien los documentos en Drive:
    python indexar.py
Es re-ejecutable: borra la colección y la vuelve a llenar, así que no duplica.
"""
import time

from rag.base_vectorial import guardar, recrear_coleccion
from rag.drive import sincronizar
from rag.extraer import extraer_documentos
from rag.fragmentar import fragmentar
from rag.vectorizar import vectorizar


def main():
    inicio = time.time()
    sincronizar()                                               # 0. Drive -> documentos/
    bloques = extraer_documentos()                              # 1. Word/PDF -> texto
    print(f"1. Extraer:    {len(bloques)} bloques de texto")
    fragmentos = fragmentar(bloques)                            # 2. texto -> fragmentos
    print(f"2. Fragmentar: {len(fragmentos)} fragmentos")
    vectores = vectorizar([f["texto"] for f in fragmentos])     # 3. fragmentos -> vectores
    print(f"3. Vectorizar: {len(vectores)} vectores de {len(vectores[0])} números cada uno")
    coleccion = recrear_coleccion()
    guardar(coleccion, fragmentos, vectores)                    # 4. vectores -> ChromaDB
    print(f"4. Guardar:    {coleccion.count()} fragmentos en la base vectorial")
    print(f"Listo en {time.time() - inicio:.1f} segundos.")


if __name__ == "__main__":
    main()
