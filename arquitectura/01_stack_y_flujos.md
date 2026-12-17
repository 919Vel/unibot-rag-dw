# 1. Stack Tecnológico Local, Flujos e Interacción de Componentes

Este documento describe **qué tecnologías corren en tu computador**, **cómo interactúan paso a paso** al indexar y al responder en vivo, y **cómo cambia la arquitectura** cuando decides desplegar en un VPS con APIs gratuitas.

---

## 1.1 Esquemático del Stack Tecnológico Local

![Esquemático del Stack Tecnológico Local de UniBot](imagenes/01_stack_tecnologico.png)

<details>
<summary>Ver código fuente Mermaid</summary>

```mermaid
flowchart LR
    subgraph EXT["Servicios Externos"]
        TG["Telegram Cloud API"]
        GD["Google Drive Público"]
    end

    subgraph PY["App Python 3.12 (.venv)"]
        BOT["bot_telegram.py\n(Canal Chat + Botones + Adjuntos)"]
        IDX["indexar.py / cargar_dw.py\n(Preparación Inicial)"]
        NUC["Núcleo rag/\n(Seguridad + Orquestador + Calculadora + Gráficas)"]
    end

    subgraph IA["Ollama Local · Puerto 11434"]
        EMB["embeddinggemma\n(621 MB · Texto a 768 números)"]
        LLM["gemma3:4b\n(3.4 GB · Visión OCR + Respuestas JSON)"]
    end

    subgraph DATOS["Motores de Datos en Disco"]
        CH[("ChromaDB · base_vectorial/\n47 fragmentos de 9 documentos")]
        PG[("PostgreSQL 18 · Puerto 5433 (.pgdata/)\nEsquema dw.* + public.conversaciones")]
    end

    TG <-->|"Polling HTTPS"| BOT
    GD -->|"gdown (solo al indexar)"| IDX
    BOT --> NUC
    IDX --> CH
    IDX --> PG

    NUC <-->|"Vectores"| EMB
    NUC <-->|"Prompt + JSON / Visión"| LLM
    NUC <-->|"Búsqueda coseno"| CH
    NUC <-->|"SELECT en dw.* + INSERT en conversaciones"| PG
```

</details>

---

## 1.2 Flujo de Preparación (Se corre cuando cambian datos o documentos)

![Flujo de Preparación e Indexación](imagenes/02_flujo_preparacion.png)

<details>
<summary>Ver código fuente Mermaid</summary>

```mermaid
flowchart TD
    D1["Google Drive o documentos/"] -->|"python indexar.py"| E1["Extraer texto\nWord y PDF con python-docx y pypdf\nEscaneados con pypdfium2 + gemma3:4b"]
    E1 --> F1["Cortar en fragmentos\n1000 caracteres con solapamiento"]
    F1 --> V1["Vectorizar con embeddinggemma"]
    V1 --> C1[("Guardar en ChromaDB\nbase_vectorial/")]

    S1["generar_datos_sinteticos_dw.py\n+ scripts SQL"] -->|"python cargar_dw.py"| P1[("PostgreSQL 18\n5 Dimensiones + Fact Table\n+ Tabla conversaciones")]
```

</details>

---

## 1.3 Flujo en Vivo (Cada vez que alguien escribe en Telegram)

![Flujo en Vivo en Telegram](imagenes/03_flujo_en_vivo.png)

<details>
<summary>Ver código fuente Mermaid</summary>

