"""Inspeccionar los fragmentos guardados en la base vectorial (ChromaDB).

Uso:
    python ver_base.py            # lista resumida de todos los fragmentos
    python ver_base.py frag-0005  # detalle completo de un fragmento
"""
import sys

from rag.base_vectorial import abrir_coleccion

coleccion = abrir_coleccion()

if len(sys.argv) == 1:
    filas = coleccion.get(include=["documents", "metadatas", "embeddings"])
    print(f"\n{len(filas['ids'])} fragmentos en la colección '{coleccion.name}':\n")
    print(f"{'id':10s} {'metodo':14s} {'documento':26s} {'texto':32s} vector")
    print("-" * 112)
    for id_, doc, meta, vec in zip(
        filas["ids"], filas["documents"], filas["metadatas"], filas["embeddings"]
    ):
        inicio_doc = doc.split("\n", 1)[-1].replace("\n", " ")[:29] + "..."
        inicio_vec = "[" + ", ".join(f"{x:.4f}" for x in vec[:3]) + ", ...]"
        metodo = meta.get("metodo", "digital")
        print(f"{id_:10s} {metodo:14s} {meta['documento'][:24]:26s} {inicio_doc:32s} {inicio_vec}")
    print("\nPara ver una fila completa:  python ver_base.py frag-0000\n")
else:
    id_ = sys.argv[1]
    fila = coleccion.get(ids=[id_], include=["documents", "metadatas", "embeddings"])
    if not fila["ids"]:
        raise SystemExit(f"No existe '{id_}'.")
    print(f"\nid:        {id_}")
    print(f"metadatos: {fila['metadatas'][0]}")
    print(f"vector:    {len(fila['embeddings'][0])} dimensiones")
    print(f"\ntexto:\n{fila['documents'][0]}\n")
