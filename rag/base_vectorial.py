"""Paso 4. Guardar los fragmentos en la base vectorial (ChromaDB) y buscar en ella.

Usa un cliente ChromaDB persistente reutilizable (singleton) para evitar
reabrir los archivos SQLite/HNSW en disco en cada consulta.

Prueba:  python -m rag.base_vectorial "¿Cómo homologo materias?"
"""
import sys
from typing import Any

import chromadb

from config import CARPETA_BASE, COLECCION, FRAGMENTOS_A_RECUPERAR
from rag.vectorizar import vectorizar

_CLIENTE_CHROMA: Any = None


def _obtener_cliente() -> Any:
    """Devuelve la instancia única del cliente ChromaDB."""
    global _CLIENTE_CHROMA
    if _CLIENTE_CHROMA is None:
        _CLIENTE_CHROMA = chromadb.PersistentClient(path=CARPETA_BASE)
    return _CLIENTE_CHROMA


def reset_cliente() -> None:
    """Reinicia la caché del cliente (útil tras recrear la colección)."""
    global _CLIENTE_CHROMA
    _CLIENTE_CHROMA = None


def abrir_coleccion():
    """Abre (o crea) la colección en la carpeta de la base vectorial."""
    return _obtener_cliente().get_or_create_collection(
        COLECCION,
        metadata={"hnsw:space": "cosine"},
    )


def recrear_coleccion():
    """Borra la colección y la crea vacía: re-indexar nunca duplica fragmentos."""
    cliente = _obtener_cliente()
    if COLECCION in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(COLECCION)
    coleccion = cliente.create_collection(COLECCION, metadata={"hnsw:space": "cosine"})
    return coleccion


def guardar(coleccion, fragmentos: list[dict], vectores: list[list[float]]) -> None:
    """Inserta los fragmentos con sus vectores y metadatos de origen/OCR."""
    coleccion.add(
        ids=[f["id"] for f in fragmentos],
        documents=[f["texto"] for f in fragmentos],
        metadatas=[
            {
                "documento": f["documento"],
                "ubicacion": f["ubicacion"],
                "metodo": f.get("metodo", "digital"),
                "motor_ocr": f.get("motor_ocr") or "digital",
            }
            for f in fragmentos
        ],
        embeddings=vectores,
    )


def buscar(pregunta: str, k: int = FRAGMENTOS_A_RECUPERAR) -> list[dict]:
    """Devuelve los k fragmentos más parecidos semánticamente a la pregunta."""
    coleccion = abrir_coleccion()
    total = coleccion.count()
    if total == 0:
        return []
    vector = vectorizar([pregunta])[0]
    resultado = coleccion.query(query_embeddings=[vector], n_results=min(k, total))
    encontrados = []
    for texto, meta, distancia in zip(
        resultado["documents"][0],
        resultado["metadatas"][0],
        resultado["distances"][0],
    ):
        encontrados.append({
            "texto": texto,
            "documento": meta["documento"],
            "ubicacion": meta["ubicacion"],
            "metodo": meta.get("metodo", "digital"),
            "motor_ocr": meta.get("motor_ocr"),
            "distancia": distancia,
        })
    return encontrados


if __name__ == "__main__":
    pregunta = sys.argv[1] if len(sys.argv) > 1 else "¿Hasta cuándo hay plazo de matrícula ordinaria 2027-1?"
    print(f"\nPregunta: {pregunta}\n")
    for i, f in enumerate(buscar(pregunta), start=1):
        print(f"{i}. distancia {f['distancia']:.3f} · {f['documento']} · {f['ubicacion']} [{f['metodo']}]")
        print("   " + f["texto"].replace("\n", " ")[:160] + "...\n")
