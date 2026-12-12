"""Consultor analítico sobre el Data Warehouse en PostgreSQL (esquema estrella dw).

Combina:
  - Extracción determinística de filtros dimensionales (periodo, sede, programa,
    facultad, nivel, modalidad, beca, presupuesto máximo).
  - Consultas SQL 100% parametrizadas (%s) validadas por `validar_sql_solo_lectura`.
  - Sesiones estrictas de SOLO LECTURA con `statement_timeout` (3s) y
    `prepare_threshold=None` para compatibilidad con Supabase Pooler, Neon y local.
  - Generación automática de gráficas PNG (en memoria) cuando la consulta compara
    2 o más programas, becas, sedes, facultades o periodos.

Prueba:  python -m rag.consultas_dw "¿Cuánto cuesta Ingeniería de Datos en Cali?"
"""
import re
import sys
import unicodedata

import psycopg

from config import DATABASE_URL, SQL_TIMEOUT_MS
from rag.graficas import (
    generar_grafica_becas,
    generar_grafica_precios,
    generar_grafica_resumen,
)
from rag.seguridad import obtener_logger, redactar_secretos, validar_sql_solo_lectura

logger = obtener_logger("consultas_dw")

FUENTE_AMIGABLE_BD = "Sistema de Admisiones y Tarifas"

PALABRAS_DW = {
    "precio", "precios", "cuesta", "cuestan", "vale", "valen", "valor", "costo", "costos",
    "semestre", "matricula", "arancel", "presupuesto", "barato", "economico", "economica",
    "cupo", "cupos", "disponible", "disponibles", "inscritos", "admitidos", "matriculados",
    "estadistica", "estadisticas", "total", "totales", "promedio", "resumen", "comparar",
    "compara", "grafica", "grafico", "cuadro", "cuantos", "cuantas", "cuanto", "oferta",
    "programa", "programas", "carrera", "carreras", "pregrado", "posgrado", "posgrados",
    "maestria", "maestrias", "especializacion", "especializaciones", "facultad", "facultades",
    "sede", "sedes", "campus", "ciudad", "cali", "popayan", "pasto", "bogota", "virtual",
    "virtuales", "hibrida", "presencial", "nocturna", "diurna", "icfes", "puntaje",
    "empleabilidad", "creditos", "snies", "beca", "becas", "descuento", "descuentos",
    "beneficio", "excelencia", "liderazgo", "stem", "cuota", "cuotas", "simula", "simular",
}

PALABRAS_VISUAL = {
    "grafica", "grafico", "imagen", "visual", "compara", "comparar", "comparativa",
    "resumen", "presupuesto", "opciones", "cuales", "que", "becas", "posgrados",
    "pregrados", "maestrias", "especializaciones", "sedes", "facultades", "historico",
}

CIUDADES_MAP = {
    "cali": "Cali",
    "popayan": "Popayán",
    "pasto": "Pasto",
    "bogota": "Bogotá",
    "virtual": "Virtual",
}

FACULTADES_MAP = {
    "ingenieria": "Ingeniería y Tecnología",
    "tecnologia": "Ingeniería y Tecnología",
    "economicas": "Ciencias Económicas y Administrativas",
    "administrativas": "Ciencias Económicas y Administrativas",
    "salud": "Ciencias de la Salud",
    "humanidades": "Humanidades y Ciencias Sociales",
    "sociales": "Humanidades y Ciencias Sociales",
}

PROGRAMA_CLAVES = [
    ("ciencia de datos", "Ciencia de Datos"),
    ("datos", "Datos"),
    ("inteligencia artificial", "Datos"),
    ("sistemas", "Sistemas"),
    ("industrial", "Industrial"),
    ("administracion", "Administración"),
    ("contaduria", "Contaduría"),
    ("medicina", "Medicina"),
    ("enfermeria", "Enfermería"),
    ("psicologia", "Psicología"),
    ("derecho", "Derecho"),
    ("analitica", "Analítica"),
    ("ciberseguridad", "Ciberseguridad"),
]

