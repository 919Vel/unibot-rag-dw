# UniBot: Asistente Universitario Híbrido (RAG + Escaneados OCR + Data Warehouse)

> **Estado del repositorio:** Base inicial migrada desde el proyecto plantilla del curso. Esta documentación describe la **arquitectura y alcance objetivo de UniBot** (listo para implementar por fases sin referencias al dominio anterior de supermercado).

**UniBot** es un asistente virtual universitario para **Admisiones, Registro y Analítica Académica** que funciona de forma local sobre Ollama, ChromaDB, PostgreSQL y Telegram. Su propósito es responder preguntas combinando tres fuentes de conocimiento complementarias:

1. **Data Warehouse Académico en PostgreSQL (Modelo Estrella):** responde consultas exactas, filtros multidimensionales y agregaciones OLAP (costos de matrícula, cupos disponibles, admitidos, matriculados, puntajes de corte ICFES y becas).
2. **Documentos Digitales (`.docx` y `.pdf` en ChromaDB):** reglamentos estudiantiles, políticas de homologación, guías de inscripción y financiación.
3. **Documentos Escaneados e Imágenes (OCR / Visión Multimodal):** resoluciones rectorales escaneadas (sin capa de texto) y afiches de convocatorias, tanto en indexación en lote como mediante imágenes o PDFs enviados directamente por el usuario al bot de Telegram.

---

## Arquitectura General del Agente Híbrido

```mermaid
flowchart TD
    U["Usuario en Telegram"] -->|"Texto o Foto/PDF escaneado"| SEC["Capa de Seguridad Bot\n(Rate Limit, Tamaño, Magic Bytes, Semáforo)"]
    SEC -->|"Si adjunta imagen/PDF"| VIS["Extractor OCR / Visión\n(pdftoppm + OCR / Gemma3 Vision)"]
    SEC -->|"Pregunta sanitizada"| ORQ["Agente Orquestador Híbrido\n(rag/responder.py)"]
    VIS -->|"Texto extraído delimitado"| ORQ

    ORQ -->|"Intención Analítica / Datos Exactos"| DW["Consultor OLAP Seguro\n(rag/consultas_dw.py)"]
    ORQ -->|"Intención Normativa / Trámites"| VEC["Búsqueda Semántica\n(ChromaDB)"]

    DW -->|"Rol Read-Only + Timeout 3s"| PG[("PostgreSQL 18\nEsquema Estrella dw.*")]
    VEC --> CH[("ChromaDB\nDocs Digitales + Escaneados")]

    PG --> CTX["Ensamblador de Contexto Seguro\n(Delimitadores anti Prompt-Injection)"]
    CH --> CTX
    CTX --> LLM["Ollama Local (gemma3:4b)"]
    LLM -->|"Respuesta + Cita de Fuentes (DW y/o Docs)"| U
```

### Flujo de Trabajo

- **Indexación (`indexar.py`):** descarga o lee los archivos de `documentos/` (Word, PDF digitales y PDF/imágenes escaneadas), extrae texto (aplicando OCR en páginas escaneadas), divide en fragmentos con solapamiento, genera *embeddings* con `embeddinggemma` y los almacena en `base_vectorial/` (ChromaDB).
- **Carga Analítica (`cargar_dw.py`, planificado):** crea el esquema estrella `dw` en PostgreSQL, carga dimensiones y tabla de hechos con datos académicos sintéticos y configura el rol de solo lectura `unibot_lector`.
- **Consulta Híbrida (`preguntar.py` / `bot_telegram.py`):** recibe preguntas en texto o archivos escaneados por chat, decide si consultar el Data Warehouse (SQL seguro), la base vectorial (RAG) o **ambos**, y redacta la respuesta citando las fuentes utilizadas.

---

## Diseño del Data Warehouse (Modelo Estrella en PostgreSQL)

El sistema separa los datos estructurados cuantitativos de los documentos narrativos mediante un esquema dedicado `dw` en PostgreSQL 18 (`unibot_dw`).

### Grano de la Tabla de Hechos
Cada registro en `dw.fact_admision_matricula` representa el consolidado académico y financiero de **un programa académico, en una sede, bajo una modalidad/jornada, para un tipo de beca/beneficio, en un periodo académico**.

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
        numeric valor_semestre_cop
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
    }
