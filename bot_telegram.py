"""Paso 6. Canal Telegram multimodal y endurecido para UniBot.

Soporta:
  - Preguntas en texto con memoria corta por usuario (/nuevo para reiniciar hilo).
  - Envío automático de gráficas PNG en el chat cuando la consulta compara precios,
    becas, facultades, sedes o evolución histórica.
  - Recepción de fotos o PDFs escaneados en vivo para extracción OCR y análisis.
  - Comando /metricas para consultar la bitácora anónima de uso del bot.
  - Protección contra abuso: rate limiting por usuario, validación de magic bytes,
    límite de tamaño de archivos y semáforo de concurrencia hacia Ollama.

Uso:
    python bot_telegram.py
"""
import asyncio
import io
from pathlib import Path
import re
import tempfile
import time
import unicodedata

from telegram import ReplyKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from config import MAX_ARCHIVO_CHAT_MB, MAX_CONCURRENCIA_LLM, TELEGRAM_TOKEN, resumen_perfil_ia
from rag.bitacora import resumen_metricas
from rag.conversaciones_pg import asegurar_postgres_activo, guardar_conversacion
from rag.extraer import extraer_archivo_temporal
from rag.memoria import MEMORIA
from rag.responder import OTRA_UNIVERSIDAD, responder_completo
from rag.seguridad import LimitadorTasa, detectar_otra_universidad, obtener_logger, validar_archivo

logger = obtener_logger("telegram")

AVISO_REGISTRO = (
    "Las preguntas y respuestas se guardan para evaluar UniBot con un código anónimo, "
    "sin guardar tu nombre ni tu usuario de Telegram. Evita incluir datos personales en los mensajes."
)
BIENVENIDA = (
    "¡Hola! Soy UniBot 🎓 — Asistente Académico Unicomfacauca (Popayán).\n\n"
    "Esta es una demostración académica con tarifas, fechas y documentos sintéticos. "
    "Pregúntame por programas, matrícula, becas, homologaciones, prácticas, bienestar o servicios del campus. "
    "También puedes consultar un PDF escaneado o una foto de un documento académico.\n\n"
    f"{AVISO_REGISTRO}\n\n"
    "Usa /nuevo para reiniciar la conversación o /metricas para ver el resumen de uso."
)

BOTONES = ReplyKeyboardMarkup(
    [
        ["¿Qué posgrados virtuales cuestan menos de 6.500.000?", "Resumen de matriculados por facultad"],
        ["Simula Ingeniería de Datos e IA en Popayán en 3 cuotas con Beca Excelencia", "¿Qué becas existen?"],
        ["¿Cuáles son las fechas de matrícula 2027-1?", "¿Cuánto vale el parqueadero de moto?"],
    ],
    resize_keyboard=True,
)

CORTESIA = set(
    "hola holi hey saludos buenas buenos buen dia dias tarde tardes noche noches "
    "que tal como estas esta usted muy bien unibot ok vale listo perfecto genial "
    "gracias muchas mil amable chao adios hasta luego pronto".split()
)

LIMITADOR = LimitadorTasa()
SEMAFORO_LLM = asyncio.Semaphore(MAX_CONCURRENCIA_LLM)


def contestar_cortesia(texto: str) -> str | None:
    """Contesta un saludo, un gracias o una despedida. Si es pregunta, devuelve None."""
    norm = unicodedata.normalize("NFD", texto.lower())
    norm = norm.encode("ascii", "ignore").decode()
    palabras = set(re.findall(r"[a-z]+", norm))
    if not palabras or (palabras - CORTESIA):
        return None
    if "gracias" in palabras:
        return "¡Con gusto! 🎓 Si tienes otra consulta académica o administrativa, aquí estoy."
    if palabras & {"chao", "adios", "luego"}:
        return "¡Hasta pronto! Éxitos en tu proceso en Unicomfacauca Popayán."
    return BIENVENIDA


