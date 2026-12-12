-- ============================================================================
-- UniBot Data Warehouse — Modelo Estrella (Esquema dw)
-- Compatible con PostgreSQL 15–18 local, Supabase y Neon (sin CREATE DATABASE).
-- Grano de la tabla de hechos:
--   Periodo Académico x Programa x Sede x Modalidad x Beca/Beneficio
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS dw;

DROP VIEW IF EXISTS dw.vw_oferta_academica;
DROP TABLE IF EXISTS dw.fact_admision_matricula CASCADE;
DROP TABLE IF EXISTS dw.dim_beca_beneficio CASCADE;
DROP TABLE IF EXISTS dw.dim_modalidad CASCADE;
DROP TABLE IF EXISTS dw.dim_sede CASCADE;
DROP TABLE IF EXISTS dw.dim_programa CASCADE;
DROP TABLE IF EXISTS dw.dim_tiempo_periodo CASCADE;

-- 1. Dimensión Tiempo / Periodo Académico
CREATE TABLE dw.dim_tiempo_periodo (
    id_periodo               INT PRIMARY KEY,
    codigo_periodo           VARCHAR(10) UNIQUE NOT NULL,
    anio                     INT NOT NULL,
    semestre                 INT NOT NULL CHECK (semestre IN (1, 2)),
    fecha_inicio_inscripcion DATE NOT NULL,
    fecha_cierre_inscripcion DATE NOT NULL,
    es_periodo_activo        BOOLEAN NOT NULL DEFAULT FALSE
);

-- 2. Dimensión Programa Académico
CREATE TABLE dw.dim_programa (
    id_programa              INT PRIMARY KEY,
    codigo_snies             VARCHAR(15) UNIQUE NOT NULL,
    nombre_programa          VARCHAR(120) NOT NULL,
    facultad                 VARCHAR(80) NOT NULL,
    nivel_formacion          VARCHAR(30) NOT NULL,
    creditos_totales         INT NOT NULL CHECK (creditos_totales > 0),
    duracion_semestres       INT NOT NULL CHECK (duracion_semestres > 0),
    acreditado_alta_calidad  BOOLEAN NOT NULL DEFAULT FALSE
);

-- 3. Dimensión Sede / Campus
CREATE TABLE dw.dim_sede (
    id_sede                  INT PRIMARY KEY,
    codigo_sede              VARCHAR(15) UNIQUE NOT NULL,
    nombre_sede              VARCHAR(80) NOT NULL,
    ciudad                   VARCHAR(50) NOT NULL,
    departamento             VARCHAR(50) NOT NULL,
    direccion                VARCHAR(140) NOT NULL
);

-- 4. Dimensión Modalidad y Jornada
CREATE TABLE dw.dim_modalidad (
    id_modalidad             INT PRIMARY KEY,
    modalidad                VARCHAR(30) NOT NULL,
    jornada                  VARCHAR(30) NOT NULL
);

-- 5. Dimensión Beca / Beneficio Financiero
CREATE TABLE dw.dim_beca_beneficio (
    id_beca                  INT PRIMARY KEY,
    codigo_beca              VARCHAR(20) UNIQUE NOT NULL,
    nombre_beca              VARCHAR(90) NOT NULL,
    porcentaje_descuento     NUMERIC(5,2) NOT NULL CHECK (porcentaje_descuento BETWEEN 0 AND 100),
    promedio_minimo_requerido NUMERIC(3,2) NOT NULL CHECK (promedio_minimo_requerido BETWEEN 0 AND 5),
    aplica_nivel             VARCHAR(40) NOT NULL
);

-- 6. Tabla de Hechos Central: Admisión y Matrícula
CREATE TABLE dw.fact_admision_matricula (
    id_hecho                 SERIAL PRIMARY KEY,
    id_periodo               INT NOT NULL REFERENCES dw.dim_tiempo_periodo(id_periodo),
    id_programa              INT NOT NULL REFERENCES dw.dim_programa(id_programa),
    id_sede                  INT NOT NULL REFERENCES dw.dim_sede(id_sede),
    id_modalidad             INT NOT NULL REFERENCES dw.dim_modalidad(id_modalidad),
    id_beca                  INT NOT NULL REFERENCES dw.dim_beca_beneficio(id_beca),
    cupos_ofertados          INT NOT NULL CHECK (cupos_ofertados >= 0),
    total_inscritos          INT NOT NULL CHECK (total_inscritos >= 0),
    total_admitidos          INT NOT NULL CHECK (total_admitidos >= 0),
    total_matriculados       INT NOT NULL CHECK (total_matriculados >= 0),
    cupos_disponibles        INT NOT NULL CHECK (cupos_disponibles >= 0),
    valor_semestre_base_cop  NUMERIC(12,2) NOT NULL CHECK (valor_semestre_base_cop >= 0),
    valor_semestre_neto_cop  NUMERIC(12,2) NOT NULL CHECK (valor_semestre_neto_cop >= 0),
    puntaje_corte_icfes      NUMERIC(5,2) NOT NULL CHECK (puntaje_corte_icfes >= 0),
    tasa_empleabilidad_pct   NUMERIC(5,2) NOT NULL CHECK (tasa_empleabilidad_pct BETWEEN 0 AND 100),
    UNIQUE (id_periodo, id_programa, id_sede, id_modalidad, id_beca)
);

-- Índices para acelerar consultas OLAP y filtros multidimensionales
CREATE INDEX idx_fact_periodo    ON dw.fact_admision_matricula (id_periodo);
CREATE INDEX idx_fact_programa   ON dw.fact_admision_matricula (id_programa);
CREATE INDEX idx_fact_sede       ON dw.fact_admision_matricula (id_sede);
CREATE INDEX idx_fact_modalidad  ON dw.fact_admision_matricula (id_modalidad);
CREATE INDEX idx_fact_beca       ON dw.fact_admision_matricula (id_beca);
CREATE INDEX idx_prog_facultad   ON dw.dim_programa (facultad);
CREATE INDEX idx_prog_nivel      ON dw.dim_programa (nivel_formacion);
CREATE INDEX idx_sede_ciudad     ON dw.dim_sede (ciudad);

-- Vista analítica desnormalizada para consulta rápida en pgAdmin / Supabase
CREATE OR REPLACE VIEW dw.vw_oferta_academica AS
SELECT
    p.codigo_periodo,
    p.anio,
    p.semestre,
    p.es_periodo_activo,
    pr.codigo_snies,
    pr.nombre_programa,
    pr.facultad,
    pr.nivel_formacion,
    pr.creditos_totales,
    pr.duracion_semestres,
    pr.acreditado_alta_calidad,
    s.nombre_sede,
    s.ciudad,
    s.departamento,
    m.modalidad,
    m.jornada,
    b.codigo_beca,
    b.nombre_beca,
    b.porcentaje_descuento,
    b.promedio_minimo_requerido,
    f.cupos_ofertados,
    f.total_inscritos,
    f.total_admitidos,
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
JOIN dw.dim_beca_beneficio b  ON f.id_beca = b.id_beca;