BECAS_MAP = {
    "excelencia": "BECA_EXCELENCIA",
    "liderazgo": "BECA_LIDERAZGO",
    "stem": "BECA_STEM",
    "egresado": "CONVENIO_EGRESADO",
    "egresados": "CONVENIO_EGRESADO",
    "familiar": "CONVENIO_EGRESADO",
}


def sin_tildes(texto: str) -> str:
    separado = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in separado if not unicodedata.combining(c))


def formato_cop(valor) -> str:
    return "$" + f"{float(valor):,.0f}".replace(",", ".")


def ejecutar_sql_seguro(sql: str, params: tuple = ()) -> list[dict]:
    """Valida el SQL y lo ejecuta en una transacción estricta READ ONLY con timeout."""
    if not DATABASE_URL:
        return []

    sql_validado = validar_sql_solo_lectura(sql)
    try:
        with psycopg.connect(
            DATABASE_URL,
            connect_timeout=4,
            prepare_threshold=None,
        ) as conn:
            conn.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
            with conn.cursor() as cur:
                cur.execute(f"SET LOCAL statement_timeout = {int(SQL_TIMEOUT_MS)}")
                cur.execute(sql_validado, params)
                columnas = [desc.name for desc in (cur.description or [])]
                return [dict(zip(columnas, fila)) for fila in cur.fetchall()]
    except psycopg.Error as error:
        logger.warning(
            "Error al consultar PostgreSQL (%s): %s",
            redactar_secretos(DATABASE_URL),
            redactar_secretos(str(error)),
        )
        return []


def _extraer_presupuesto_max(texto_norm: str) -> float | None:
    m_mill = re.search(
        r"(?:menos de|hasta|maximo|bajo|menor a|inferiores? a)\s*\$?\s*(\d+(?:[.,]\d+)?)\s*millon",
        texto_norm,
    )
    if m_mill:
        return float(m_mill.group(1).replace(",", ".")) * 1_000_000

    m_cop = re.search(
        r"(?:menos de|hasta|maximo|menor a|inferiores? a)\s*\$?\s*(\d{1,2}(?:[.,]\d{3}){2}|\d{7,8})",
        texto_norm,
    )
    if m_cop:
        return float(m_cop.group(1).replace(".", "").replace(",", ""))
    return None


def _extraer_filtros(pregunta: str) -> dict:
    norm = sin_tildes(pregunta)
    palabras = set(re.findall(r"[a-z0-9]+", norm))

    m_periodo = re.search(r"\b(202[5-9]-[12])\b", norm)
    periodo = m_periodo.group(1) if m_periodo else None
    es_historico = bool(
        {"historico", "historica", "evolucion", "comparativo", "periodos", "semestres", "anos"} & palabras
    )

    ciudades = [valor for clave, valor in CIUDADES_MAP.items() if clave in palabras]
    facultades = list({valor for clave, valor in FACULTADES_MAP.items() if clave in palabras})

    niveles = []
    if "pregrado" in palabras or "pregrados" in palabras:
        niveles.append("Pregrado")
    if "especializacion" in palabras or "especializaciones" in palabras:
        niveles.append("Especialización")
    if "maestria" in palabras or "maestrias" in palabras:
        niveles.append("Maestría")
    if "posgrado" in palabras or "posgrados" in palabras:
        niveles.extend(["Especialización", "Maestría"])
    niveles = list(dict.fromkeys(niveles))

    modalidades = []
    if "presencial" in palabras or "presenciales" in palabras:
        modalidades.append("Presencial")
    if "virtual" in palabras or "virtuales" in palabras:
        modalidades.append("Virtual")
    if "hibrida" in palabras or "hibridas" in palabras:
        modalidades.append("Híbrida")

    jornadas = []
    if "diurna" in palabras:
        jornadas.append("Diurna")
    if "nocturna" in palabras:
        jornadas.append("Nocturna")
    if "fin de semana" in norm or "fines de semana" in norm:
        jornadas.append("Fin de semana")

    programas = []
    for clave, valor in PROGRAMA_CLAVES:
        if re.search(rf"\b{re.escape(clave)}\b", norm) and valor not in programas:
            programas.append(valor)

    becas = list({cod for clave, cod in BECAS_MAP.items() if clave in palabras})
    pide_becas = bool({"beca", "becas", "descuento", "descuentos", "beneficio"} & palabras) or bool(becas)
    presupuesto_max = _extraer_presupuesto_max(norm)

    agrupacion = None
    if re.search(r"\bpor\s+facultad", norm) or (
        {"resumen", "total", "totales", "estadisticas", "promedio", "matriculados"} & palabras
        and "facultad" in norm
    ):
        agrupacion = "facultad"
    elif re.search(r"\bpor\s+(sede|ciudad|campus)", norm):
        agrupacion = "sede"
    elif re.search(r"\bpor\s+(periodo|semestre|ano)", norm) or es_historico:
        agrupacion = "periodo"
    elif re.search(r"\bpor\s+modalidad", norm):
        agrupacion = "modalidad"
    elif re.search(r"\bpor\s+beca", norm):
        agrupacion = "beca"

    return {
        "palabras": palabras,
        "periodo": periodo,
        "es_historico": es_historico,
        "ciudades": ciudades,
        "facultades": facultades,
        "niveles": niveles,
        "modalidades": modalidades,
        "jornadas": jornadas,
        "programas": programas,
        "becas": becas,
        "pide_becas": pide_becas,
        "presupuesto_max": presupuesto_max,
        "agrupacion": agrupacion,
    }


