"""Transcribe escaneados con Gemma 3 y respaldo RapidOCR ONNX."""
import io
from pathlib import Path

import numpy as np
from PIL import Image
import pypdfium2 as pdfium
from rapidocr_onnxruntime import RapidOCR

from config import MODELO_LLM, OCR_MODO
from rag.proveedor_ia import transcribir_imagen_ia
from rag.seguridad import obtener_logger

logger = obtener_logger("ocr")

_MOTOR_OCR: RapidOCR | None = None
_MAX_LADO_PX = 2200
MODELO_VISION = "gemma3:4b"


def _obtener_motor_ocr() -> RapidOCR:
    """Inicializa RapidOCR una sola vez (lazy singleton)."""
    global _MOTOR_OCR
    if _MOTOR_OCR is None:
        logger.info("Inicializando motor RapidOCR (ONNX local)...")
        _MOTOR_OCR = RapidOCR()
    return _MOTOR_OCR


def _preparar_imagen(img_bytes: bytes) -> tuple[Image.Image, bytes]:
    """Abre y limita la resolución máxima de la imagen para evitar picos de memoria."""
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    ancho, alto = img.size
    mayor = max(ancho, alto)
    if mayor > _MAX_LADO_PX:
        escala = _MAX_LADO_PX / mayor
        img = img.resize((int(ancho * escala), int(alto * escala)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return img, buf.getvalue()
    return img, img_bytes


def _agrupar_cajas_en_lineas(resultados, tolerancia_y: float = 16.0) -> str:
    """Ordena detecciones OCR por fila (Y) y columna (X), preservando filas de tablas."""
    elementos = []
    for item in resultados:
        caja, texto, _conf = item
        if not texto or not str(texto).strip():
            continue
        xs = [pt[0] for pt in caja]
        ys = [pt[1] for pt in caja]
        elementos.append((min(ys), sum(ys) / len(ys), min(xs), str(texto).strip()))

    if not elementos:
        return ""

    elementos.sort(key=lambda e: (e[1], e[2]))
    filas: list[list[tuple[float, float, str]]] = []
    for _y_min, y_cen, x_min, texto in elementos:
        if not filas or abs(y_cen - filas[-1][0][0]) > tolerancia_y:
            filas.append([(y_cen, x_min, texto)])
        else:
            filas[-1].append((y_cen, x_min, texto))

    lineas_texto = []
    for fila in filas:
        fila.sort(key=lambda e: e[1])
        lineas_texto.append(" | ".join(e[2] for e in fila) if len(fila) > 1 else fila[0][2])
    return "\n".join(lineas_texto)


def analizar_imagen_con_vision(
    img_bytes: bytes,
    pregunta_usuario: str = "",
    proveedor: str = "ollama",
    modelo: str = MODELO_VISION,
) -> str:
    """Usa Ollama Vision (gemma3:4b) o Gemini Vision para transcribir imágenes/escaneados."""
    instruccion = (
        "Transcribe con exactitud todo el texto visible, fechas, códigos, cifras en pesos "
        "y tablas de esta imagen en español. No inventes datos que no aparezcan en la imagen."
    )
    if pregunta_usuario:
        instruccion += f"\nEnfócate especialmente en lo relevante para: {pregunta_usuario}"
    try:
        return transcribir_imagen_ia(
            img_bytes,
            instruccion,
            proveedor=proveedor,
            modelo=modelo,
        )
    except Exception as error:
        logger.warning("Lectura visual (%s/%s) no disponible (%s).", proveedor, modelo, error)
        return ""


def leer_imagen(
    img_bytes: bytes,
    usar_vision_fallback: bool = True,
    pregunta_usuario: str = "",
) -> tuple[str, str]:
    """Devuelve la transcripción y su motor (gemma3 local, gemini nube o RapidOCR)."""
    img, bytes_norm = _preparar_imagen(img_bytes)
    if OCR_MODO == "gemma3" and usar_vision_fallback:
        texto = analizar_imagen_con_vision(
            bytes_norm, pregunta_usuario, proveedor="ollama", modelo=MODELO_VISION
        )
        if sum(c.isalnum() for c in texto) >= 25:
            logger.info("Lectura de imagen completada con %s.", MODELO_VISION)
            return texto, MODELO_VISION
        logger.warning("Transcripción con %s insuficiente; aplicando RapidOCR.", MODELO_VISION)
    elif OCR_MODO == "gemini" and usar_vision_fallback:
        modelo_gem = MODELO_LLM if "gemini" in MODELO_LLM.lower() else "gemini-3.5-flash-lite"
        texto = analizar_imagen_con_vision(
            bytes_norm, pregunta_usuario, proveedor="gemini", modelo=modelo_gem
        )
        if sum(c.isalnum() for c in texto) >= 25:
            logger.info("Lectura de imagen completada con %s.", modelo_gem)
            return texto, modelo_gem
        logger.warning("Transcripción con %s insuficiente; aplicando RapidOCR.", modelo_gem)

    resultados, _ = _obtener_motor_ocr()(np.array(img))
    return _agrupar_cajas_en_lineas(resultados or []), "RapidOCR"


def extraer_texto_imagen_bytes(
    img_bytes: bytes,
    usar_vision_fallback: bool = True,
    pregunta_usuario: str = "",
) -> str:
    return leer_imagen(img_bytes, usar_vision_fallback, pregunta_usuario)[0]


def leer_pagina_pdf(ruta_pdf: Path, indice_pagina_cero: int, dpi: int = 200) -> tuple[str, str]:
    """Renderiza la página y devuelve su transcripción junto con el motor OCR."""
    doc = pdfium.PdfDocument(str(ruta_pdf))
    try:
        pagina = doc[indice_pagina_cero]
        bitmap = pagina.render(scale=dpi / 72.0)
        pil_img = bitmap.to_pil()
        buf = io.BytesIO()
        pil_img.save(buf, format="PNG")
        return leer_imagen(buf.getvalue())
    finally:
        doc.close()


def ocr_pagina_pdf(ruta_pdf: Path, indice_pagina_cero: int, dpi: int = 200) -> str:
    return leer_pagina_pdf(ruta_pdf, indice_pagina_cero, dpi)[0]
