# 2. Modelo de Datos en PostgreSQL (`dw` y `public.conversaciones`)

La base de datos `unibot_dw` separa claramente dos esquemas según el propósito de los datos:

1. **Esquema `dw` (Data Warehouse — Modelo Estrella):** datos estructurados de oferta académica, matrículas, becas, sedes y métricas históricas (`730` hechos).
2. **Esquema `public` (`conversaciones`):** bitácora transaccional de cada pregunta hecha al bot (respondida o rechazada) para auditoría SQL.

---

## 2.1 Diagrama Entidad-Relación del Modelo Estrella (`dw.*`)

![Diagrama Entidad-Relación del Modelo Estrella](imagenes/04_modelo_estrella_erd.png)

<details>
<summary>Ver código fuente Mermaid</summary>

```mermaid
erDiagram
    DIM_TIEMPO_PERIODO ||--o{ FACT_ADMISION_MATRICULA : "id_periodo"
    DIM_PROGRAMA ||--o{ FACT_ADMISION_MATRICULA : "id_programa"
    DIM_SEDE ||--o{ FACT_ADMISION_MATRICULA : "id_sede"
    DIM_MODALIDAD ||--o{ FACT_ADMISION_MATRICULA : "id_modalidad"
    DIM_BECA_BENEFICIO ||--o{ FACT_ADMISION_MATRICULA : "id_beca"

    FACT_ADMISION_MATRICULA {
        int id_hecho PK
        int id_periodo FK
        int id_programa FK
        int id_sede FK
        int id_modalidad FK
        int id_beca FK
        int cupos_ofertados
        int total_inscritos
        int total_admitidos
        int total_matriculados
        int cupos_disponibles
        numeric valor_semestre_base_cop
        numeric valor_semestre_neto_cop
        numeric puntaje_corte_icfes
        numeric tasa_empleabilidad_pct
    }

    DIM_TIEMPO_PERIODO {
        int id_periodo PK
        varchar codigo_periodo
        int anio
        int semestre
        date fecha_inicio_inscripcion
        date fecha_cierre_inscripcion
        boolean es_periodo_activo
    }

    DIM_PROGRAMA {
        int id_programa PK
        varchar codigo_snies
        varchar nombre_programa
        varchar facultad
        varchar nivel_formacion
        int creditos_totales
        int duracion_semestres
        boolean acreditado_alta_calidad
    }

    DIM_SEDE {
        int id_sede PK
        varchar codigo_sede
        varchar nombre_sede
        varchar ciudad
        varchar departamento
        varchar direccion
    }

    DIM_MODALIDAD {
        int id_modalidad PK
        varchar modalidad
        varchar jornada
    }

    DIM_BECA_BENEFICIO {
        int id_beca PK
        varchar codigo_beca
        varchar nombre_beca
        numeric porcentaje_descuento
        numeric promedio_minimo_requerido
        varchar aplica_nivel
    }
```

</details>

- **Grano de `dw.fact_admision_matricula`:** `Periodo Académico × Programa × Sede × Modalidad × Beca/Beneficio`.
- **Vista analítica:** `dw.vw_oferta_academica` une las 6 tablas para consultas rápidas en pgAdmin, Supabase o `psql`.

---

## 2.2 Tabla de Auditoría (`public.conversaciones`) y Consultas SQL

![Flujo de Auditoría SQL en public.conversaciones](imagenes/05_auditoria_conversaciones.png)

<details>
<summary>Ver código fuente Mermaid</summary>

```mermaid
flowchart LR
    BOT["bot_telegram.py / simular_conversaciones.py"] -->|"guardar_conversacion()"| CONV[("public.conversaciones\n- id\n- fecha_hora (TIMESTAMPTZ)\n- codigo_persona (SHA-256 usr_...)\n- pregunta / respuesta\n- documento_citado (NULL si rechazó)\n- distancia (coseno ChromaDB)\n- respondida (BOOLEAN)\n- segundos_tardados")]
    CONV -->|"sql/02_consultas.sql\nconsultar_conversaciones.py"| Q1["1. Documentos más citados"]
    CONV -->|"sql/02_consultas.sql\nconsultar_conversaciones.py"| Q2["2. % sin respuesta por día (America/Bogota)"]
    CONV -->|"sql/02_consultas.sql\nconsultar_conversaciones.py"| Q3["3. Listado de preguntas sin respuesta"]
```

</details>

---

## 2.3 Seguridad de Roles y Permisos en PostgreSQL

- **Rol operativo (`unibot_lector`):**
  - En el esquema **`dw`**: tiene **únicamente `SELECT`** (protegido por `datos/03_rol_solo_lectura.sql` + `SET TRANSACTION READ ONLY` y `statement_timeout = 3000ms` en `rag/consultas_dw.py` + `validar_sql_solo_lectura` en `rag/seguridad.py`).
  - En **`public.conversaciones`**: tiene **`INSERT` y `SELECT`** (y uso de la secuencia `conversaciones_id_seq`) para registrar chats desde Telegram y consultar las métricas.
- **Conexión administrativa (`DATABASE_URL_ADMIN`):** solo se usa en `cargar_dw.py` para crear tablas/datos iniciales y en `limpiar_conversaciones_demo.py --aplicar` para borrar el lote simulado `demo_usr_...`.
