"""Paso 6. El canal: un bot de Telegram que usa el núcleo RAG.

Antes de correrlo:
  1. En Telegram, abra un chat con @BotFather, envíe /newbot y siga las instrucciones.
  2. Copie el token que le entrega y péguelo en el archivo .env  (TELEGRAM_TOKEN=...).
  3. Cargue la base vectorial:  python indexar.py
Luego:
    python bot_telegram.py
El bot responde mientras este programa esté abierto (Ctrl+C lo detiene).
"""
import asyncio
import re
import unicodedata

from telegram import ReplyKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from config import TELEGRAM_TOKEN
from rag.responder import responder

BIENVENIDA = ("¡Hola! Soy Fresi 🍓, el asistente virtual de SuperFresco.\n\n"
              "Pregúnteme por sedes y horarios, domicilios, cambios y devoluciones, "
              "el Club SuperFresco o nuestras recetas. Escriba su pregunta o toque un botón.")

BOTONES = ReplyKeyboardMarkup([
    ["¿A qué hora abren en Popayán?", "¿Cuánto cuesta el domicilio?"],
    ["¿Cómo devuelvo un producto?", "¿Cómo funciona el Club SuperFresco?"],
    ["Quiero una receta económica"],
], resize_keyboard=True)

# Palabras de cortesía. Un mensaje que solo tiene estas no es una pregunta.
CORTESIA = set("hola holi hey saludos buenas buenos buen dia dias tarde tardes noche noches "
               "que tal como estas esta usted muy bien fresi ok vale listo perfecto genial "
               "gracias muchas mil amable chao adios hasta luego pronto".split())


def contestar_cortesia(texto):
    """Contesta un saludo, un gracias o una despedida. Si es una pregunta, devuelve None."""
    texto = unicodedata.normalize("NFD", texto.lower())   # separa las tildes de las letras
    texto = texto.encode("ascii", "ignore").decode()      # y las quita: "días" queda "dias"
    palabras = set(re.findall(r"[a-z]+", texto))          # deja solo las palabras
    if palabras - CORTESIA:                               # sobra alguna palabra: es una pregunta
        return None
    if "gracias" in palabras:
        return "¡Con gusto! 😊 Si tiene otra pregunta, aquí estoy."
    if palabras & {"chao", "adios", "luego"}:
        return "¡Hasta pronto! Gracias por escribir a SuperFresco."
    return BIENVENIDA


async def inicio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Responde al comando /start con la bienvenida y los botones."""
    await update.message.reply_text(BIENVENIDA, reply_markup=BOTONES)


async def mensaje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Responde cualquier mensaje de texto: la cortesía directo y las preguntas con el RAG."""
    pregunta = update.message.text
    saludo = contestar_cortesia(pregunta)
    if saludo:                                                          # un saludo no se busca en los documentos
        await update.message.reply_text(saludo, reply_markup=BOTONES)
        return
    await update.message.chat.send_action(ChatAction.TYPING)           # muestra "escribiendo..."
    respuesta, fuentes = await asyncio.to_thread(responder, pregunta)  # el RAG corre sin bloquear el bot
    if fuentes:                                                         # cita el documento más relevante
        respuesta += f"\n\n📄 Fuente: {fuentes[0].split(' (')[0]}"
    await update.message.reply_text(respuesta, reply_markup=BOTONES)


def main():
    if not TELEGRAM_TOKEN:
        raise SystemExit("Falta TELEGRAM_TOKEN en el archivo .env (ver README).")
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", inicio))                          # /start
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mensaje))  # todo lo demás
    print("Fresi está en línea en Telegram. Ctrl+C para detenerlo.")
    app.run_polling()                                                          # pregunta a Telegram si hay mensajes nuevos


if __name__ == "__main__":
    main()
