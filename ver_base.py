"""Ver lo que quedó guardado en la base vectorial.

Prueba:  python ver_base.py             (todas las filas, una por renglón)
         python ver_base.py frag-0016   (una fila completa)
"""
import sys

from rag.base_vectorial import abrir_coleccion

coleccion = abrir_coleccion()

if coleccion.count() == 0:
    sys.exit("La base está vacía. Corra primero:  python indexar.py")

if len(sys.argv) == 1:
    # Sin número: se listan todas las filas (como un SELECT * FROM superfresco)
    filas = coleccion.get(include=["documents", "metadatas", "embeddings"])
    todas = zip(filas["ids"], filas["metadatas"], filas["documents"], filas["embeddings"])

    print(f"\n{'id':<11}{'documento':<18}{'texto':<35}vector")
    print("-" * 95)
    for id_, meta, texto, vector in sorted(todas, key=lambda fila: fila[0]):
        documento = meta["documento"][:16]
        inicio = texto.split("\n", 1)[1].replace("\n", " ")[:30] + "..."   # sin la etiqueta
        numeros = ", ".join(f"{n:.4f}" for n in vector[:3])               # 3 de los 768
        print(f"{id_:<11}{documento:<18}{inicio:<35}[{numeros}, ...]")
    print(f"\n{coleccion.count()} filas. Para ver una completa:  python ver_base.py frag-0016")
else:
    # Con número: se muestran las cuatro cosas que guarda esa fila
    fila = coleccion.get(ids=[sys.argv[1]], include=["documents", "metadatas", "embeddings"])
    if not fila["ids"]:
        sys.exit(f"No existe {sys.argv[1]}. Van de frag-0000 a frag-{coleccion.count() - 1:04d}.")
    vector = fila["embeddings"][0]
    meta = fila["metadatas"][0]

    print(f"\nid\n  {fila['ids'][0]}")
    print(f"\ntexto\n{fila['documents'][0]}")
    print(f"\nmetadatos\n  documento: {meta['documento']}\n  ubicacion: {meta['ubicacion']}")
    print(f"\nvector ({len(vector)} números; se muestran los primeros cinco)")
    print("  " + ", ".join(f"{n:.4f}" for n in vector[:5]) + ", ...")
