"""Paso 1. Extraer texto de documentos Word, PDF digitales, PDF escaneados e imágenes.

Cada documento se convierte en una lista de bloques con su procedencia y método:
  - Word (.docx): un bloque por sección (cada título abre una sección), tablas formateadas.
  - PDF (.pdf):   un bloque por página; si la página no tiene texto seleccionable (<30 alfanum.),
                  se activa automáticamente OCR (Gemma 3 + respaldo RapidOCR).
  - Imagen (.png/.jpg/.jpeg): extracción directa mediante OCR / visión multimodal.

Prueba:  python -m rag.extraer
"""
from pathlib import Path

from docx import Document
from docx.table import Table
from pypdf import PdfReader

from config import (
    CARPETA_DOCUMENTOS,
    MAX_ARCHIVO_INDEX_MB,
    MAX_PAGINAS_OCR_CHAT,
    MAX_PAGINAS_OCR_INDEX,
    PIE_DE_PAGINA,
)
from rag.ocr import leer_imagen, leer_pagina_pdf
from rag.seguridad import obtener_logger, validar_archivo

logger = obtener_logger("extraer")

EXTENSIONES_IMAGEN = {".png", ".jpg", ".jpeg"}


def limpiar(texto: str) -> str:
    """Quita las líneas del pie de página que se repiten en todas las hojas."""
    if not PIE_DE_PAGINA:
        return texto
    lineas = [linea for linea in texto.splitlines() if PIE_DE_PAGINA not in linea]
    return "\n".join(lineas)


def extraer_pdf(ruta: Path, max_paginas: int = MAX_PAGINAS_OCR_INDEX) -> list[dict]:
    """Lee un PDF; si una página es un escaneo sin texto, aplica OCR automáticamente."""
    bloques = []
    lector = PdfReader(ruta)
    paginas_a_leer = lector.pages[:max_paginas]
    if len(lector.pages) > max_paginas:
        logger.warning(
            "%s tiene %d páginas; se procesarán las primeras %d por límite de seguridad.",
            ruta.name,
            len(lector.pages),
            max_paginas,
        )

    for numero, pagina in enumerate(paginas_a_leer, start=1):
        texto = limpiar(pagina.extract_text() or "")
        alfanum = sum(c.isalnum() for c in texto)
        if alfanum >= 30:
            bloques.append({
                "documento": ruta.name,
                "ubicacion": f"página {numero}",
                "metodo": "digital",
                "texto": texto,
            })
        else:
            logger.info("Aplicando OCR a %s (página %d)...", ruta.name, numero)
            texto_ocr, motor = leer_pagina_pdf(ruta, numero - 1)
            texto_ocr = limpiar(texto_ocr)
            if texto_ocr.strip():
                bloques.append({
                    "documento": ruta.name,
                    "ubicacion": f"página {numero} (escaneado OCR)",
                    "metodo": "ocr_escaneado",
                    "motor_ocr": motor,
                    "texto": texto_ocr,
                })
    return bloques


def tabla_a_texto(tabla: Table) -> list[str]:
    """Convierte una tabla de Word en líneas 'Columna: valor | Columna: valor'."""
    filas = tabla.rows
    if not filas:
        return []
    encabezados = [celda.text.strip() for celda in filas[0].cells]
    lineas = []
    for fila in filas[1:]:
        valores = [celda.text.strip() for celda in fila.cells]
        pares = [f"{e}: {v}" for e, v in zip(encabezados, valores)]
        lineas.append(" | ".join(pares))
    return lineas