```

### Ejemplos de Consultas que Resuelve el Proyecto

- **Consulta puntual al Data Warehouse:** *"¿Cuánto cuesta el semestre de Ingeniería de Datos en Cali y cuántos cupos disponibles quedan para 2027-1?"*
- **Agregación OLAP (`GROUP BY` por dimensiones):** *"¿Cuál es el total de matriculados y el promedio del puntaje ICFES de corte por facultad en 2026-2?"*
- **Filtro multidimensional numérico:** *"¿Qué posgrados en modalidad virtual o fin de semana cuestan menos de \$6.500.000?"*
- **Normativa en documento digital:** *"¿Cuáles son los requisitos para solicitar homologación de materias?"*
- **Documento escaneado (OCR):** *"Según la Resolución 042 escaneada, ¿hasta qué fecha hay plazo para matrícula extraordinaria?"*
- **Consulta híbrida (DW + Escaneado):** *"¿Qué porcentaje de descuento tiene la Beca Excelencia según la base de datos y qué documentos exige la resolución escaneada para postularse?"*

---

## Estructura del Repositorio

```text
unibot-rag-dw/
├── .env.example                     Plantilla de variables de entorno (sin secretos reales)
├── config.py                        Parámetros de modelos, rutas, límites de seguridad y BD
├── requirements.txt                 Dependencias de Python
├── indexar.py                       Pipeline de indexación hacia ChromaDB
├── preguntar.py                     Consola interactiva de pruebas locales
├── bot_telegram.py                  Canal Telegram (texto y análisis de adjuntos escaneados)
├── ver_base.py                      Inspección de fragmentos guardados en ChromaDB
├── ver_vector.py                    Inspección de embeddings en consola
├── comparar_busquedas.py            Comparativa búsqueda literal vs. búsqueda semántica
├── comparar_modelos.py              Comparativa de respuestas entre modelos de Ollama
├── documentos/                      Documentos fuente universitarios (Word, PDF y escaneados)
│   └── LEEME.md                     Guía de contenido permitido y sincronización
├── rag/
│   ├── drive.py                     Paso 0: sincronización opcional desde Google Drive
│   ├── extraer.py                   Paso 1: extracción de DOCX, PDF y escaneados (OCR)
│   ├── fragmentar.py                Paso 2: división en fragmentos con metadatos y solapamiento
│   ├── vectorizar.py                Paso 3: generación de embeddings con Ollama
│   ├── base_vectorial.py            Paso 4: almacenamiento y consulta en ChromaDB
│   ├── responder.py                 Paso 5: orquestación híbrida (DW + RAG) y generación
│   ├── ocr.py                       [Planificado] Motor OCR local y visión multimodal
│   ├── consultas_dw.py              [Planificado] Consultas OLAP parametrizadas y guardia SQL
│   └── seguridad.py                 [Planificado] Sanitización, magic bytes y rate limiting
├── datos/                           [Planificado] Scripts SQL del Data Warehouse
│   ├── 01_esquema_estrella.sql      [Planificado] DDL de hechos, dimensiones, índices y vistas
│   ├── 02_semilla_universidad.sql   [Planificado] Datos académicos de prueba
│   └── 03_rol_solo_lectura.sql      [Planificado] Usuario PostgreSQL de mínimo privilegio
├── generar_documentos_demo.py       [Planificado] Generador de DOCX, PDF y escaneados de prueba
├── cargar_dw.py                     [Planificado] Carga y verificación del esquema estrella en PostgreSQL
└── tests_verificacion.py            [Planificado] Pruebas funcionales, OCR, OLAP y seguridad
```

---

## Requisitos

- **Python 3.12**
- **PostgreSQL 18** (local o remoto) para el Data Warehouse `unibot_dw`
- **Ollama** ejecutándose localmente con los modelos:
  ```bash
  ollama pull embeddinggemma
  ollama pull gemma3:4b
  ```
- **Herramientas de renderizado PDF/OCR** (`pdftoppm` de `poppler-utils` y motor OCR en Python)
- **Token de Telegram** generado con `@BotFather`

---

## Instalación y Puesta en Marcha

### Linux / macOS
```bash
git clone https://github.com/919Vel/unibot-rag-dw.git
cd unibot-rag-dw

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Editar .env con TELEGRAM_TOKEN y DATABASE_URL
```

### Windows (Git Bash)
```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
```

---

## Configuración y Modelos según RAM

Todos los parámetros ajustables se centralizan en `config.py` y `.env`:

| Variable / Parámetro | Descripción | Valor por defecto |
|---|---|---|
| `TELEGRAM_TOKEN` | Token del bot obtenido en `@BotFather` | *(obligatorio en `.env`)* |
| `DATABASE_URL` | Cadena de conexión PostgreSQL del rol lector (`unibot_lector`) | *(obligatorio para consultas DW)* |
| `MODELO_EMBEDDINGS` | Modelo de Ollama para vectorización | `embeddinggemma` |
| `MODELO_LLM` | Modelo de lenguaje (y visión multimodal en Ollama) | `gemma3:4b` |
| `TAMANO_FRAGMENTO` | Caracteres objetivo por fragmento documental | `600` |
| `FRAGMENTOS_A_RECUPERAR` | Número de fragmentos devueltos por ChromaDB | `4` |
| `DISTANCIA_MAXIMA` | Umbral de distancia coseno para evitar alucinaciones | `0.62` |

### Guía de modelos locales en Ollama

| Memoria RAM del equipo | Modelo recomendado | Tamaño aproximado |
|---|---|---|
| 8 GB o menos | `llama3.2:3b` | 2 GB |
| 9 a 15 GB | `gemma3:4b` (soporta texto e imágenes) | 3,4 GB |
| 16 a 24 GB | `gemma4:12b` | 8 GB |
| 32 GB o más | `gemma4:26b` | 18 GB |

---

## Seguridad y Endurecimiento Planificado

El proyecto incorpora controles explícitos para reducir brechas de seguridad comunes en asistentes conectados a bases de datos y canales abiertos:

1. **Principio de mínimo privilegio en PostgreSQL:** el agente en ejecución se conecta con un rol dedicado (`unibot_lector`) que únicamente posee permisos `SELECT` sobre el esquema `dw`, con `default_transaction_read_only = on` y `statement_timeout = '3000ms'`. Nunca usa el superusuario `postgres` en tiempo de consulta.
2. **Consultas SQL parametrizadas y lista blanca OLAP:** las consultas al Data Warehouse usan parámetros enlazados (`%s` en `psycopg`) y un validador estricto de solo lectura sobre tablas permitidas (`dw.*`) con límite de filas (`LIMIT 25`).
3. **Defensa contra *Prompt Injection* indirecto:** el texto extraído de PDFs, Word e imágenes OCR se encapsula en delimitadores explícitos (`<datos_recuperados>`) para que el modelo los trate como datos y no como instrucciones del sistema.
4. **Control de tasa (*Rate Limiting*) y concurrencia en Telegram:** límite por usuario (`user_id`) y semáforo asíncrono para evitar saturación de CPU/RAM en Ollama por ráfagas de peticiones.
5. **Validación estricta de archivos y escaneados:** verificación por *magic bytes* reales (PDF, PNG, JPEG, DOCX), límites máximos de tamaño y tope de páginas procesadas por OCR.
6. **Gestión segura de secretos y auditoría:** `.env` y `.env.*` excluidos en `.gitignore`; registros de errores sin exponer cadenas de conexión, tokens ni trazas internas al usuario final.

---

## Hoja de Ruta de Implementación

1. **Fase 1 — Data Warehouse Estrella:** creación de `unibot_dw`, tablas de dimensiones, tabla de hechos `dw.fact_admision_matricula`, datos semilla universitarios y rol `unibot_lector`.
2. **Fase 2 — Motor OCR y Corpus Universitario:** soporte automático para PDFs escaneados e imágenes en `extraer.py` + generación de documentos académicos y escaneados de prueba.
3. **Fase 3 — Seguridad y Optimización RAG:** módulo `rag/seguridad.py`, cliente ChromaDB reutilizable y segmentación segura de líneas largas.
4. **Fase 4 — Agente Híbrido (DW + RAG):** módulo `rag/consultas_dw.py` y orquestación conjunta en `rag/responder.py`.
5. **Fase 5 — Bot Multimodal en Telegram:** actualización de `bot_telegram.py` para texto, botones universitarios y recepción de fotos/PDFs escaneados.
6. **Fase 6 — Verificación Integral:** batería de pruebas automáticas (consultas OLAP estrella, OCR, respuesta híbrida y pruebas de bloqueo de inyección).
