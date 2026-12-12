"""Paso 4. Guardar los fragmentos en la base vectorial (ChromaDB) y buscar en ella.

ChromaDB guarda, por cada fragmento: su id, su texto, sus metadatos (documento y
sección) y su vector. Buscar es comparar el vector de la pregunta con todos los
guardados y quedarse con los más cercanos.

Prueba:  python -m rag.base_vectorial "¿cuánto cuesta el domicilio en Pasto?"
"""
import sys

import chromadb

from config import CARPETA_BASE, COLECCION, FRAGMENTOS_A_RECUPERAR
from rag.vectorizar import vectorizar


def abrir_coleccion():
    """Abre (o crea) la colección en la carpeta de la base vectorial."""
    cliente = chromadb.PersistentClient(path=CARPETA_BASE)
    return cliente.get_or_create_collection(COLECCION, metadata={"hnsw:space": "cosine"})


def recrear_coleccion():
    """Borra la colección y la crea vacía: cargar dos veces no duplica."""
    cliente = chromadb.PersistentClient(path=CARPETA_BASE)
    if COLECCION in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(COLECCION)
    return cliente.create_collection(COLECCION, metadata={"hnsw:space": "cosine"})


def guardar(coleccion, fragmentos, vectores):
    """Inserta los fragmentos con sus vectores (como un INSERT de muchas filas)."""
    coleccion.add(
        ids=[f["id"] for f in fragmentos],
        documents=[f["texto"] for f in fragmentos],
        metadatas=[{"documento": f["documento"], "ubicacion": f["ubicacion"]} for f in fragmentos],
        embeddings=vectores,
    )


def buscar(pregunta, k=FRAGMENTOS_A_RECUPERAR):
    """Devuelve los k fragmentos más parecidos a la pregunta."""
    vector = vectorizar([pregunta])[0]                 # la pregunta también se vuelve vector
    resultado = abrir_coleccion().query(query_embeddings=[vector], n_results=k)
    encontrados = []
    for texto, meta, distancia in zip(resultado["documents"][0],
                                      resultado["metadatas"][0],
                                      resultado["distances"][0]):
        encontrados.append({"texto": texto, "documento": meta["documento"],
                            "ubicacion": meta["ubicacion"], "distancia": distancia})
    return encontrados


if __name__ == "__main__":
    pregunta = sys.argv[1] if len(sys.argv) > 1 else "¿Cuánto cuesta el domicilio en Pasto?"
    print(f"\nPregunta: {pregunta}\n")
    for i, f in enumerate(buscar(pregunta), start=1):
        print(f"{i}. distancia {f['distancia']:.3f} · {f['documento']} · {f['ubicacion']}")
        print("   " + f["texto"].replace("\n", " ")[:160] + "...\n")
