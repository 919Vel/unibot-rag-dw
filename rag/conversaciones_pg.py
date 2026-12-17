"""Registro de consultas de Telegram en PostgreSQL."""
from datetime import datetime
import hashlib

import psycopg

from config import CONVERSACIONES_ANON_SALT, DATABASE_URL
from rag.seguridad import redactar_secretos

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
