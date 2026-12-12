"""Configuración del asistente: carpetas, modelos y token.

Los valores secretos (el token de Telegram) se leen del archivo .env, que NO se
sube a GitHub. Copie .env.example con el nombre .env y complételo.
"""
import os
import sys

from dotenv import load_dotenv

# En la ventana de Git Bash, Python escribe con otra codificación (las tildes salen
# dañadas) y demora en mostrar los mensajes. Estas líneas corrigen las dos cosas.
for flujo in (sys.stdin, sys.stdout, sys.stderr):
    if flujo is not None and not flujo.isatty():
        flujo.reconfigure(encoding="utf-8", line_buffering=True)

load_dotenv()  # lee el archivo .env (si existe) y carga sus variables

# De dónde salen los documentos: una carpeta de Google Drive compartida como
# "Cualquier persona con el enlace". Para usar la suya, cambie este enlace.
CARPETA_DRIVE = os.getenv(
    "CARPETA_DRIVE",
    "https://drive.google.com/drive/folders/1hPsVeoEksGDCkAozOPLGIkCxSXUZOm80")

# Dónde quedan los documentos en el computador y dónde se guarda la base vectorial
CARPETA_DOCUMENTOS = "documentos"
PIE_DE_PAGINA = "Documento público para clientes"   # texto que se repite en cada hoja del PDF
CARPETA_BASE = os.getenv("CARPETA_BASE", "base_vectorial")
COLECCION = "superfresco"  # en ChromaDB, una colección es como una tabla

# Modelos de Ollama (se descargan una vez con  ollama pull <modelo>)
MODELO_EMBEDDINGS = os.getenv("MODELO_EMBEDDINGS", "embeddinggemma")

# El modelo que redacta. Se elige según la memoria RAM del computador y se cambia
# en el archivo .env:
#   8 GB o menos    llama3.2:3b   (descarga de 2 GB)
#   de 9 a 15 GB    gemma3:4b     (3,4 GB; es el que se usa en clase)
#   16 o 24 GB      gemma4:12b    (8 GB)
#   32 GB o más     gemma4:26b    (18 GB)
MODELO_LLM = os.getenv("MODELO_LLM", "gemma3:4b")
MODELOS_PARA_COMPARAR = ["llama3.2:3b", "gemma3:4b", "gemma4:12b", "gemma4:26b"]

# Parámetros del RAG
TAMANO_FRAGMENTO = 600       # caracteres máximos por fragmento
FRAGMENTOS_A_RECUPERAR = 4   # cuántos fragmentos se le pasan al modelo
DISTANCIA_MAXIMA = 0.62      # si el fragmento más cercano está más lejos, no hay respuesta

# Canal de Telegram
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