def _consultar_olap_agregado(filtros: dict) -> tuple[str, list[dict], str, str]:
    grupo = filtros["agrupacion"]
    mapa_col = {
        "facultad": ("pr.facultad", "Facultad"),
        "sede": ("s.ciudad || ' (' || s.nombre_sede || ')'", "Sede"),
        "periodo": ("p.codigo_periodo", "Periodo"),
        "modalidad": ("m.modalidad || ' - ' || m.jornada", "Modalidad"),
        "beca": ("b.nombre_beca", "Beca"),
    }
    col_sql, etiqueta = mapa_col[grupo]

    condiciones = []
    params: list = []
    if filtros["periodo"]:
        condiciones.append("p.codigo_periodo = %s")
        params.append(filtros["periodo"])
    elif grupo != "periodo":
        condiciones.append("p.es_periodo_activo = TRUE")

    if filtros["ciudades"] and grupo != "sede":
        condiciones.append("s.ciudad = ANY(%s)")
        params.append(filtros["ciudades"])
    if filtros["niveles"]:
        condiciones.append("pr.nivel_formacion = ANY(%s)")
        params.append(filtros["niveles"])

    where_sql = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    orden = "p.codigo_periodo ASC" if grupo == "periodo" else "total_matriculados DESC"

    sql = f"""
        SELECT
            {col_sql} AS dimension,
            COUNT(DISTINCT pr.id_programa) AS programas,
            SUM(f.cupos_ofertados)         AS cupos_ofertados,
            SUM(f.total_inscritos)         AS total_inscritos,
            SUM(f.total_admitidos)         AS total_admitidos,
            SUM(f.total_matriculados)      AS total_matriculados,
            SUM(f.cupos_disponibles)       AS cupos_disponibles,
            ROUND(AVG(f.valor_semestre_neto_cop), 0) AS valor_promedio_cop,
            ROUND(AVG(f.puntaje_corte_icfes), 1)     AS icfes_promedio,
            ROUND(AVG(f.tasa_empleabilidad_pct), 1)  AS empleabilidad_prom
        FROM dw.fact_admision_matricula f
        JOIN dw.dim_tiempo_periodo p  ON f.id_periodo = p.id_periodo
        JOIN dw.dim_programa       pr ON f.id_programa = pr.id_programa
        JOIN dw.dim_sede           s  ON f.id_sede = s.id_sede
        JOIN dw.dim_modalidad      m  ON f.id_modalidad = m.id_modalidad
        JOIN dw.dim_beca_beneficio b  ON f.id_beca = b.id_beca
        {where_sql}
        GROUP BY {col_sql}
        ORDER BY {orden}
        LIMIT 15
    """
    filas = ejecutar_sql_seguro(sql, tuple(params))
    if not filas:
        return "", [], etiqueta, ""

    periodo_txt = filtros["periodo"] or ("2025-1 a 2027-1" if grupo == "periodo" else "2027-1")
    lineas = [f"RESUMEN ESTADÍSTICO DE ADMISIONES POR {etiqueta.upper()} ({periodo_txt}):"]
    for r in filas:
        lineas.append(
            f"- {r['dimension']}: {r['programas']} programas | "
            f"Inscritos: {r['total_inscritos']} | Admitidos: {r['total_admitidos']} | "
            f"Matriculados: {r['total_matriculados']} | Cupos disponibles: {r['cupos_disponibles']} | "
            f"Matrícula neta prom.: {formato_cop(r['valor_promedio_cop'])} | "
            f"ICFES corte prom.: {r['icfes_promedio']} | Empleabilidad: {r['empleabilidad_prom']}%"
        )
    return "\n".join(lineas), filas, etiqueta, periodo_txt


