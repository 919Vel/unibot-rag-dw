"""Registro de consultas de Telegram en PostgreSQL."""
from datetime import datetime
import hashlib

import psycopg

from config import CONVERSACIONES_ANON_SALT, DATABASE_URL
from rag.seguridad import redactar_secretos


def anonimizar_usuario(user_id: int) -> str:
    huella = hashlib.sha256(f"{CONVERSACIONES_ANON_SALT}:{user_id}".encode()).hexdigest()
    return f"usr_{huella[:12]}"


def guardar_conversacion(
    user_id: int,
    pregunta: str,
    resultado: dict,
    *,
    fecha_hora: datetime | None = None,
    conexion=None,
) -> None:
    """Persiste una consulta. Acepta una transacción externa para verificaciones con rollback."""
    datos = (
        fecha_hora,
        anonimizar_usuario(user_id),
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