def extraer_word(ruta: Path) -> list[dict]:
    """Lee un Word (.docx) y devuelve un bloque por sección (cada título abre una nueva)."""
    bloques = []
    seccion, lineas = "Inicio", []
    for elemento in Document(ruta).iter_inner_content():
        if isinstance(elemento, Table):
            lineas += tabla_a_texto(elemento)
        elif elemento.style.name.startswith("Heading"):
            if lineas:
                bloques.append({
                    "documento": ruta.name,
                    "ubicacion": seccion,
                    "metodo": "digital",
                    "texto": "\n".join(lineas),
                })
            seccion, lineas = elemento.text.strip(), []
        elif elemento.text.strip():
            lineas.append(elemento.text.strip())
    if lineas:
        bloques.append({
            "documento": ruta.name,
            "ubicacion": seccion,
            "metodo": "digital",
            "texto": "\n".join(lineas),
        })
    return bloques


def extraer_imagen(ruta: Path, pregunta_usuario: str = "") -> list[dict]:
    """Lee una imagen PNG/JPG escaneada mediante OCR / visión multimodal."""
    logger.info("Aplicando OCR a imagen %s...", ruta.name)
    texto, motor = leer_imagen(
        ruta.read_bytes(),
        usar_vision_fallback=True,
        pregunta_usuario=pregunta_usuario,
    )
    if not texto.strip():
        return []
    return [{
        "documento": ruta.name,
        "ubicacion": "imagen completa (OCR)",
        "metodo": "ocr_imagen",
        "motor_ocr": motor,
        "texto": texto,
    }]


def extraer_archivo_temporal(ruta: Path, pregunta_usuario: str = "") -> str:
    """Extrae texto de un archivo subido en vivo por chat (PDF, DOCX o imagen)."""
    ext = ruta.suffix.lower()
    if ext == ".pdf":
        bloques = extraer_pdf(ruta, max_paginas=MAX_PAGINAS_OCR_CHAT)
    elif ext == ".docx":
        bloques = extraer_word(ruta)
    elif ext in EXTENSIONES_IMAGEN:
        bloques = extraer_imagen(ruta, pregunta_usuario=pregunta_usuario)
    else:
        return ""
    return "\n\n".join(f"[{b['ubicacion']}]\n{b['texto']}" for b in bloques).strip()


def extraer_documentos(carpeta: str = CARPETA_DOCUMENTOS) -> list[dict]:
    """Recorre la carpeta y extrae todos los DOCX, PDF (digitales y escaneados) e imágenes."""
    todos = []
    ruta_carpeta = Path(carpeta)
    if not ruta_carpeta.exists():
        raise SystemExit(
            f"La carpeta '{carpeta}' no existe. Genere documentos con: python generar_documentos_demo.py"
        )

    for ruta in sorted(ruta_carpeta.iterdir()):
        ext = ruta.suffix.lower()
        if ext not in {".pdf", ".docx"} | EXTENSIONES_IMAGEN:
            continue
        try:
            validar_archivo(ruta, ruta.name, max_mb=MAX_ARCHIVO_INDEX_MB)
        except ValueError as err:
            logger.warning("Archivo omitido por validación de seguridad (%s): %s", ruta.name, err)
            continue

        if ext == ".pdf":
            bloques = extraer_pdf(ruta)
        elif ext == ".docx":
            bloques = extraer_word(ruta)
        else:
            bloques = extraer_imagen(ruta)

        if not bloques:
            logger.warning("No se pudo extraer texto de %s.", ruta.name)
        todos += bloques

    if not todos:
        raise SystemExit(
            f"No hay documentos procesables en '{carpeta}'. "
            "Genere los documentos de prueba con: python generar_documentos_demo.py"
        )
    return todos


if __name__ == "__main__":
    bloques = extraer_documentos()
    digitales = sum(1 for b in bloques if b["metodo"] == "digital")
    escaneados = len(bloques) - digitales
    print(f"\n{len(bloques)} bloques extraídos ({digitales} digitales, {escaneados} vía OCR)\n")
    for b in bloques:
        print(
            f"- {b['documento']:44s} {b['ubicacion'][:32]:32s} "
            f"[{b['metodo']:13s}] {len(b['texto']):5d} chars"
        )
