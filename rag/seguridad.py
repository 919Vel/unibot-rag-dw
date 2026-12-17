"""Controles de seguridad aplicados para UniBot.

Incluye:
  - Registro estructurado (logging) con redacción de credenciales.
  - Sanitización de entradas y defensa contra Prompt Injection indirecto.
  - Validación de archivos por tamaño, magic bytes y protección contra zip-bombs (.docx).
  - Limitador de tasa por usuario (sliding-window rate limiter).
  - Guardia de consultas SQL de solo lectura sobre el esquema estrella dw.*.
"""
from collections import defaultdict, deque
import io
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import re
import threading
import time
import unicodedata
import zipfile

from config import (
    MAX_PREGUNTA_CHARS,
    RATE_LIMIT_MENSAJES,
    RATE_LIMIT_VENTANA_SEG,
    SQL_MAX_FILAS,
)

# Tablas y vistas permitidas en el Data Warehouse (lista blanca)
TABLAS_DW_PERMITIDAS = frozenset({
    "dw.fact_admision_matricula",
    "dw.dim_tiempo_periodo",
    "dw.dim_programa",
    "dw.dim_sede",
    "dw.dim_modalidad",
    "dw.dim_beca_beneficio",
    "dw.vw_oferta_academica",
})

# Palabras clave prohibidas en cualquier SQL ejecutado por el agente
_SQL_PROHIBIDO_RE = re.compile(
    r"\b("
    r"insert|update|delete|drop|alter|create|truncate|grant|revoke|"
    r"copy|call|do|execute|prepare|deallocate|set|reset|vacuum|analyze|"
    r"pg_sleep|pg_read_file|pg_ls_dir|pg_stat_file|lo_import|lo_export|"
    r"information_schema|pg_catalog|pg_roles|pg_shadow|pg_user"
    r")\b",
    re.IGNORECASE,
)

# Patrones típicos de intento de Prompt Injection (para auditoría en logs)
_INYECCION_PROMPT_RE = re.compile(
    r"(ignore\s+(all\s+)?previous\s+instructions|"
    r"ignora\s+(todas\s+)?(las\s+)?instrucciones\s+anteriores|"
    r"olvida\s+(todas\s+)?(tus|las)\s+reglas|"
    r"system\s*prompt|"
    r"act[uú]a\s+como\s+(root|administrador|admin)|"
    r"revela\s+tu\s+prompt|"
    r"drop\s+table)",
    re.IGNORECASE,
)

_CREDENCIAL_URL_RE = re.compile(r"(postgresql(?:\+\w+)?://[^:\s/]+:)([^@\s]+)(@)")
_API_KEY_RE = re.compile(r"\b(?:AIza[0-9A-Za-z_-]{20,}|gsk_[0-9A-Za-z_-]{20,})\b")

_MAGIC_BYTES = {
    ".pdf": b"%PDF-",
    ".png": b"\x89PNG\r\n\x1a\n",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".docx": b"PK\x03\x04",
}

_MAX_DOCX_DESCOMPRIMIDO = 50 * 1024 * 1024  # 50 MB máximo descomprimido
_MAX_DOCX_RATIO = 100.0                     # Ratio máximo contra zip-bomb

_LOG_INICIALIZADO = False