def _consultar_becas(filtros: dict) -> tuple[str, list[dict]]:
    condiciones = ["p.es_periodo_activo = TRUE"]
    params: list = []
    if filtros["becas"]:
        condiciones.append("b.codigo_beca = ANY(%s)")
        params.append(filtros["becas"])
    else:
        condiciones.append("b.codigo_beca <> 'PLENA'")

    sql = f"""
        SELECT
            b.codigo_beca,
            b.nombre_beca,
            b.porcentaje_descuento,
            b.promedio_minimo_requerido,
            b.aplica_nivel,
            SUM(f.cupos_ofertados)    AS cupos_beca,
            SUM(f.cupos_disponibles)  AS cupos_disponibles,
            ROUND(AVG(f.valor_semestre_neto_cop), 0) AS semestre_neto_prom
        FROM dw.fact_admision_matricula f
        JOIN dw.dim_tiempo_periodo p ON f.id_periodo = p.id_periodo
        JOIN dw.dim_beca_beneficio b ON f.id_beca = b.id_beca
        WHERE {' AND '.join(condiciones)}
        GROUP BY b.codigo_beca, b.nombre_beca, b.porcentaje_descuento, b.promedio_minimo_requerido, b.aplica_nivel
        ORDER BY b.porcentaje_descuento DESC
        LIMIT 10
    """
    filas = ejecutar_sql_seguro(sql, tuple(params))
    if not filas:
        return "", []

    lineas = ["CATÁLOGO OFICIAL DE BECAS Y BENEFICIOS (Periodo 2027-1):"]
    for r in filas:
        lineas.append(
            f"- {r['nombre_beca']} ({r['codigo_beca']}): descuento del {r['porcentaje_descuento']:.0f}% | "
            f"Promedio mínimo requerido: {r['promedio_minimo_requerido']:.2f} | "
            f"Aplica a: {r['aplica_nivel']} | Cupos beca ofertados: {r['cupos_beca']} "
            f"(disponibles: {r['cupos_disponibles']}) | Valor neto prom.: {formato_cop(r['semestre_neto_prom'])}"
        )
    return "\n".join(lineas), filas


