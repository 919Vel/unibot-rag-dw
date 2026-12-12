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
import unicodedata

from telegram import ReplyKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from config import MAX_ARCHIVO_CHAT_MB, MAX_CONCURRENCIA_LLM, TELEGRAM_TOKEN
from rag.bitacora import resumen_metricas
from rag.extraer import extraer_archivo_temporal
from rag.memoria import MEMORIA
from rag.responder import responder_completo
from rag.seguridad import LimitadorTasa, obtener_logger, validar_archivo

logger = obtener_logger("telegram")

BIENVENIDA = (
    "¡Hola! Soy UniBot 🎓, el asistente virtual de Admisiones, Registro y Bienestar "
    "de la Universidad Multicampus.\n\n"
    "Puedes preguntarme sobre carreras, tarifas, cupos, becas, simulación en cuotas, "
    "calendario 2027-1, homologaciones, prácticas, inglés, parqueaderos o bienestar. "
    "También puedes enviarme una foto o PDF escaneado para analizarlo.\n\n"
    "Comandos útiles: /nuevo (reiniciar conversación) · /metricas (resumen de uso)"
)

BOTONES = ReplyKeyboardMarkup(
    [
        ["¿Qué posgrados virtuales cuestan menos de 6.500.000?", "Resumen de matriculados por facultad"],
        ["Simula Ingeniería de Datos en Cali en 3 cuotas con Beca Excelencia", "¿Qué becas existen?"],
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
        return "¡Hasta pronto! Éxitos en tu proceso en la Universidad Multicampus."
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
    return f"\n\nFuentes consultadas:\n{etiquetas}"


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


async def manejar_texto(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Procesa mensajes de texto con memoria corta, control de tasa y gráficas automáticas."""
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
            resultado = await asyncio.to_thread(
                responder_completo,
                pregunta,
                session_id=user_id,
                canal="telegram",
            )
        await _enviar_respuesta(update.message, resultado)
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
                resultado = await asyncio.to_thread(
                    responder_completo,
                    pregunta,
                    texto_adjunto=texto_extraido,
                    nombre_adjunto=nombre,
                    session_id=user_id,
                    canal="telegram",
                )

        await _enviar_respuesta(mensaje, resultado)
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
    app.add_handler(CommandHandler("nuevo", cmd_nuevo))
    app.add_handler(CommandHandler("metricas", cmd_metricas))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.ALL, manejar_archivo_o_foto))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar_texto))
    logger.info("UniBot está en línea en Telegram. Ctrl+C para detenerlo.")
    app.run_polling()


if __name__ == "__main__":
    main()
