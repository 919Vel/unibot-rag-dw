"""Generador reproducible de datos sintéticos para el Data Warehouse de UniBot.

Genera el archivo SQL listo para ejecutar en PostgreSQL local, Supabase o Neon:
    datos/02_semilla_universidad.sql

Uso:
    python generar_datos_sinteticos_dw.py
"""
from pathlib import Path
import random

RUTA_SALIDA = Path("datos/02_semilla_universidad.sql")

PERIODOS = [
    (1, "2025-1", 2025, 1, "2024-10-01", "2025-01-24", False),
    (2, "2025-2", 2025, 2, "2025-04-01", "2025-07-22", False),
    (3, "2026-1", 2026, 1, "2025-10-01", "2026-01-23", False),
    (4, "2026-2", 2026, 2, "2026-04-01", "2026-07-24", False),
    (5, "2027-1", 2027, 1, "2026-10-01", "2027-01-25", True),
]

# (id, snies, nombre, facultad, nivel, creditos, semestres, acreditado, matricula_2025_cop, icfes_base, empleab_base)
PROGRAMAS = [
    (1, "SNIES-109101", "Ingeniería de Datos e Inteligencia Artificial", "Ingeniería y Tecnología", "Pregrado", 160, 9, True, 6_400_000, 325, 95.5),
    (2, "SNIES-102340", "Ingeniería de Sistemas", "Ingeniería y Tecnología", "Pregrado", 162, 10, True, 6_100_000, 315, 94.0),
    (3, "SNIES-103112", "Ingeniería Industrial", "Ingeniería y Tecnología", "Pregrado", 164, 10, True, 5_900_000, 305, 91.2),
    (4, "SNIES-104220", "Administración de Empresas", "Ciencias Económicas y Administrativas", "Pregrado", 152, 9, True, 4_700_000, 285, 88.0),
    (5, "SNIES-104510", "Contaduría Pública", "Ciencias Económicas y Administrativas", "Pregrado", 154, 9, False, 4_200_000, 275, 89.5),
    (6, "SNIES-105880", "Medicina", "Ciencias de la Salud", "Pregrado", 240, 12, True, 13_800_000, 370, 96.4),
    (7, "SNIES-105912", "Enfermería", "Ciencias de la Salud", "Pregrado", 160, 8, True, 5_600_000, 300, 93.1),
    (8, "SNIES-106301", "Psicología", "Humanidades y Ciencias Sociales", "Pregrado", 156, 10, True, 5_100_000, 290, 86.2),
    (9, "SNIES-106445", "Derecho", "Humanidades y Ciencias Sociales", "Pregrado", 166, 10, True, 5_300_000, 298, 87.5),
    (10, "SNIES-111205", "Especialización en Analítica de Negocios", "Ingeniería y Tecnología", "Especialización", 28, 2, True, 5_400_000, 300, 94.8),
    (11, "SNIES-111289", "Especialización en Ciberseguridad", "Ingeniería y Tecnología", "Especialización", 30, 2, False, 5_700_000, 305, 95.2),
    (12, "SNIES-112044", "Maestría en Ciencia de Datos", "Ingeniería y Tecnología", "Maestría", 52, 4, True, 7_800_000, 320, 96.8),
]

SEDES = [
    (1, "CALI", "Campus Sur Cali", "Cali", "Valle del Cauca", "Calle 18 # 118-250, Pance"),
    (2, "POPY", "Campus Histórico Popayán", "Popayán", "Cauca", "Carrera 5 # 4-70, Centro"),
    (3, "PAST", "Campus Andino Pasto", "Pasto", "Nariño", "Avenida Panamericana Km 3"),
    (4, "BOGO", "Campus Norte Bogotá", "Bogotá", "Cundinamarca", "Autopista Norte # 195-40"),
    (5, "VIRT", "Campus Digital Nacional", "Virtual", "Nacional", "Plataforma LMS Universidad Multicampus"),
]

MODALIDADES = [
    (1, "Presencial", "Diurna"),
    (2, "Presencial", "Nocturna"),
    (3, "Híbrida", "Fin de semana"),
    (4, "Virtual", "Flexible 24/7"),
    (5, "Presencial", "Fin de semana"),
]