def _limpiar_nombre_fuente(fuente: str) -> str:
    """Convierte nombres de archivo en títulos amigables para el usuario final."""
    if fuente.startswith("Sistema de Admisiones") or fuente.startswith("Documento adjunto"):
        return fuente
    base = fuente.split(" (")[0]
    base = re.sub(r"\.(pdf|docx|png|jpg|jpeg)$", "", base, flags=re.IGNORECASE)
    base = re.sub(r"_escaneado$", "", base, flags=re.IGNORECASE)
    return base.replace("_", " ").strip()


def _formatear_fuentes(fuentes: list[str]) -> str:
    if not fuentes:
        return ""
    unicas = []
    for f in fuentes:
        limpia = _limpiar_nombre_fuente(f)
        if limpia not in unicas:
            unicas.append(limpia)
    etiquetas = "\n".join(
        f"  {'📊' if 'Sistema de Admisiones' in u else '📄'} {u}" for u in unicas[:4]
    )
    return f"\n\nFuentes:\n{etiquetas}"


async def _enviar_respuesta(mensaje, resultado: dict) -> None:
    """Envía texto y, si existe, la gráfica PNG generada en memoria."""
    texto_final = resultado["respuesta"] + _formatear_fuentes(resultado["fuentes"])
    imagen_png = resultado.get("imagen_png")

    if imagen_png:
        foto = io.BytesIO(imagen_png)
        foto.name = "resumen_unibot.png"
        if len(texto_final) <= 1000:
            await mensaje.reply_photo(photo=foto, caption=texto_final, reply_markup=BOTONES)
        else:
            await mensaje.reply_photo(photo=foto, reply_markup=BOTONES)
            await mensaje.reply_text(texto_final, reply_markup=BOTONES)
    else:
        await mensaje.reply_text(texto_final, reply_markup=BOTONES)


async def inicio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Responde al comando /start con la bienvenida y los botones."""
    await update.message.reply_text(BIENVENIDA, reply_markup=BOTONES)
    context.user_data["aviso_registro"] = True


async def cmd_nuevo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reinicia la memoria corta de conversación del usuario."""
    user_id = update.effective_user.id if update.effective_user else 0
    MEMORIA.limpiar(user_id)
    await update.message.reply_text(
        "🔄 Listo, iniciamos una nueva conversación desde cero. ¿En qué te ayudo?",
        reply_markup=BOTONES,
    )


