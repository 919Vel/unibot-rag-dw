"""Ejecuta las tres consultas de la rúbrica y muestra tablas Markdown."""
from pathlib import Path

import psycopg

from config import DATABASE_URL

RUTA_SQL = Path(__file__).parent / "sql/02_consultas.sql"
CONSULTAS = (
    ("Documentos más citados", "Cuenta las citas principales de las preguntas respondidas."),
    ("Porcentaje diario sin respuesta", "Divide las consultas sin respuesta por el total del día en Colombia."),
    ("Preguntas sin respuesta", "Muestra qué consultas quedaron pendientes o se rechazaron."),
)


def ejecutar_consultas(conexion) -> list:
    cursor = conexion.execute(RUTA_SQL.read_text(encoding="utf-8"))
    resultados = []
    for indice, _ in enumerate(CONSULTAS):
        if indice and not cursor.nextset():
            raise RuntimeError("Falta una consulta en sql/02_consultas.sql.")
        resultados.append(([c.name for c in cursor.description], cursor.fetchall()))
    return resultados


def _celda(valor) -> str:
    return str(valor if valor is not None else "").replace("|", r"\|").replace("\n", " ")


def imprimir_resultados(resultados: list) -> None:
    for (titulo, explicacion), (columnas, filas) in zip(CONSULTAS, resultados, strict=True):
        print(f"### {titulo}\n")
        print("| " + " | ".join(columnas) + " |")
        print("| " + " | ".join("---" for _ in columnas) + " |")
        for fila in filas:
            print("| " + " | ".join(map(_celda, fila)) + " |")
        nota = " Sin filas en esta ejecución." if not filas else ""
        print(f"\n{explicacion}{nota}\n")


def main() -> None:
    if not DATABASE_URL:
        raise SystemExit("Configure DATABASE_URL en .env.")
    with psycopg.connect(DATABASE_URL, connect_timeout=4, prepare_threshold=None) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        imprimir_resultados(ejecutar_consultas(conn))


if __name__ == "__main__":
    main()
