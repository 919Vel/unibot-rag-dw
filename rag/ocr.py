"""Motor OCR local (RapidOCR ONNX) + respaldo multimodal con Ollama Vision (gemma3).

Permite leer páginas de PDF escaneados (sin capa de texto) e imágenes PNG/JPG,
reconstruyendo líneas y tablas ordenadas de arriba hacia abajo.
"""
import io
from pathlib import Path

import numpy as np
import ollama
from PIL import Image
import pypdfium2 as pdfium
from rapidocr_onnxruntime import RapidOCR

from config import MODELO_LLM
from rag.seguridad import obtener_logger

logger = obtener_logger("ocr")

_MOTOR_OCR: RapidOCR | None = None
_MAX_LADO_PX = 2200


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


def analizar_imagen_con_vision(img_bytes: bytes, pregunta_usuario: str = "") -> str:
    """Usa el modelo multimodal local en Ollama (ej. gemma3:4b) como respaldo visual."""
    instruccion = (
        "Transcribe con exactitud todo el texto visible, fechas, códigos, cifras en pesos "
        "y tablas de esta imagen en español. No inventes datos que no aparezcan en la imagen."
    )
    if pregunta_usuario:
        instruccion += f"\nEnfócate especialmente en lo relevante para: {pregunta_usuario}"
    try:
        salida = ollama.chat(
            model=MODELO_LLM,
            messages=[{
                "role": "user",
                "content": instruccion,
                "images": [img_bytes],
            }],
            options={"temperature": 0.1},
            think=False,
        )
        return (salida.message.content or "").strip()
    except Exception as error:
        logger.warning("Respaldo multimodal de visión no disponible (%s).", error)
        return ""


def extraer_texto_imagen_bytes(
    img_bytes: bytes,
    usar_vision_fallback: bool = True,
    pregunta_usuario: str = "",
) -> str:
    """Extrae texto de una imagen (PNG/JPG) usando RapidOCR y respaldo de visión opcional."""
    img, bytes_norm = _preparar_imagen(img_bytes)
    motor = _obtener_motor_ocr()
    resultados, _ = motor(np.array(img))
    texto_ocr = _agrupar_cajas_en_lineas(resultados or [])

    # Si OCR extrajo muy poco texto útil o pegó palabras sin espacios (común en OCR multilingüe),
    # intenta respaldo visual con el modelo multimodal local (ej. gemma3:4b).
    alfanum = sum(c.isalnum() for c in texto_ocr)
    tokens = [t for t in texto_ocr.split() if t != "|"]
    palabras_pegadas = bool(tokens) and (sum(len(t) for t in tokens) / len(tokens) > 13.0)
    if (alfanum < 25 or palabras_pegadas) and usar_vision_fallback:
        logger.info(
            "OCR con texto escaso o palabras pegadas (chars=%d); refinando con visión %s...",
            alfanum,
            MODELO_LLM,
        )
        texto_vision = analizar_imagen_con_vision(bytes_norm, pregunta_usuario=pregunta_usuario)
        if len(texto_vision) >= 30:
            return texto_vision

    return texto_ocr


def ocr_pagina_pdf(ruta_pdf: Path, indice_pagina_cero: int, dpi: int = 200) -> str:
    """Renderiza una página de PDF a imagen PNG en memoria y aplica OCR."""
    doc = pdfium.PdfDocument(str(ruta_pdf))
    try:
        pagina = doc[indice_pagina_cero]
        bitmap = pagina.render(scale=dpi / 72.0)
        pil_img = bitmap.to_pil()
        buf = io.BytesIO()
        pil_img.save(buf, format="PNG")
        return extraer_texto_imagen_bytes(buf.getvalue(), usar_vision_fallback=True)
    finally:
        doc.close()
