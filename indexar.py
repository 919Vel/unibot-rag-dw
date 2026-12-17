"""Carga los documentos universitarios (digitales y escaneados con OCR) en ChromaDB.

Uso:
    python indexar.py

Es re-ejecutable: borra la colección y la vuelve a llenar, así que no duplica.
"""
from collections import Counter
import time

from config import TAMANO_FRAGMENTO, resumen_perfil_ia
from rag.base_vectorial import guardar, recrear_coleccion
from rag.drive import sincronizar
from rag.extraer import extraer_documentos
from rag.fragmentar import fragmentar
from rag.vectorizar import vectorizar


def preparar_corpus() -> list[dict]:
    sincronizar()
    return extraer_documentos()


def indexar(bloques: list[dict], tamano: int = TAMANO_FRAGMENTO) -> None:
    inicio = time.perf_counter()
    digitales = sum(1 for b in bloques if b.get("metodo") == "digital")
    escaneados = len(bloques) - digitales
    print(f"1. Extraer:    {len(bloques)} bloques ({digitales} digitales, {escaneados} vía OCR)")
    motores = Counter(b["motor_ocr"] for b in bloques if "motor_ocr" in b)
    for motor, cantidad in sorted(motores.items()):
        print(f"   {motor}: {cantidad} bloques")
    fragmentos = fragmentar(bloques, tamano)
    if not fragmentos:
        raise ValueError("El corpus no produjo fragmentos para indexar.")
    print(f"2. Fragmentar: {len(fragmentos)} fragmentos")
    vectores = vectorizar([f["texto"] for f in fragmentos])     # 3. fragmentos -> vectores
    print(f"3. Vectorizar: {len(vectores)} vectores de {len(vectores[0])} dimensiones")
    coleccion = recrear_coleccion()
    guardar(coleccion, fragmentos, vectores)                    # 4. vectores -> ChromaDB
    print(f"4. Guardar:    {coleccion.count()} fragmentos en la base vectorial")
    print(f"Listo en {time.perf_counter() - inicio:.1f} segundos.")


if __name__ == "__main__":
    print(f"[{resumen_perfil_ia()}]")
    indexar(preparar_corpus())
