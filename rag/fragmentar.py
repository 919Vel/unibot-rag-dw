"""Paso 2. Partir los bloques en fragmentos pequeños, con sus metadatos.

¿Por qué partir? Porque al modelo se le pasan solo los 3 o 4 trozos más
relevantes, no el documento entero. Un fragmento debe ser lo bastante corto para
hablar de UNA cosa y lo bastante largo para entenderse solo.

Cada fragmento lleva un encabezado con su documento y su sección: así el
fragmento conserva el contexto aunque se lea suelto.

Prueba:  python -m rag.fragmentar
"""
from config import TAMANO_FRAGMENTO
from rag.extraer import extraer_documentos


def nombre_legible(archivo):
    """'Politica_Cambios_Devoluciones.pdf' -> 'Politica Cambios Devoluciones'."""
    return archivo.rsplit(".", 1)[0].replace("_", " ")


def fragmentar(bloques, tamano=TAMANO_FRAGMENTO):
    """Acumula líneas hasta llegar al tamaño máximo y ahí corta un fragmento."""
    fragmentos = []
    for bloque in bloques:
        encabezado = f"[{nombre_legible(bloque['documento'])} - {bloque['ubicacion']}]\n"
        lineas = [l.strip() for l in bloque["texto"].splitlines() if l.strip()]
        actual = ""
        for linea in lineas:
            if actual and len(actual) + len(linea) > tamano:   # ya no cabe: se corta
                fragmentos.append(crear(bloque, encabezado + actual, len(fragmentos)))
                actual = ultima_linea(actual)                  # solapamiento: se repite la última línea
            actual += linea + "\n"
        if actual.strip():
            fragmentos.append(crear(bloque, encabezado + actual, len(fragmentos)))
    return fragmentos


def ultima_linea(texto):
    """Devuelve la última línea del texto (para que el corte no pierda el hilo)."""
    return texto.strip().splitlines()[-1] + "\n"


def crear(bloque, texto, numero):
    return {"id": f"frag-{numero:04d}",          # identificador único en la base
            "documento": bloque["documento"],
            "ubicacion": bloque["ubicacion"],
            "texto": texto.strip()}


if __name__ == "__main__":
    fragmentos = fragmentar(extraer_documentos())
    tamanos = [len(f["texto"]) for f in fragmentos]
    print(f"\n{len(fragmentos)} fragmentos · entre {min(tamanos)} y {max(tamanos)} caracteres\n")
    for f in fragmentos[:3]:
        print(f"--- {f['id']} ---")
        print(f["texto"], "\n")
