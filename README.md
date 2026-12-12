# UniBot: Asistente Universitario Híbrido (RAG + Escaneados OCR + Data Warehouse)

**UniBot** es un asistente virtual universitario para **Admisiones, Registro y Analítica Académica** que combina un **Data Warehouse en PostgreSQL (Modelo Estrella)**, recuperación semántica sobre documentos digitales (**ChromaDB**), lectura de **documentos escaneados e imágenes (RapidOCR + Visión Multimodal con Gemma 3)** y un canal **Telegram endurecido en seguridad**.

Todo el procesamiento de lenguaje y embeddings corre localmente con **Ollama** (`gemma3:4b` + `embeddinggemma`), sin costos por token.

> **Documentación adicional del proyecto:**
> - [GUIA_USO_Y_PREGUNTAS.md](GUIA_USO_Y_PREGUNTAS.md) — Guía paso a paso de ejecución y +25 preguntas listas para probar/sustentar.
> - [COMPARATIVA_BASE_VS_UNIBOT.md](COMPARATIVA_BASE_VS_UNIBOT.md) — Cuadro comparativo entre la plantilla base (`asistente-superfresco`) y todas las mejoras de **UniBot**.

---

## Arquitectura General del Agente Híbrido

```mermaid
flowchart TD
    U["Usuario en Telegram"] -->|"Texto o Foto/PDF escaneado"| SEC["Capa de Seguridad Bot\n(Rate Limit, Tamaño, Magic Bytes, Semáforo)"]
    SEC -->|"Si adjunta imagen/PDF"| VIS["Extractor OCR / Visión\n(pypdfium2 + RapidOCR + Gemma3 Vision)"]
    SEC -->|"Pregunta sanitizada"| ORQ["Agente Orquestador Híbrido\n(rag/responder.py)"]
    VIS -->|"Texto extraído delimitado"| ORQ

    ORQ -->|"Intención Analítica / Datos Exactos"| DW["Consultor OLAP Seguro\n(rag/consultas_dw.py)"]
    ORQ -->|"Intención Normativa / Trámites"| VEC["Búsqueda Semántica\n(ChromaDB Singleton)"]

    DW -->|"Rol Read-Only + Timeout 3s"| PG[("PostgreSQL 18 / Supabase / Neon\nEsquema Estrella dw.*")]
    VEC --> CH[("ChromaDB\nDocs Digitales + Escaneados")]

    PG --> CTX["Ensamblador de Contexto Seguro\n(Delimitadores XML anti Prompt-Injection)"]
    CH --> CTX
    CTX --> LLM["Ollama Local (gemma3:4b)"]
    LLM -->|"Respuesta + Cita de Fuentes (DW y/o Docs)"| U
```

---

## Diseño del Data Warehouse (Modelo Estrella en PostgreSQL)

El esquema `dw` separa la información cuantitativa y analítica de los documentos narrativos mediante un modelo estrella clásico:

- **Tabla de Hechos:** `dw.fact_admision_matricula` (730 registros sintéticos generados de forma reproducible por `generar_datos_sinteticos_dw.py`).
  - **Grano:** Periodo Académico × Programa × Sede × Modalidad × Beca/Beneficio.
  - **Métricas:** `cupos_ofertados`, `total_inscritos`, `total_admitidos`, `total_matriculados`, `cupos_disponibles`, `valor_semestre_base_cop`, `valor_semestre_neto_cop`, `puntaje_corte_icfes`, `tasa_empleabilidad_pct`.
- **5 Tablas de Dimensiones:**
  1. `dw.dim_tiempo_periodo` (5 periodos: `2025-1` a `2027-1`, periodo activo `2027-1`).
  2. `dw.dim_programa` (12 programas en 4 facultades: Pregrado, Especialización y Maestría).
  3. `dw.dim_sede` (5 sedes: Cali, Popayán, Pasto, Bogotá y Campus Virtual).
  4. `dw.dim_modalidad` (5 combinaciones de Presencial, Híbrida y Virtual con jornadas).
  5. `dw.dim_beca_beneficio` (5 esquemas: Matrícula Plena, Excelencia 50%, Talento STEM 40%, Liderazgo 30%, Egresados 15%).
- **Vista Analítica:** `dw.vw_oferta_academica` (une hechos y dimensiones para inspección rápida en Supabase, Neon o pgAdmin).

---

## Estructura del Repositorio

