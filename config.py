"""Configuración central de UniBot: rutas, modelos, Data Warehouse y límites de seguridad.

Los valores secretos (token de Telegram y credenciales de PostgreSQL) se leen
del archivo .env, que NO se sube a GitHub. Copie .env.example como .env.
"""
import os
import sys

from dotenv import load_dotenv

# Garantiza salida UTF-8 y sin retraso de búfer en consolas no interactivas (ej. Git Bash)
for flujo in (sys.stdin, sys.stdout, sys.stderr):
    if flujo is not None and not flujo.isatty():
        flujo.reconfigure(encoding="utf-8", line_buffering=True)

load_dotenv()

# Fuente de documentos (opcional: vacío = solo documentos locales en documentos/)
CARPETA_DRIVE = os.getenv("CARPETA_DRIVE", "https://drive.google.com/drive/folders/1ZrPmNdZGaqUeZYVif5ASu_XrC4lEckfK?usp=sharing")

# Carpetas locales y parámetros de limpieza documental
CARPETA_DOCUMENTOS = os.getenv("CARPETA_DOCUMENTOS", "documentos")
PIE_DE_PAGINA = os.getenv(
    "PIE_DE_PAGINA",
    "Unicomfacauca Popayán - Documento institucional académico de referencia",
)
CARPETA_BASE = os.getenv("CARPETA_BASE", "base_vectorial")
COLECCION = os.getenv("COLECCION", "unibot_universidad")

# Modelos y proveedores de IA (por defecto: Ollama local; en VPS: gemini o groq)
PROVEEDOR_EMBEDDINGS = os.getenv("PROVEEDOR_EMBEDDINGS", "ollama").strip().lower()
PROVEEDOR_LLM = os.getenv("PROVEEDOR_LLM", "ollama").strip().lower()
MODELO_EMBEDDINGS = os.getenv("MODELO_EMBEDDINGS", "embeddinggemma")
DIMENSIONES_EMBEDDINGS = int(os.getenv("DIMENSIONES_EMBEDDINGS", "768"))
MODELO_LLM = os.getenv("MODELO_LLM", "gemma3:4b")
OCR_MODO = os.getenv("OCR_MODO", "gemma3").strip().lower()
MODELOS_PARA_COMPARAR = ["llama3.2:3b", "gemma3:4b", "gemma4:12b", "gemma4:26b"]

# Claves API opcionales para despliegue en VPS (nunca se suben a GitHub)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")

# Parámetros del RAG
TAMANO_FRAGMENTO = int(os.getenv("TAMANO_FRAGMENTO", "1000"))
FRAGMENTOS_A_RECUPERAR = int(os.getenv("FRAGMENTOS_A_RECUPERAR", "4"))
DISTANCIA_MAXIMA = float(os.getenv("DISTANCIA_MAXIMA", "0.55"))
MEMORIA_ACTIVA = os.getenv("MEMORIA_ACTIVA", "false").strip().lower() in {"1", "true", "si", "yes"}

# Data Warehouse PostgreSQL (esquema estrella dw)
# DATABASE_URL usa unibot_lector: lectura de dw e inserción en conversaciones.
DATABASE_URL = os.getenv("DATABASE_URL")
# DATABASE_URL_ADMIN prepara el esquema y permite limpiar los registros de demostración.
DATABASE_URL_ADMIN = os.getenv("DATABASE_URL_ADMIN") or DATABASE_URL

# Canal de Telegram
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CONVERSACIONES_ANON_SALT = os.getenv("CONVERSACIONES_ANON_SALT", "unicomfacauca_unibot_2026")

# Límites de seguridad y protección contra abuso / DoS
MAX_PREGUNTA_CHARS = int(os.getenv("MAX_PREGUNTA_CHARS", "500"))
MAX_ARCHIVO_CHAT_MB = float(os.getenv("MAX_ARCHIVO_CHAT_MB", "5"))
MAX_ARCHIVO_INDEX_MB = float(os.getenv("MAX_ARCHIVO_INDEX_MB", "15"))
MAX_PAGINAS_OCR_CHAT = int(os.getenv("MAX_PAGINAS_OCR_CHAT", "3"))
MAX_PAGINAS_OCR_INDEX = int(os.getenv("MAX_PAGINAS_OCR_INDEX", "25"))
RATE_LIMIT_MENSAJES = int(os.getenv("RATE_LIMIT_MENSAJES", "6"))
RATE_LIMIT_VENTANA_SEG = int(os.getenv("RATE_LIMIT_VENTANA_SEG", "60"))
MAX_CONCURRENCIA_LLM = int(os.getenv("MAX_CONCURRENCIA_LLM", "2"))
SQL_TIMEOUT_MS = int(os.getenv("SQL_TIMEOUT_MS", "3000"))
SQL_MAX_FILAS = int(os.getenv("SQL_MAX_FILAS", "25"))
