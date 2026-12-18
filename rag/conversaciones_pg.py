"""Registro de consultas de Telegram en PostgreSQL."""
from datetime import datetime
import hashlib
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urlparse

import psycopg

from config import CONVERSACIONES_ANON_SALT, DATABASE_URL
from rag.seguridad import obtener_logger, redactar_secretos

logger = obtener_logger("conversaciones_pg")

PREFIJO_DEMO = "demo_"
PATRON_CODIGO_DEMO = rf"^{PREFIJO_DEMO}usr_[0-9a-f]{{12}}$"


def anonimizar_usuario(user_id: int) -> str:
    huella = hashlib.sha256(f"{CONVERSACIONES_ANON_SALT}:{user_id}".encode()).hexdigest()
    return f"usr_{huella[:12]}"


def guardar_conversacion(
    user_id: int,
    pregunta: str,
    resultado: dict,
    *,
    fecha_hora: datetime | None = None,
    demostracion: bool = False,
    conexion=None,
) -> None:
    """Persiste una consulta y permite identificar los registros de una simulación."""
    codigo_persona = anonimizar_usuario(user_id)
    if demostracion:
        codigo_persona = PREFIJO_DEMO + codigo_persona
    datos = (
        fecha_hora,
        codigo_persona,
        redactar_secretos(pregunta),
        redactar_secretos(resultado["respuesta"]),
        resultado["documento_citado"],
        resultado["distancia"],
        resultado["respondida"],
        resultado["latencia_seg"],
    )
    sql = """
        INSERT INTO public.conversaciones
            (fecha_hora, codigo_persona, pregunta, respuesta, documento_citado, distancia,
             respondida, segundos_tardados)
        VALUES (COALESCE(%s::timestamptz, CURRENT_TIMESTAMP), %s, %s, %s, %s, %s, %s, %s)
    """
    if conexion is not None:
        conexion.execute(sql, datos)
        return
    if not DATABASE_URL:
        raise RuntimeError("Configure DATABASE_URL para registrar conversaciones.")
    with psycopg.connect(DATABASE_URL, connect_timeout=4, prepare_threshold=None) as conn:
        conn.execute("SET TRANSACTION READ WRITE")
        conn.execute(sql, datos)


def contar_conversaciones_demo(conexion) -> int:
    return conexion.execute(
        "SELECT COUNT(*) FROM public.conversaciones WHERE codigo_persona ~ %s",
        (PATRON_CODIGO_DEMO,),
    ).fetchone()[0]


def bloquear_conversaciones_demo(conexion) -> None:
    """Serializa la inserción y la limpieza del lote de demostración."""
    conexion.execute("SELECT pg_advisory_xact_lock(hashtext('unibot:conversaciones_demo'))")


def _buscar_pg_ctl() -> str | None:
    ruta = shutil.which("pg_ctl")
    if ruta:
        return ruta
    candidatos = sorted(Path("/usr/lib/postgresql").glob("*/bin/pg_ctl"))
    return str(candidatos[-1]) if candidatos else None


def asegurar_postgres_activo(ruta_proyecto: Path | None = None) -> None:
    """Verifica conexión a PostgreSQL y arranca .pgdata local si está detenido."""
    if not DATABASE_URL:
        raise SystemExit("Falta DATABASE_URL en .env; las conversaciones no se podrían guardar.")
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=5, prepare_threshold=None):
            return
    except psycopg.OperationalError as error:
        base = ruta_proyecto or Path(__file__).resolve().parent.parent
        pgdata = base / ".pgdata"
        host = (urlparse(DATABASE_URL).hostname or "").lower()
        pg_ctl = _buscar_pg_ctl() if host in {"localhost", "127.0.0.1", ""} and (pgdata / "PG_VERSION").exists() else None
        if not pg_ctl:
            raise SystemExit(
                f"No hay conexión con PostgreSQL ({redactar_secretos(DATABASE_URL)}): {type(error).__name__}"
            ) from error

        log_pg = pgdata / "postgres.log"
        logger.info("PostgreSQL local apagado; iniciando clúster en %s...", pgdata)
        subprocess.run([pg_ctl, "-D", str(pgdata), "-l", str(log_pg), "start"], check=True)
        with psycopg.connect(DATABASE_URL, connect_timeout=5, prepare_threshold=None):
            logger.info("PostgreSQL local listo para guardar conversaciones.")