def _consultar_oferta_detallada(filtros: dict) -> tuple[str, list[dict]]:
    condiciones = []
    params: list = []

    if filtros["periodo"]:
        condiciones.append("p.codigo_periodo = %s")
        params.append(filtros["periodo"])
    else:
        condiciones.append("p.es_periodo_activo = TRUE")

    if filtros["becas"]:
        condiciones.append("b.codigo_beca = ANY(%s)")
        params.append(filtros["becas"])
    else:
        condiciones.append("b.codigo_beca = 'PLENA'")

    if filtros["ciudades"]:
        condiciones.append("s.ciudad = ANY(%s)")
        params.append(filtros["ciudades"])
    if filtros["facultades"]:
        condiciones.append("pr.facultad = ANY(%s)")
        params.append(filtros["facultades"])
    if filtros["niveles"]:
        condiciones.append("pr.nivel_formacion = ANY(%s)")
        params.append(filtros["niveles"])
    if filtros["modalidades"]:
        condiciones.append("m.modalidad = ANY(%s)")
        params.append(filtros["modalidades"])
    if filtros["jornadas"]:
        condiciones.append("m.jornada = ANY(%s)")
        params.append(filtros["jornadas"])
    if filtros["programas"]:
        sub = " OR ".join("pr.nombre_programa ILIKE %s" for _ in filtros["programas"])
        condiciones.append(f"({sub})")
        params.extend(f"%{p}%" for p in filtros["programas"])
    if filtros["presupuesto_max"] is not None:
        condiciones.append("f.valor_semestre_neto_cop <= %s")
        params.append(filtros["presupuesto_max"])

    sql = f"""
        SELECT
            p.codigo_periodo,
            pr.codigo_snies,
            pr.nombre_programa,
            pr.facultad,
            pr.nivel_formacion,
            pr.creditos_totales,
            pr.duracion_semestres,
            pr.acreditado_alta_calidad,
            s.ciudad,
            s.nombre_sede,
            m.modalidad,
            m.jornada,
            b.nombre_beca,
            b.porcentaje_descuento,
            f.cupos_ofertados,
            f.total_matriculados,
            f.cupos_disponibles,
            f.valor_semestre_base_cop,
            f.valor_semestre_neto_cop,
            f.puntaje_corte_icfes,
            f.tasa_empleabilidad_pct
        FROM dw.fact_admision_matricula f
        JOIN dw.dim_tiempo_periodo p  ON f.id_periodo = p.id_periodo
        JOIN dw.dim_programa       pr ON f.id_programa = pr.id_programa
        JOIN dw.dim_sede           s  ON f.id_sede = s.id_sede
        JOIN dw.dim_modalidad      m  ON f.id_modalidad = m.id_modalidad
        JOIN dw.dim_beca_beneficio b  ON f.id_beca = b.id_beca
        WHERE {' AND '.join(condiciones)}
        ORDER BY f.valor_semestre_neto_cop ASC, pr.nombre_programa ASC
        LIMIT 12
    """
    filas = ejecutar_sql_seguro(sql, tuple(params))
    if not filas:
        return "", []

    lineas = ["OFERTA ACADÉMICA Y TARIFAS OFICIALES:"]
    for r in filas:
        acred = "Acreditado Alta Calidad" if r["acreditado_alta_calidad"] else "Registro Calificado"
        beca_info = (
            f" | {r['nombre_beca']} (-{r['porcentaje_descuento']:.0f}%): neto {formato_cop(r['valor_semestre_neto_cop'])}"
            if float(r["porcentaje_descuento"]) > 0
            else ""
        )
        lineas.append(
            f"- {r['nombre_programa']} ({r['nivel_formacion']}, {r['codigo_snies']}, {acred}) | "
            f"Facultad: {r['facultad']} | Sede: {r['ciudad']} ({r['nombre_sede']}) | "
            f"Modalidad: {r['modalidad']} - {r['jornada']} | Periodo: {r['codigo_periodo']} | "
            f"Valor semestre base: {formato_cop(r['valor_semestre_base_cop'])}{beca_info} | "
            f"Cupos ofertados: {r['cupos_ofertados']}, matriculados: {r['total_matriculados']}, "
            f"disponibles: {r['cupos_disponibles']} | Puntaje corte ICFES: {r['puntaje_corte_icfes']} | "
            f"Empleabilidad: {r['tasa_empleabilidad_pct']}% | {r['creditos_totales']} créditos ({r['duracion_semestres']} semestres)"
        )
    return "\n".join(lineas), filas