BECAS = [
    (1, "PLENA", "Matrícula Plena (Sin Beca)", 0.00, 0.00, "Todos"),
    (2, "BECA_EXCELENCIA", "Beca Excelencia Académica", 50.00, 4.50, "Pregrado y Posgrado"),
    (3, "BECA_LIDERAZGO", "Beca Liderazgo Regional", 30.00, 4.00, "Pregrado"),
    (4, "BECA_STEM", "Beca Talento Mujeres y Jóvenes STEM", 40.00, 4.20, "Ingeniería y Tecnología"),
    (5, "CONVENIO_EGRESADO", "Descuento Familiar y Egresados", 15.00, 3.80, "Todos"),
]

# Oferta realista por programa: lista de tuplas (id_sede, id_modalidad)
OFERTA_BASE = {
    1: [(1, 1), (4, 1), (5, 4)],               # Ing. Datos e IA: Cali, Bogotá, Virtual
    2: [(1, 1), (2, 1), (3, 2), (5, 4)],       # Ing. Sistemas: Cali, Popayán, Pasto, Virtual
    3: [(1, 1), (2, 2), (4, 2)],               # Ing. Industrial: Cali, Popayán, Bogotá
    4: [(1, 2), (2, 1), (3, 1), (5, 4)],       # Administración: Cali, Popayán, Pasto, Virtual
    5: [(2, 2), (3, 2), (5, 4)],               # Contaduría: Popayán, Pasto, Virtual
    6: [(1, 1), (4, 1)],                       # Medicina: Cali, Bogotá
    7: [(2, 1), (3, 1)],                       # Enfermería: Popayán, Pasto
    8: [(1, 1), (2, 1), (3, 1)],               # Psicología: Cali, Popayán, Pasto
    9: [(1, 2), (2, 1), (4, 2)],               # Derecho: Cali, Popayán, Bogotá
    10: [(1, 3), (5, 4)],                      # Esp. Analítica: Cali Híbrida, Virtual
    11: [(4, 3), (5, 4)],                      # Esp. Ciberseguridad: Bogotá Híbrida, Virtual
    12: [(1, 3), (4, 5), (5, 4)],              # Maestría Ciencia de Datos: Cali, Bogotá, Virtual
}


def sql_str(valor: str) -> str:
    return "'" + valor.replace("'", "''") + "'"