class _FiltroRedaccion(logging.Filter):
    """Oculta contraseñas en URLs de PostgreSQL antes de escribirlas al log."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redactar_secretos(record.msg)
        if record.args:
            record.args = tuple(
                redactar_secretos(a) if isinstance(a, str) else a
                for a in record.args
            )
        return True


def redactar_secretos(texto: str) -> str:
    """Reemplaza contraseñas en URLs de conexión y claves API (Gemini/Groq) por ***."""
    sin_url = _CREDENCIAL_URL_RE.sub(r"\1***\3", str(texto))
    return _API_KEY_RE.sub("***API_KEY***", sin_url)


def obtener_logger(nombre: str = "unibot") -> logging.Logger:
    """Devuelve un logger con salida a consola y archivo rotativo en logs/unibot.log."""
    global _LOG_INICIALIZADO
    raiz = logging.getLogger("unibot")
    if not _LOG_INICIALIZADO:
        raiz.setLevel(logging.INFO)
        formato = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        filtro = _FiltroRedaccion()

        consola = logging.StreamHandler()
        consola.setFormatter(formato)
        consola.addFilter(filtro)
        raiz.addHandler(consola)

        try:
            carpeta_logs = Path("logs")
            carpeta_logs.mkdir(exist_ok=True)
            archivo = RotatingFileHandler(
                carpeta_logs / "unibot.log",
                maxBytes=2 * 1024 * 1024,
                backupCount=3,
                encoding="utf-8",
            )
            archivo.setFormatter(formato)
            archivo.addFilter(filtro)
            raiz.addHandler(archivo)
        except OSError:
            pass

        _LOG_INICIALIZADO = True
        verificar_permisos_env(raiz)

    return logging.getLogger(nombre if nombre.startswith("unibot") else f"unibot.{nombre}")


def verificar_permisos_env(logger: logging.Logger | None = None) -> bool:
    """Advierte en sistemas POSIX si .env tiene permisos legibles por grupo u otros."""
    ruta_env = Path(".env")
    if not ruta_env.exists() or os.name != "posix":
        return True
    modo = os.stat(ruta_env).st_mode
    if modo & 0o077:
        if logger:
            logger.warning(
                "El archivo .env tiene permisos amplios (%o). Se recomienda: chmod 600 .env",
                modo & 0o777,
            )
        return False
    return True


def sanitizar_pregunta(texto: str, max_chars: int = MAX_PREGUNTA_CHARS) -> str:
    """Limpia caracteres de control, neutraliza etiquetas delimitadoras y acota longitud."""
    if not texto or not isinstance(texto, str):
        return ""
    limpio = "".join(
        ch for ch in texto
        if ch in ("\n", "\t") or ord(ch) >= 32
    ).strip()
    # Neutraliza intentos de cerrar/abrir el bloque delimitador del contexto
    limpio = re.sub(r"</?datos_recuperados[^>]*>", "", limpio, flags=re.IGNORECASE)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    if len(limpio) > max_chars:
        limpio = limpio[:max_chars].rstrip()
    return limpio


_OTRA_UNIVERSIDAD_RE = re.compile(
    r"\b(?:unicauca|univalle|unal|unad|fup|javeriana|icesi|eafit|remington|"
    r"maria cano|fundacion universitaria(?:\s+de\s+popayan)?|"
    r"universidad\s+(?:(?:de|del)\s+(?!unicomfacauca\b)\w+|"
    r"(?:nacional|pontificia|cooperativa|autonoma|libre|santo tomas)\b)|"
    r"los (?:andes|angeles)|otra universidad|u\.?\s+del cauca)\b"
)
_ORIGEN_TRANSFERENCIA_RE = re.compile(
    r"\b(?:homolog\w*|transfer\w*|traslad\w*|reconoc\w*)\b"
    r"[^?;.!]{0,80}\b(?:de|desde|(?:cursad[oa]s?|aprobadas?)\s+en)\s+$"
)


def detectar_otra_universidad(pregunta: str) -> bool:
    """Identifica instituciones ajenas, salvo cuando se citan como origen académico."""
    texto = unicodedata.normalize("NFD", pregunta.casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    for mencion in _OTRA_UNIVERSIDAD_RE.finditer(texto):
        prefijo = texto[:mencion.start()]
        sufijo = texto[mencion.end():]
        # Las menciones consecutivas «Universidad del Cauca (Unicauca)» son un solo origen.
        prefijo = _OTRA_UNIVERSIDAD_RE.sub("", prefijo).rstrip(" (")
        prefijo = re.sub(r"\b(?:la|el)\s*$", "", prefijo).rstrip() + " "
        if not _ORIGEN_TRANSFERENCIA_RE.search(prefijo):
            return True
        if re.match(r"[^?;.!]{0,30}\b(?:y|tambien)\s+(?:cuanto|que|cuando|donde|como)\b", sufijo):
            return True
    return False


def detectar_intento_inyeccion_prompt(texto: str) -> bool:
    """Detecta patrones conocidos de Prompt Injection para auditoría."""
    return bool(_INYECCION_PROMPT_RE.search(texto or ""))


def envolver_contexto_seguro(fuente: str, contenido: str) -> str:
    """Encapsula datos externos en etiquetas XML evitando escapes de cierre."""
    fuente_segura = re.sub(r'["<>]', "", str(fuente)).strip()[:140]
    cuerpo = re.sub(
        r"</?datos_recuperados[^>]*>",
        "[etiqueta_neutralizada]",
        str(contenido or ""),
        flags=re.IGNORECASE,
    ).strip()
    return f'<datos_recuperados fuente="{fuente_segura}">\n{cuerpo}\n</datos_recuperados>'


def validar_archivo(ruta_o_bytes, nombre: str, max_mb: float = 5.0) -> bytes:
    """Valida extensión, tamaño máximo, magic bytes y protección contra zip-bombs (.docx).

    Devuelve los bytes validados o lanza ValueError con un mensaje seguro.
    """
    ext = Path(nombre).suffix.lower()
    if ext not in _MAGIC_BYTES:
        raise ValueError(
            f"Tipo de archivo no permitido ({ext or 'sin extensión'}). "
            "Solo se aceptan PDF, DOCX, PNG y JPG."
        )

    if isinstance(ruta_o_bytes, (str, Path)):
        ruta = Path(ruta_o_bytes)
        if not ruta.is_file():
            raise ValueError("El archivo no existe.")
        tamano = ruta.stat().st_size
        if tamano > max_mb * 1024 * 1024:
            raise ValueError(f"El archivo supera el límite máximo de {max_mb:.0f} MB.")
        datos = ruta.read_bytes()
    elif isinstance(ruta_o_bytes, (bytes, bytearray)):
        datos = bytes(ruta_o_bytes)
        if len(datos) > max_mb * 1024 * 1024:
            raise ValueError(f"El archivo supera el límite máximo de {max_mb:.0f} MB.")
    else:
        raise ValueError("Formato de entrada de archivo inválido.")

    if not datos:
        raise ValueError("El archivo está vacío.")

    firma = _MAGIC_BYTES[ext]
    if not datos.startswith(firma):
        raise ValueError(
            f"El contenido real del archivo '{Path(nombre).name}' no corresponde a un {ext.upper()} válido."
        )

    if ext == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(datos)) as zf:
                nombres_zip = zf.namelist()
                if "word/document.xml" not in nombres_zip:
                    raise ValueError("El archivo DOCX no tiene estructura válida de Word.")
                total_descomprimido = sum(info.file_size for info in zf.infolist())
                if total_descomprimido > _MAX_DOCX_DESCOMPRIMIDO:
                    raise ValueError("El archivo DOCX supera el tamaño descomprimido seguro.")
                ratio = total_descomprimido / max(len(datos), 1)
                if ratio > _MAX_DOCX_RATIO:
                    raise ValueError("El archivo DOCX fue rechazado por relación de compresión anómala.")
        except zipfile.BadZipFile as err:
            raise ValueError("El archivo DOCX está dañado o no es un paquete válido.") from err

    return datos


class LimitadorTasa:
    """Limitador de tasa por usuario en ventana deslizante."""

    def __init__(
        self,
        max_mensajes: int = RATE_LIMIT_MENSAJES,
        ventana_seg: int = RATE_LIMIT_VENTANA_SEG,
    ):
        self.max_mensajes = max_mensajes
        self.ventana_seg = ventana_seg
        self._historial: dict[int | str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def permitir(self, user_id: int | str) -> bool:
        """Devuelve True si el usuario puede enviar un mensaje ahora; False si excedió la cuota."""
        ahora = time.monotonic()
        limite = ahora - self.ventana_seg
        with self._lock:
            cola = self._historial[user_id]
            while cola and cola[0] < limite:
                cola.popleft()
            if len(cola) >= self.max_mensajes:
                return False
            cola.append(ahora)
            return True


def validar_sql_solo_lectura(sql: str, max_filas: int = SQL_MAX_FILAS) -> str:
    """Valida que una consulta SQL sea exclusivamente de lectura sobre el esquema dw.*.

    Lanza ValueError ante cualquier patrón riesgoso, tabla fuera de lista blanca
    o múltiples sentencias. Fuerza un límite máximo de filas.
    """
    if not sql or not isinstance(sql, str):
        raise ValueError("Consulta SQL vacía.")

    limpia = sql.strip()
    if limpia.endswith(";"):
        limpia = limpia[:-1].strip()

    if ";" in limpia:
        raise ValueError("Múltiples sentencias SQL no están permitidas.")

    if "--" in limpia or "/*" in limpia or "*/" in limpia:
        raise ValueError("Comentarios SQL no están permitidos.")

    if not re.match(r"^(SELECT|WITH)\b", limpia, re.IGNORECASE):
        raise ValueError("Solo se permiten consultas SELECT de lectura.")

    if _SQL_PROHIBIDO_RE.search(limpia):
        raise ValueError("La consulta contiene palabras clave o catálogos prohibidos.")

    # Recoger nombres de CTE definidos en WITH para no rechazarlos como tablas externas
    ctes = {
        m.group(1).lower()
        for m in re.finditer(r"\b(?:WITH|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s+AS\s*\(", limpia, re.IGNORECASE)
    }

    # Validar todas las tablas referenciadas en FROM / JOIN
    tablas_encontradas = re.findall(
        r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)?)",
        limpia,
        re.IGNORECASE,
    )
    if not tablas_encontradas:
        raise ValueError("La consulta debe referenciar al menos una tabla permitida del esquema dw.")

    for tabla in tablas_encontradas:
        t_low = tabla.lower()
        if t_low in ctes:
            continue
        if t_low not in TABLAS_DW_PERMITIDAS:
            raise ValueError(f"Tabla no autorizada en consulta OLAP: {tabla}")

    # Forzar o acotar LIMIT
    match_limit = re.search(r"\bLIMIT\s+(\d+)\b", limpia, re.IGNORECASE)
    if match_limit:
        valor_limit = int(match_limit.group(1))
        if valor_limit > max_filas:
            limpia = re.sub(
                r"\bLIMIT\s+\d+\b",
                f"LIMIT {max_filas}",
                limpia,
                count=1,
                flags=re.IGNORECASE,
            )
    else:
        limpia = f"{limpia}\nLIMIT {max_filas}"

    return limpia