def consultar_dw_detallado(pregunta: str) -> dict:
    """Consulta el catálogo/analítica en PostgreSQL y genera imagen PNG si es pertinente."""
    vacio = {
        "texto": "",
        "fuentes": [],
        "filas_oferta": [],
        "filas_becas": [],
        "imagen_png": None,
    }
    if not DATABASE_URL:
        return vacio

    filtros = _extraer_filtros(pregunta)
    tiene_senal_dw = bool(PALABRAS_DW & filtros["palabras"]) or bool(
        filtros["programas"] or filtros["ciudades"] or filtros["facultades"] or filtros["presupuesto_max"]
    )
    if not tiene_senal_dw:
        return vacio

    bloques: list[str] = []
    filas_olap: list[dict] = []
    filas_becas: list[dict] = []
    filas_oferta: list[dict] = []
    imagen_png: bytes | None = None

    if filtros["agrupacion"]:
        res_olap, filas_olap, etiqueta_dim, periodo_txt = _consultar_olap_agregado(filtros)
        if res_olap:
            bloques.append(res_olap)
            imagen_png = generar_grafica_resumen(filas_olap, etiqueta_dim, periodo_txt)

    if filtros["pide_becas"]:
        res_becas, filas_becas = _consultar_becas(filtros)
        if res_becas:
            bloques.append(res_becas)
            if imagen_png is None and len(filas_becas) >= 2:
                imagen_png = generar_grafica_becas(filas_becas)

    es_tramite_documental = bool(
        {"practica", "practicas", "ingles", "pasantia", "parqueadero", "biblioteca", "homologar", "homologacion", "canvas", "correo"}
        & filtros["palabras"]
    )
    pide_metricas_oferta = bool(
        {"precio", "precios", "cuesta", "cuestan", "valor", "costo", "costos", "semestre", "matricula", "cupo", "cupos", "beca", "becas", "oferta", "cuota", "cuotas"}
        & filtros["palabras"]
    )
    if es_tramite_documental and not pide_metricas_oferta and not filtros["agrupacion"] and filtros["presupuesto_max"] is None:
        return vacio

    tiene_filtro_especifico = any([
        filtros["programas"],
        filtros["ciudades"],
        filtros["facultades"],
        filtros["niveles"],
        filtros["modalidades"],
        filtros["jornadas"],
        filtros["presupuesto_max"] is not None,
    ])
    pide_catalogo_general = bool(
        {"oferta", "carrera", "carreras", "programa", "programas", "matricula", "semestre", "cupo", "cupos"}
        & filtros["palabras"]
    )
    # Evita consultas genéricas de tarifas ante preguntas documentales ("parqueadero", "derechos de grado", "práctica")
    if tiene_filtro_especifico or (pide_catalogo_general and not bloques):
        res_oferta, filas_oferta = _consultar_oferta_detallada(filtros)
        if res_oferta:
            bloques.append(res_oferta)
            es_comparativa = (
                len(filas_oferta) >= 2
                and (
                    filtros["presupuesto_max"] is not None
                    or bool(PALABRAS_VISUAL & filtros["palabras"])
                    or len(filtros["ciudades"]) != 1
                )
            )
            if imagen_png is None and es_comparativa:
                periodo_lbl = filtros["periodo"] or "2027-1"
                titulo = f"Comparativa de Matrícula Semestral ({periodo_lbl})"
                imagen_png = generar_grafica_precios(
                    filas_oferta,
                    titulo=titulo,
                    presupuesto_max=filtros["presupuesto_max"],
                )

    if not bloques:
        return vacio

    return {
        "texto": "\n\n".join(bloques),
        "fuentes": [FUENTE_AMIGABLE_BD],
        "filas_oferta": filas_oferta,
        "filas_becas": filas_becas,
        "imagen_png": imagen_png,
    }


def consultar_dw(pregunta: str) -> tuple[str, list[str]]:
    """Interfaz compatible que devuelve (contexto_texto, fuentes)."""
    res = consultar_dw_detallado(pregunta)
    return res["texto"], res["fuentes"]


if __name__ == "__main__":
    pregunta = sys.argv[1] if len(sys.argv) > 1 else "¿Cuánto cuesta Ingeniería de Datos en Cali?"
    res = consultar_dw_detallado(pregunta)
    print(f"\nPregunta: {pregunta}\n")
    print(res["texto"] or "Sin resultados en el sistema para esta pregunta.")
    print(f"\nFuentes: {res['fuentes']}")
    print(f"¿Generó gráfica PNG?: {'Sí (' + str(len(res['imagen_png'])) + ' bytes)' if res['imagen_png'] else 'No'}")