def generar_sql(ruta_salida: Path = RUTA_SALIDA) -> dict[str, int]:
    """Genera las sentencias INSERT del modelo estrella y devuelve los conteos."""
    rng = random.Random(2027)
    lineas = [
        "-- ============================================================================",
        "-- Datos sintéticos del Data Warehouse UniBot (generados automáticamente)",
        "-- Script generador: generar_datos_sinteticos_dw.py (semilla fija: 2027)",
        "-- ============================================================================",
        "",
        "BEGIN;",
        "",
        "-- 1. dim_tiempo_periodo",
    ]

    for p in PERIODOS:
        lineas.append(
            "INSERT INTO dw.dim_tiempo_periodo "
            "(id_periodo, codigo_periodo, anio, semestre, fecha_inicio_inscripcion, fecha_cierre_inscripcion, es_periodo_activo) "
            f"VALUES ({p[0]}, {sql_str(p[1])}, {p[2]}, {p[3]}, {sql_str(p[4])}, {sql_str(p[5])}, {'TRUE' if p[6] else 'FALSE'});"
        )

    lineas += ["", "-- 2. dim_programa"]
    for pr in PROGRAMAS:
        lineas.append(
            "INSERT INTO dw.dim_programa "
            "(id_programa, codigo_snies, nombre_programa, facultad, nivel_formacion, creditos_totales, duracion_semestres, acreditado_alta_calidad) "
            f"VALUES ({pr[0]}, {sql_str(pr[1])}, {sql_str(pr[2])}, {sql_str(pr[3])}, {sql_str(pr[4])}, "
            f"{pr[5]}, {pr[6]}, {'TRUE' if pr[7] else 'FALSE'});"
        )

    lineas += ["", "-- 3. dim_sede"]
    for s in SEDES:
        lineas.append(
            "INSERT INTO dw.dim_sede (id_sede, codigo_sede, nombre_sede, ciudad, departamento, direccion) "
            f"VALUES ({s[0]}, {sql_str(s[1])}, {sql_str(s[2])}, {sql_str(s[3])}, {sql_str(s[4])}, {sql_str(s[5])});"
        )

    lineas += ["", "-- 4. dim_modalidad"]
    for m in MODALIDADES:
        lineas.append(
            "INSERT INTO dw.dim_modalidad (id_modalidad, modalidad, jornada) "
            f"VALUES ({m[0]}, {sql_str(m[1])}, {sql_str(m[2])});"
        )

    lineas += ["", "-- 5. dim_beca_beneficio"]
    for b in BECAS:
        lineas.append(
            "INSERT INTO dw.dim_beca_beneficio "
            "(id_beca, codigo_beca, nombre_beca, porcentaje_descuento, promedio_minimo_requerido, aplica_nivel) "
            f"VALUES ({b[0]}, {sql_str(b[1])}, {sql_str(b[2])}, {b[3]:.2f}, {b[4]:.2f}, {sql_str(b[5])});"
        )

    lineas += ["", "-- 6. fact_admision_matricula"]
    total_hechos = 0
    becas_por_id = {b[0]: b for b in BECAS}

    for id_periodo, _cod, anio, _sem, _fi, _fc, es_activo in PERIODOS:
        factor_ipc = 1.0 + 0.055 * (anio - 2025)
        for pr in PROGRAMAS:
            id_prog, _snies, _nom, facultad, nivel, _cred, _dur, _acred, mat_2025, icfes_base, emp_base = pr
            for id_sede, id_mod in OFERTA_BASE[id_prog]:
                # Ajuste regional suave (Virtual y Popayán/Pasto ligeramente más económicos que Bogotá)
                factor_sede = {1: 1.00, 2: 0.94, 3: 0.94, 4: 1.06, 5: 0.86}[id_sede]
                valor_base = round((mat_2025 * factor_ipc * factor_sede) / 50_000) * 50_000

                # Cohorte base (PLENA) + becas aplicables al programa
                becas_aplicables = [1, 2, 5]
                if nivel == "Pregrado":
                    becas_aplicables.append(3)
                if facultad == "Ingeniería y Tecnología":
                    becas_aplicables.append(4)

                for id_beca in becas_aplicables:
                    descuento = becas_por_id[id_beca][3]
                    valor_neto = round((valor_base * (1.0 - descuento / 100.0)) / 10_000) * 10_000

                    if id_beca == 1:
                        cupos = rng.randint(45, 95) if nivel == "Pregrado" else rng.randint(25, 45)
                    else:
                        cupos = rng.randint(5, 16)

                    if es_activo:
                        # Periodo 2027-1 en curso: todavía hay cupos disponibles
                        inscritos = int(cupos * rng.uniform(0.95, 1.45))
                        admitidos = min(cupos, int(inscritos * rng.uniform(0.65, 0.85)))
                        matriculados = min(admitidos, max(1, int(cupos * rng.uniform(0.55, 0.82))))
                        disponibles = max(0, cupos - matriculados)
                    else:
                        # Periodos cerrados (2025-1 a 2026-2)
                        inscritos = int(cupos * rng.uniform(1.15, 1.85))
                        admitidos = min(cupos, int(inscritos * rng.uniform(0.70, 0.90)))
                        matriculados = min(admitidos, int(admitidos * rng.uniform(0.84, 0.98)))
                        disponibles = 0

                    icfes = round(min(450.0, icfes_base + rng.uniform(-6.0, 10.0) + (12.0 if id_beca == 2 else 0.0)), 1)
                    empleab = round(min(99.0, max(78.0, emp_base + rng.uniform(-1.8, 1.8))), 1)

                    lineas.append(
                        "INSERT INTO dw.fact_admision_matricula "
                        "(id_periodo, id_programa, id_sede, id_modalidad, id_beca, "
                        "cupos_ofertados, total_inscritos, total_admitidos, total_matriculados, cupos_disponibles, "
                        "valor_semestre_base_cop, valor_semestre_neto_cop, puntaje_corte_icfes, tasa_empleabilidad_pct) "
                        f"VALUES ({id_periodo}, {id_prog}, {id_sede}, {id_mod}, {id_beca}, "
                        f"{cupos}, {inscritos}, {admitidos}, {matriculados}, {disponibles}, "
                        f"{valor_base:.2f}, {valor_neto:.2f}, {icfes:.2f}, {empleab:.2f});"
                    )
                    total_hechos += 1

    lineas += ["", "COMMIT;", ""]
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text("\n".join(lineas), encoding="utf-8")

    return {
        "dim_tiempo_periodo": len(PERIODOS),
        "dim_programa": len(PROGRAMAS),
        "dim_sede": len(SEDES),
        "dim_modalidad": len(MODALIDADES),
        "dim_beca_beneficio": len(BECAS),
        "fact_admision_matricula": total_hechos,
    }


if __name__ == "__main__":
    conteos = generar_sql()
    print(f"Archivo SQL sintético generado en: {RUTA_SALIDA}")
    for tabla, cantidad in conteos.items():
        print(f"  - dw.{tabla:26s}: {cantidad:4d} filas")