```mermaid
sequenceDiagram
    actor U as Estudiante en Telegram
    participant B as bot_telegram.py
    participant S as rag/seguridad.py
    participant O as rag/responder.py
    participant DW as PostgreSQL (dw.*)
    participant CH as ChromaDB + embeddinggemma
    participant G as Ollama (gemma3:4b)
    participant LOG as PostgreSQL (conversaciones)

    U->>B: Envía pregunta o foto
    B->>S: Verifica rate limit (6/min), tamaño y magic bytes
    B->>O: Envía texto sanitizado (o texto OCR si adjuntó foto)
    O->>S: ¿Menciona otra universidad o prompt injection?
    alt Otra universidad o inyección
        O-->>B: Rechazo inmediato (sin consultar BD ni LLM)
    else Consulta válida
        O->>DW: ¿Pide tarifas, cupos, sedes, becas o resumen OLAP?
        DW-->>O: Filas exactas (+ gráfica PNG si compara >= 2)
        O->>CH: Vectoriza pregunta y busca top 4 fragmentos
        CH-->>O: Fragmentos con distancia coseno <= 0.55
        alt Sin datos suficientes
            O-->>B: Rechazo por falta de información
        else Con contexto verificado
            O->>G: Envía bloques <datos_recuperados> + pregunta
            G-->>O: JSON estructurado {respuesta, fuentes}
        end
    end
    O-->>LOG: Guarda pregunta, respuesta, cita, distancia y tiempo
    B-->>U: Envía texto (+ gráfica PNG si aplica) y fuente
```

</details>

---

## 1.4 Modos de Ejecución (Local vs. Despliegue VPS + Nube)

El adaptador [rag/proveedor_ia.py](../rag/proveedor_ia.py) permite usar exactamente el mismo código cambiando solo el archivo `.env`:

| Perfil en `.env` | Embeddings (`vectorizar.py`) | LLM (`responder.py`) | OCR (`ocr.py`) | PostgreSQL |
| --- | --- | --- | --- | --- |
| **Local (por defecto)** | `ollama` (`embeddinggemma`) | `ollama` (`gemma3:4b`) | `gemma3:4b` (respaldo `RapidOCR`) | Local `.pgdata/` (`5433`) |
| **VPS Opción 1 (Todo Gemini)** | `gemini` (`gemini-embedding-2`) | `gemini` (`gemini-3.5-flash-lite`) | `gemini` (respaldo `RapidOCR`) | Supabase o Neon |
| **VPS Opción 2 (Híbrida)** | `ollama` (`embeddinggemma` local) | `groq` (`llama-3.3-70b-versatile`) | `rapidocr` (CPU local) | Supabase o Neon |

---

## 1.5 ¿Para qué sirve cada tecnología del stack?

| Tecnología | Qué es | Para qué se usa en UniBot |
| --- | --- | --- |
| **Python 3.12 (`.venv`)** | Intérprete y entorno aislado. | Ejecuta el bot, los scripts de evaluación y las librerías sin conflictos de versión. |
| **Ollama** | Servidor local de modelos (`localhost:11434`). | Corre `embeddinggemma` (621 MB) y `gemma3:4b` (3.4 GB) sin depender de internet ni pagar tokens. |
| **ChromaDB** | Base vectorial local (`base_vectorial/`). | Almacena fragmentos y sus vectores de 768 dimensiones para búsqueda por significado (coseno). |
| **PostgreSQL 18 + `psycopg`** | Motor relacional (`localhost:5433`). | Aloja el Data Warehouse (`dw.*`) y el registro anónimo de conversaciones (`public.conversaciones`). |
| **`python-docx` y `pypdf`** | Lectores de documentos digitales. | Extraen párrafos, títulos y tablas de `.docx` y texto seleccionable de `.pdf`. |
| **`pypdfium2` + `RapidOCR`** | Renderizado PDF a imagen + OCR CPU. | Convierte páginas escaneadas a PNG para que `gemma3:4b` las transcriba; `RapidOCR` actúa como respaldo o modo ligero en VPS. |
| **`matplotlib` + `Pillow`** | Gráficos e imágenes en Python. | `matplotlib` genera las gráficas PNG en memoria; `Pillow` crea los escaneados sintéticos y prepara fotos de chat. |
| **`python-telegram-bot`** | SDK oficial para bots de Telegram. | Atiende comandos (`/start`, `/metricas`, `/nuevo`), texto, botones y fotos/PDFs enviados al chat. |
| **`gdown` + `python-dotenv`** | Descargador de Drive y lector de `.env`. | Descarga documentos públicos desde Google Drive y carga secretos locales sin subirlos a GitHub. |
