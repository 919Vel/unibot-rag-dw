"""Crea el Data Warehouse (Modelo Estrella en esquema dw) y carga los datos sintéticos.

Compatible con PostgreSQL local, Supabase (Session/Transaction Pooler) y Neon.

Uso:
    python cargar_dw.py
    python cargar_dw.py --regenerar   # regenera primero datos/02_semilla_universidad.sql
"""
from pathlib import Path
import sys

import psycopg

from config import DATABASE_URL_ADMIN
from generar_datos_sinteticos_dw import RUTA_SALIDA, generar_sql
from rag.seguridad import redactar_secretos

SCRIPTS = [
    Path("datos/01_esquema_estrella.sql"),
    RUTA_SALIDA,
    Path("datos/03_rol_solo_lectura.sql"),
    Path("sql/01_tabla_conversaciones.sql"),
]

TABLAS = [
    "dw.dim_tiempo_periodo",
    "dw.dim_programa",
    "dw.dim_sede",
    "dw.dim_modalidad",
    "dw.dim_beca_beneficio",
    "dw.fact_admision_matricula",
]


def cargar(regenerar: bool = False) -> None:
    if not DATABASE_URL_ADMIN:
        raise SystemExit(
            "Falta DATABASE_URL_ADMIN o DATABASE_URL en .env.\n"
            "Configure una conexión PostgreSQL local, Supabase o Neon (ver README.md)."
        )

    if regenerar or not RUTA_SALIDA.exists():
        conteos = generar_sql()
        print(f"Datos sintéticos generados ({conteos['fact_admision_matricula']} hechos).")

    print(f"Conectando a: {redactar_secretos(DATABASE_URL_ADMIN)}")
    # prepare_threshold=None garantiza compatibilidad con Supabase PgBouncer / Transaction Pooler
    with psycopg.connect(DATABASE_URL_ADMIN, connect_timeout=10, prepare_threshold=None) as conn:
        for script in SCRIPTS:
            print(f"Ejecutando {script}...")
            sql = script.read_text(encoding="utf-8")
            conn.execute(sql)
            conn.commit()

        print("\nResumen del Data Warehouse (esquema dw):")
        for tabla in TABLAS:
            total = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
            print(f"  - {tabla:30s}: {total:4d} registros")

        print("\nVerificación OLAP — Matriculados por facultad (periodo activo 2027-1):")
        filas = conn.execute(
            """
            SELECT pr.facultad,
                   SUM(f.total_matriculados) AS matriculados,
                   SUM(f.cupos_disponibles)  AS cupos_disp,
                   ROUND(AVG(f.puntaje_corte_icfes), 1) AS icfes_prom
            FROM dw.fact_admision_matricula f
            JOIN dw.dim_tiempo_periodo p ON f.id_periodo = p.id_periodo
            JOIN dw.dim_programa pr      ON f.id_programa = pr.id_programa
            WHERE p.es_periodo_activo = TRUE
            GROUP BY pr.facultad
            ORDER BY matriculados DESC
            """
        ).fetchall()
        for fac, mat, disp, icfes in filas:
            print(f"  * {fac:40s} | matriculados: {mat:4d} | cupos disp.: {disp:3d} | ICFES prom.: {icfes}")


if __name__ == "__main__":
    cargar(regenerar="--regenerar" in sys.argv)