async def cmd_metricas(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Muestra el resumen anónimo de actividad del bot."""
    await update.message.reply_text(resumen_metricas(), reply_markup=BOTONES)


def _sin_respuesta(respuesta: str, inicio: float) -> dict:
    return {
        "respuesta": respuesta,
        "fuentes": [],
        "documento_citado": None,
        "distancia": None,
        "respondida": False,
        "latencia_seg": time.perf_counter() - inicio,
    }


async def _avisar_registro(mensaje, context) -> None:
    if not context.user_data.get("aviso_registro"):
        await mensaje.reply_text(AVISO_REGISTRO)
        context.user_data["aviso_registro"] = True


async def _registrar_y_enviar(mensaje, user_id: int, pregunta: str, resultado: dict) -> None:
    try:
        await asyncio.to_thread(
            guardar_conversacion, user_id, pregunta, resultado, fecha_hora=mensaje.date,
        )
    except Exception as error:
        logger.error("Falló el registro PostgreSQL de una consulta (%s).", type(error).__name__)
    await _enviar_respuesta(mensaje, resultado)


async def manejar_texto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Procesa y registra las preguntas de texto, incluidos los rechazos."""
    inicio = time.perf_counter()
    mensaje = update.message
    user_id = update.effective_user.id
    pregunta = mensaje.text or ""
    saludo = contestar_cortesia(pregunta)
    if saludo:
        await mensaje.reply_text(saludo, reply_markup=BOTONES)
        if saludo == BIENVENIDA:
            context.user_data["aviso_registro"] = True
        return

    await _avisar_registro(mensaje, context)
    if not LIMITADOR.permitir(user_id):
        resultado = _sin_respuesta("Has enviado varias consultas muy seguidas. Espera un momento.", inicio)
    else:
        try:
            await mensaje.chat.send_action(ChatAction.TYPING)
            async with SEMAFORO_LLM:
                resultado = await asyncio.to_thread(
                    responder_completo, pregunta, session_id=user_id, canal="telegram"
                )
        except Exception as error:
            logger.error("Error procesando una consulta de texto (%s).", type(error).__name__)
            resultado = _sin_respuesta("Ocurrió un inconveniente temporal. Inténtalo de nuevo.", inicio)
    await _registrar_y_enviar(mensaje, user_id, pregunta, resultado)


async def _consultar_adjunto(mensaje, user_id: int, pregunta: str, inicio: float) -> dict:
    if detectar_otra_universidad(pregunta):
        return _sin_respuesta(OTRA_UNIVERSIDAD, inicio)
    if not LIMITADOR.permitir(user_id):
        return _sin_respuesta("Has superado el límite temporal de envíos. Espera un minuto.", inicio)

    adjunto = mensaje.photo[-1] if mensaje.photo else mensaje.document
    if (adjunto.file_size or 0) > MAX_ARCHIVO_CHAT_MB * 1024 * 1024:
        return _sin_respuesta(f"El archivo supera el límite de {MAX_ARCHIVO_CHAT_MB:.0f} MB.", inicio)

    await mensaje.chat.send_action(ChatAction.TYPING)
    extension = ".jpg" if mensaje.photo else Path(adjunto.file_name or "").suffix.lower()
    nombre = f"adjunto{extension}"
    with tempfile.TemporaryDirectory() as tmpdir:
        ruta_local = Path(tmpdir) / nombre
        archivo_tg = await adjunto.get_file()
        await archivo_tg.download_to_drive(custom_path=str(ruta_local))
        validar_archivo(ruta_local, nombre, max_mb=MAX_ARCHIVO_CHAT_MB)
        async with SEMAFORO_LLM:
            texto = await asyncio.to_thread(extraer_archivo_temporal, ruta_local, pregunta)
            if not texto:
                return _sin_respuesta("No pude leer el archivo. Prueba con una imagen más nítida.", inicio)
            resultado = await asyncio.to_thread(
                responder_completo,
                pregunta,
                texto_adjunto=texto,
                nombre_adjunto=nombre,
                session_id=user_id,
                canal="telegram",
            )
    resultado["latencia_seg"] = time.perf_counter() - inicio
    return resultado


async def manejar_archivo_o_foto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    inicio = time.perf_counter()
    mensaje = update.message
    user_id = update.effective_user.id
    pregunta = (mensaje.caption or "").strip() or "Resume este documento académico de Unicomfacauca."
    await _avisar_registro(mensaje, context)
    try:
        resultado = await _consultar_adjunto(mensaje, user_id, pregunta, inicio)
    except ValueError as error:
        resultado = _sin_respuesta(f"Archivo rechazado: {error}", inicio)
    except Exception as error:
        logger.error("Error procesando un adjunto (%s).", type(error).__name__)
        resultado = _sin_respuesta("No fue posible analizar el archivo en este momento.", inicio)
    await _registrar_y_enviar(mensaje, user_id, pregunta, resultado)


def main() -> None:
    if not TELEGRAM_TOKEN:
        raise SystemExit("Falta TELEGRAM_TOKEN en el archivo .env (ver README.md).")
    asegurar_postgres_activo()
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", inicio))
    app.add_handler(CommandHandler("nuevo", cmd_nuevo))
    app.add_handler(CommandHandler("metricas", cmd_metricas))
    nuevos = filters.UpdateType.MESSAGE
    app.add_handler(MessageHandler(nuevos & (filters.PHOTO | filters.Document.ALL), manejar_archivo_o_foto))
    app.add_handler(MessageHandler(nuevos & filters.TEXT & ~filters.COMMAND, manejar_texto))
    logger.info("UniBot está en línea en Telegram (%s). Ctrl+C para detenerlo.", resumen_perfil_ia())
    app.run_polling()


if __name__ == "__main__":
    main()
