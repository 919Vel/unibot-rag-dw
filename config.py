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

PERFILES_IA: dict[str, dict[str, str]] = {
    "local": {
        "PROVEEDOR_EMBEDDINGS": "ollama",
        "MODELO_EMBEDDINGS": "embeddinggemma",
        "DIMENSIONES_EMBEDDINGS": "768",
        "PROVEEDOR_LLM": "ollama",
        "MODELO_LLM": "gemma3:4b",
        "OCR_MODO": "gemma3",
        "CARPETA_BASE": "base_vectorial",
    },
    "gemini": {
        "PROVEEDOR_EMBEDDINGS": "gemini",
        "MODELO_EMBEDDINGS": "gemini-embedding-2",
        "DIMENSIONES_EMBEDDINGS": "768",
        "PROVEEDOR_LLM": "gemini",
        "MODELO_LLM": "gemini-3.5-flash-lite",
        "OCR_MODO": "gemini",
        "CARPETA_BASE": "base_vectorial_gemini",
    },
    "hibrido": {
        "PROVEEDOR_EMBEDDINGS": "ollama",
        "MODELO_EMBEDDINGS": "embeddinggemma",
        "DIMENSIONES_EMBEDDINGS": "768",
        "PROVEEDOR_LLM": "gemini",
        "MODELO_LLM": "gemini-3.5-flash-lite",
        "OCR_MODO": "rapidocr",
        "CARPETA_BASE": "base_vectorial",
    },
    "groq": {
        "PROVEEDOR_EMBEDDINGS": "ollama",
        "MODELO_EMBEDDINGS": "embeddinggemma",
        "DIMENSIONES_EMBEDDINGS": "768",
        "PROVEEDOR_LLM": "groq",
        "MODELO_LLM": "openai/gpt-oss-20b",
        "OCR_MODO": "rapidocr",
        "CARPETA_BASE": "base_vectorial",
    },
}
_CLAVES_PERFIL = tuple(PERFILES_IA["local"])


def _extraer_perfil_cli(argv: list[str]) -> str | None:
    """Lee y retira `--perfil <nombre>` o `--perfil=<nombre>` de argv."""
    restantes: list[str] = [argv[0]] if argv else []
    elegido: str | None = None
    i = 1
    while i < len(argv):
        arg = argv[i]
        if arg == "--perfil":
            if i + 1 >= len(argv) or argv[i + 1].startswith("-"):
                raise SystemExit(f"Falta el nombre después de --perfil. Opciones: {', '.join(PERFILES_IA)}")
            elegido = argv[i + 1].strip().lower()
            i += 2
            continue
        if arg.startswith("--perfil="):
            elegido = arg.split("=", 1)[1].strip().lower()
            i += 1
            continue
        restantes.append(arg)
        i += 1
    if elegido is not None:
        argv[:] = restantes
    return elegido


def resolver_config_ia(perfil_cli: str | None = None) -> tuple[str, dict[str, str]]:
    """Resuelve el perfil activo y sus parámetros con prioridad CLI/shell > .env > defecto."""
    perfil_shell = os.environ.get("PERFIL_IA", "").strip().lower()
    claves_shell = {clave: os.environ[clave] for clave in _CLAVES_PERFIL if clave in os.environ}

    load_dotenv()

    if perfil_cli:
        perfil = perfil_cli.strip().lower()
        forzado = True
    elif perfil_shell:
        perfil = perfil_shell
        forzado = True
    else:
        perfil = os.getenv("PERFIL_IA", "").strip().lower() or "local"
        forzado = False

    if perfil not in PERFILES_IA:
        raise ValueError(
            f"PERFIL_IA no soportado: '{perfil}'. Use uno de: {', '.join(PERFILES_IA)}."
        )

    base = PERFILES_IA[perfil]
    valores = {
        clave: (claves_shell.get(clave, base[clave]) if forzado else (os.getenv(clave) or base[clave]))
        for clave in _CLAVES_PERFIL
    }
    return perfil, valores


PERFIL_IA, _CFG_IA = resolver_config_ia(_extraer_perfil_cli(sys.argv))

# Fuente de documentos (opcional: vacío = solo documentos locales en documentos/)
CARPETA_DRIVE = os.getenv("CARPETA_DRIVE", "https://drive.google.com/drive/folders/1ZrPmNdZGaqUeZYVif5ASu_XrC4lEckfK?usp=sharing")

# Carpetas locales y parámetros de limpieza documental
CARPETA_DOCUMENTOS = os.getenv("CARPETA_DOCUMENTOS", "documentos")
PIE_DE_PAGINA = os.getenv(
    "PIE_DE_PAGINA",
    "Unicomfacauca Popayán - Documento institucional académico de referencia",
)
CARPETA_BASE = _CFG_IA["CARPETA_BASE"]
COLECCION = os.getenv("COLECCION", "unibot_universidad")

# Modelos y proveedores de IA resueltos según PERFIL_IA / --perfil
PROVEEDOR_EMBEDDINGS = _CFG_IA["PROVEEDOR_EMBEDDINGS"].strip().lower()
PROVEEDOR_LLM = _CFG_IA["PROVEEDOR_LLM"].strip().lower()
MODELO_EMBEDDINGS = _CFG_IA["MODELO_EMBEDDINGS"]
DIMENSIONES_EMBEDDINGS = int(_CFG_IA["DIMENSIONES_EMBEDDINGS"])
MODELO_LLM = _CFG_IA["MODELO_LLM"]
OCR_MODO = _CFG_IA["OCR_MODO"].strip().lower()
MODELOS_PARA_COMPARAR = ["llama3.2:3b", "gemma3:4b", "gemma4:12b", "gemma4:26b"]


def resumen_perfil_ia() -> str:
    """Devuelve un resumen legible del perfil activo al arrancar."""
    return (
        f"Perfil: {PERFIL_IA} | "
        f"Embeddings: {PROVEEDOR_EMBEDDINGS}/{MODELO_EMBEDDINGS} | "
        f"LLM: {PROVEEDOR_LLM}/{MODELO_LLM} | "
        f"OCR: {OCR_MODO} | Base: {CARPETA_BASE}"
    )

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
