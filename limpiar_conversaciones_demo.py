"""Consulta o elimina exclusivamente los registros de demostración de UniBot."""
import argparse

import psycopg

from config import DATABASE_URL_ADMIN
from rag.conversaciones_pg import (
    PATRON_CODIGO_DEMO,
    bloquear_conversaciones_demo,
    contar_conversaciones_demo,
)


def eliminar_conversaciones_demo(conexion) -> int:
    bloquear_conversaciones_demo(conexion)
    return conexion.execute(
        "DELETE FROM public.conversaciones WHERE codigo_persona ~ %s",
        (PATRON_CODIGO_DEMO,),
    ).rowcount


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Elimina los registros del lote simulado.")
    args = parser.parse_args()
    if not DATABASE_URL_ADMIN:
        raise SystemExit("Configure DATABASE_URL_ADMIN en .env.")

    with psycopg.connect(DATABASE_URL_ADMIN, connect_timeout=4, prepare_threshold=None) as conexion:
        if args.aplicar:
            conexion.execute("SET TRANSACTION READ WRITE")
            eliminadas = eliminar_conversaciones_demo(conexion)
        else:
            conexion.execute("SET TRANSACTION READ ONLY")
            existentes = contar_conversaciones_demo(conexion)

    if args.aplicar:
        print(f"Registros de demostración eliminados: {eliminadas}.")
    else:
        print(f"Registros de demostración que eliminaría --aplicar: {existentes}.")


if __name__ == "__main__":
    main()
