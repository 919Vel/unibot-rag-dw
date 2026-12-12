"""Paso 1. Extraer el texto de los documentos Word y PDF.

Cada documento se convierte en una lista de "bloques". Un bloque es un trozo de
texto con su procedencia: de qué documento sale y en qué parte estaba.
  - PDF:  un bloque por página (el PDF no guarda títulos, solo texto dibujado).
  - Word: un bloque por sección (cada título del documento abre una sección).

Prueba:  python -m rag.extraer
"""
from pathlib import Path

from docx import Document
from docx.table import Table
from pypdf import PdfReader

from config import CARPETA_DOCUMENTOS, PIE_DE_PAGINA


def limpiar(texto):
    """Quita las líneas del pie de página, que se repiten en todas las hojas."""
    lineas = [linea for linea in texto.splitlines() if PIE_DE_PAGINA not in linea]
    return "\n".join(lineas)


def extraer_pdf(ruta):
    """Lee un PDF y devuelve un bloque por página."""
    bloques = []
    lector = PdfReader(ruta)
    for numero, pagina in enumerate(lector.pages, start=1):
        texto = limpiar(pagina.extract_text() or "")   # una foto escaneada devuelve texto vacío
        if texto.strip():
            bloques.append({"documento": ruta.name,
                            "ubicacion": f"página {numero}",
                            "texto": texto})
    return bloques


def tabla_a_texto(tabla):
    """Convierte una tabla de Word en líneas "Columna: valor | Columna: valor"."""
    filas = tabla.rows
    encabezados = [celda.text.strip() for celda in filas[0].cells]
    lineas = []
    for fila in filas[1:]:
        valores = [celda.text.strip() for celda in fila.cells]
        pares = [f"{e}: {v}" for e, v in zip(encabezados, valores)]
        lineas.append(" | ".join(pares))
    return lineas


def extraer_word(ruta):
    """Lee un Word y devuelve un bloque por sección (cada título abre una nueva)."""
    bloques = []
    seccion, lineas = "Inicio", []
    for elemento in Document(ruta).iter_inner_content():  # párrafos y tablas, en orden
        if isinstance(elemento, Table):
            lineas += tabla_a_texto(elemento)
        elif elemento.style.name.startswith("Heading"):   # es un título
            if lineas:                                      # cierra la sección anterior
                bloques.append({"documento": ruta.name, "ubicacion": seccion,
                                "texto": "\n".join(lineas)})
            seccion, lineas = elemento.text.strip(), []
        elif elemento.text.strip():                         # es un párrafo con texto
            lineas.append(elemento.text.strip())
    if lineas:                                              # la última sección
        bloques.append({"documento": ruta.name, "ubicacion": seccion,
                        "texto": "\n".join(lineas)})
    return bloques


def extraer_documentos(carpeta=CARPETA_DOCUMENTOS):
    """Recorre la carpeta y extrae todos los PDF y Word que encuentre."""
    todos = []
    for ruta in sorted(Path(carpeta).iterdir()):
        if ruta.suffix.lower() == ".pdf":
            bloques = extraer_pdf(ruta)
        elif ruta.suffix.lower() == ".docx":
            bloques = extraer_word(ruta)
        else:
            continue                                        # otros archivos se ignoran
        if not bloques:
            print(f"  AVISO: {ruta.name} no tiene texto (¿es un escaneo?). Necesitaría OCR.")
        todos += bloques
    if not todos:
        raise SystemExit(f"No hay documentos con texto en la carpeta '{carpeta}'. "
                         "Tráigalos de Drive con:  python -m rag.drive")
    return todos


if __name__ == "__main__":
    bloques = extraer_documentos()
    print(f"\n{len(bloques)} bloques extraídos\n")
    for b in bloques:
        print(f"- {b['documento']:38s} {b['ubicacion'][:40]:40s} {len(b['texto']):5d} caracteres")
    print("\nEjemplo de un bloque (tabla de Word convertida en texto):\n")
    ejemplo = next(b for b in bloques if "Cali" in b["ubicacion"])
    print(ejemplo["texto"][:500])