```text
unibot-rag-dw/
├── .env.example                     Plantilla de variables de entorno (sin secretos reales)
├── config.py                        Parámetros de modelos, rutas, límites de seguridad y BD
├── requirements.txt                 Dependencias de Python (Python 3.12)
├── generar_datos_sinteticos_dw.py   Genera datos/02_semilla_universidad.sql (semilla fija)
├── cargar_dw.py                     Crea el esquema estrella, carga datos y rol solo lectura
├── generar_documentos_demo.py       Genera 8 documentos (DOCX, PDF digitales, 2 PDF escaneados y 1 PNG)
├── indexar.py                       Extrae (digital + OCR), fragmenta, vectoriza e indexa en ChromaDB
├── preguntar.py                     Consola interactiva (memoria corta, métricas y gráficas)
├── bot_telegram.py                  Bot de Telegram (texto, gráficas PNG automáticas, /nuevo, /metricas y escaneados)
├── iniciar_pg_local.sh              Utilidad opcional para PostgreSQL 18 local sin sudo (puerto 5433)
├── tests_verificacion.py            Suite de 6 pruebas integrales (OCR, 8 docs, Estrella, Nuevos módulos, Seguridad, Híbrido)
├── evaluar_bot.py                   Evaluación automática de calidad (10 casos con % de aciertos y latencia)
├── GUIA_USO_Y_PREGUNTAS.md          Guía operativa completa y catálogo de +25 preguntas de prueba
├── COMPARATIVA_BASE_VS_UNIBOT.md    Cuadro comparativo detallado frente al proyecto base
├── ver_base.py / ver_vector.py      Inspección didáctica de ChromaDB y embeddings
├── comparar_busquedas.py            Comparativa búsqueda literal vs. semántica
├── comparar_modelos.py              Comparativa de modelos locales en Ollama
├── datos/
│   ├── 01_esquema_estrella.sql      DDL del esquema estrella dw.* + índices + vista OLAP
│   ├── 02_semilla_universidad.sql   Datos sintéticos universitarios (730 hechos + 5 dimensiones)
│   └── 03_rol_solo_lectura.sql      Rol de mínimo privilegio unibot_lector (SELECT únicamente)
├── documentos/
│   └── LEEME.md                     Guía del corpus universitario y buenas prácticas
└── rag/
    ├── drive.py                     Paso 0: sincronización opcional desde Google Drive
    ├── ocr.py                       Motor RapidOCR ONNX + respaldo visual con Gemma 3
    ├── extraer.py                   Paso 1: extracción DOCX, PDF digital y escaneados OCR
    ├── fragmentar.py                Paso 2: chunking seguro con corte de líneas largas
    ├── vectorizar.py                Paso 3: embeddings en Ollama (embeddinggemma)
    ├── base_vectorial.py            Paso 4: cliente ChromaDB singleton
    ├── consultas_dw.py              Consultor analítico parametrizado y disparador de gráficas
    ├── graficas.py                  Generador de gráficas PNG en memoria (Matplotlib Agg)
    ├── calculadora.py               Simulador exacto de matrícula, becas, 10% electoral y 3 cuotas
    ├── memoria.py                   Memoria corta multi-turno por usuario con TTL
    ├── bitacora.py                  Registro anónimo de métricas de uso (/metricas)
    ├── seguridad.py                 Sanitización, magic bytes, zip-bomb guard, rate limit, SQL guard
    └── responder.py                 Paso 5: orquestador híbrido (BD + ChromaDB + Calculadora + Memoria)
```

---

## Instalación y Ejecución Rápida

### 1. Clonar y crear entorno virtual (Python 3.12)
```bash
git clone https://github.com/919Vel/unibot-rag-dw.git
cd unibot-rag-dw

python3.12 -m venv .venv
source .venv/bin/activate          # En Windows Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. Descargar modelos locales en Ollama
```bash
ollama pull embeddinggemma
ollama pull gemma3:4b
```

### 3. Configurar PostgreSQL (Nube gratuita o Local)

#### Opción A — Supabase o Neon (PostgreSQL gratuito en la nube)
1. Crea un proyecto gratuito en **Supabase** o **Neon**.
2. Copia la cadena de conexión PostgreSQL (`DATABASE_URL` con `?sslmode=require`; en **Supabase** usa la URI de **Session/Transaction Pooler** para evitar problemas de IPv4).
3. Pégala en `.env` como `DATABASE_URL_ADMIN=...` y `DATABASE_URL=...`.
4. Ejecuta la carga del modelo estrella y los 730 hechos sintéticos:
   ```bash
   python cargar_dw.py
   ```
   *(También puedes copiar y pegar directamente `datos/01_esquema_estrella.sql` y `datos/02_semilla_universidad.sql` en el **SQL Editor** de Supabase.)*

#### Opción B — PostgreSQL 18 local sin `sudo` (Linux)
```bash
./iniciar_pg_local.sh start
# Copia las variables DATABASE_URL_ADMIN y DATABASE_URL que imprime en tu .env
python cargar_dw.py
```

### 4. Generar documentos universitarios (incluyendo escaneados) e indexar
```bash
python generar_documentos_demo.py
python indexar.py
```

### 5. Verificar todo y ejecutar el asistente
```bash
python tests_verificacion.py   # Ejecuta las 5 pruebas (OCR, RAG, OLAP, Seguridad, Híbrido)
python preguntar.py            # Probar en consola
python bot_telegram.py         # Ejecutar bot en Telegram (requiere TELEGRAM_TOKEN en .env)
```

---

## Controles de Seguridad Implementados

1. **Mínimo privilegio en PostgreSQL (`unibot_lector`):** permisos restringidos a `SELECT` sobre `dw.*`, transacciones forzadas a `READ ONLY` y `statement_timeout = 3000ms` por sesión.
2. **Guardia SQL y consultas parametrizadas (`rag/seguridad.py` + `rag/consultas_dw.py`):** parámetros enlazados (`%s`), lista blanca de tablas `dw.*`, bloqueo de múltiples sentencias (`;`), comentarios (`--`, `/*`), DML/DDL y catálogos del sistema (`pg_catalog`, `information_schema`), más `LIMIT` forzado.
3. **Defensa contra *Prompt Injection* indirecto:** todo texto proveniente de la BD, ChromaDB o escaneados OCR se envuelve en delimitadores XML `<datos_recuperados>` neutralizando etiquetas de cierre internas.
4. **Validación estricta de archivos:** tamaño máximo, comprobación de *magic bytes* reales (PDF, PNG, JPG, DOCX) y control contra *zip-bombs* en `.docx`.
5. **Protección DoS en Telegram:** `LimitadorTasa` por `user_id` (6 mensajes/minuto) y `asyncio.Semaphore(2)` para acotar llamadas simultáneas a Ollama.
6. **Redacción de secretos en logs:** cualquier contraseña dentro de URLs `postgresql://` se oculta automáticamente antes de escribir en consola o `logs/unibot.log`.
