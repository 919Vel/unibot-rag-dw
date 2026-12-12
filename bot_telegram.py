"""Paso 6. Canal Telegram multimodal y endurecido para UniBot.

Soporta:
  - Preguntas en texto combinando Data Warehouse (PostgreSQL Modelo Estrella) y RAG.
  - Recepción de fotos o PDFs escaneados en vivo para extracción OCR y análisis.
  - Protección contra abuso: rate limiting por usuario, validación de magic bytes,
    límite de tamaño de archivos y semáforo de concurrencia hacia Ollama.

Uso:
    python bot_telegram.py
"""
import asyncio
from pathlib import Path
import re
import tempfile
import unicodedata

from telegram import ReplyKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from config import MAX_ARCHIVO_CHAT_MB, MAX_CONCURRENCIA_LLM, TELEGRAM_TOKEN
from rag.extraer import extraer_archivo_temporal
from rag.responder import responder
from rag.seguridad import LimitadorTasa, obtener_logger, validar_archivo

logger = obtener_logger("telegram")

BIENVENIDA = (
    "¡Hola! Soy UniBot 🎓, el asistente virtual de Admisiones, Registro y Analítica "
    "de la Universidad Multicampus.\n\n"
    "Puedes preguntarme sobre costos de matrícula, cupos y estadísticas por facultad/sede "
    "(Data Warehouse), fechas de la Resolución 042, becas, homologaciones, o incluso "
    "enviarme una foto o PDF escaneado para analizarlo."
)

BOTONES = ReplyKeyboardMarkup(
    [
        ["¿Cuánto cuesta Ingeniería de Datos en Cali?", "¿Qué posgrados virtuales hay?"],
        ["Resumen de matriculados por facultad", "¿Qué becas hay y qué exige la Resolución 042?"],
        ["¿Cuáles son las fechas de matrícula 2027-1?", "¿Cómo homologo materias?"],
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
        return "¡Hasta pronto! Éxitos en tu proceso en la Universidad Multicampus."
    return BIENVENIDA


def _formatear_fuentes(fuentes: list[str]) -> str:
    if not fuentes:
        return ""
    unicas = []
    for f in fuentes:
        corta = f.split(" (")[0] if not f.startswith("Data Warehouse") else f
        if corta not in unicas:
            unicas.append(corta)
    etiquetas = "\n".join(
        f"  {'📊' if 'Data Warehouse' in u else '📄'} {u}" for u in unicas[:4]
    )
    return f"\n\nFuentes consultadas:\n{etiquetas}"


async def inicio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Responde al comando /start con la bienvenida y los botones."""
    await update.message.reply_text(BIENVENIDA, reply_markup=BOTONES)


async def manejar_texto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Procesa mensajes de texto con control de tasa y concurrencia."""
    user_id = update.effective_user.id if update.effective_user else 0
    if not LIMITADOR.permitir(user_id):
        await update.message.reply_text(
            "Has enviado varias consultas muy seguidas. Espera un momento e inténtalo de nuevo.",
            reply_markup=BOTONES,
        )
        return

    pregunta = update.message.text or ""
    saludo = contestar_cortesia(pregunta)
    if saludo:
        await update.message.reply_text(saludo, reply_markup=BOTONES)
        return

    await update.message.chat.send_action(ChatAction.TYPING)
    try:
        async with SEMAFORO_LLM:
            respuesta, fuentes = await asyncio.to_thread(responder, pregunta)
        await update.message.reply_text(
            respuesta + _formatear_fuentes(fuentes),
            reply_markup=BOTONES,
        )
    except Exception as error:
        logger.error("Error procesando texto de usuario %s: %s", user_id, error)
        await update.message.reply_text(
            "Ocurrió un inconveniente temporal al procesar tu consulta. Inténtalo de nuevo en unos segundos.",
            reply_markup=BOTONES,
        )


async def manejar_archivo_o_foto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Recibe una foto o documento PDF/imagen escaneado, lo valida, aplica OCR y responde."""
    user_id = update.effective_user.id if update.effective_user else 0
    if not LIMITADOR.permitir(user_id):
        await update.message.reply_text(
            "Has superado el límite temporal de envíos. Espera un minuto antes de enviar otro archivo.",
            reply_markup=BOTONES,
        )
        return

    mensaje = update.message
    if mensaje.photo:
        archivo_tg = await mensaje.photo[-1].get_file()
        nombre = f"foto_{mensaje.message_id}.jpg"
        tamano = mensaje.photo[-1].file_size or 0
    elif mensaje.document:
        doc = mensaje.document
        nombre = Path(doc.file_name or f"documento_{mensaje.message_id}.pdf").name
        tamano = doc.file_size or 0
        archivo_tg = await doc.get_file()
    else:
        return

    if tamano > MAX_ARCHIVO_CHAT_MB * 1024 * 1024:
        await mensaje.reply_text(
            f"El archivo supera el tamaño máximo permitido de {MAX_ARCHIVO_CHAT_MB:.0f} MB.",
            reply_markup=BOTONES,
        )
        return

    await mensaje.chat.send_action(ChatAction.TYPING)
    pregunta = (
        mensaje.caption.strip()
        if mensaje.caption and mensaje.caption.strip()
        else "Resume los datos clave de este documento escaneado y compáralos con las fechas, becas o tarifas vigentes si aplica."
    )

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta_local = Path(tmpdir) / nombre
            await archivo_tg.download_to_drive(custom_path=str(ruta_local))
            validar_archivo(ruta_local, nombre, max_mb=MAX_ARCHIVO_CHAT_MB)

            async with SEMAFORO_LLM:
                texto_extraido = await asyncio.to_thread(
                    extraer_archivo_temporal, ruta_local, pregunta
                )
                if not texto_extraido:
                    await mensaje.reply_text(
                        "No logré leer texto legible en ese archivo. Intenta enviar una foto más nítida.",
                        reply_markup=BOTONES,
                    )
                    return
                respuesta, fuentes = await asyncio.to_thread(
                    responder,
                    pregunta,
                    texto_adjunto=texto_extraido,
                    nombre_adjunto=nombre,
                )

        await mensaje.reply_text(
            respuesta + _formatear_fuentes(fuentes),
            reply_markup=BOTONES,
        )
    except ValueError as err_validacion:
        await mensaje.reply_text(f"Archivo rechazado: {err_validacion}", reply_markup=BOTONES)
    except Exception as error:
        logger.error("Error procesando adjunto de usuario %s: %s", user_id, error)
        await mensaje.reply_text(
            "No fue posible analizar el archivo en este momento. Verifica el formato e inténtalo de nuevo.",
            reply_markup=BOTONES,
        )


def main() -> None:
    if not TELEGRAM_TOKEN:
        raise SystemExit("Falta TELEGRAM_TOKEN en el archivo .env (ver README.md).")
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", inicio))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.ALL, manejar_archivo_o_foto))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar_texto))
    logger.info("UniBot está en línea en Telegram. Ctrl+C para detenerlo.")
    app.run_polling()


if __name__ == "__main__":
    main()
