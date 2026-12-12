# Cuadro Comparativo: Repositorio Base (`asistente-superfresco`) vs. **UniBot** (`unibot-rag-dw`)

Este documento contrasta la plantilla base vista en clase (**Asistente SuperFresco / Fresi**) frente a la evolución aplicada en **UniBot**, detallando qué problemas se resolvieron, qué capacidades se agregaron y cómo se endureció la seguridad.

---

## 1. Resumen Comparativo General

| Dimensión | Versión Base (`asistente-superfresco`) | Versión Mejorada (**UniBot — `unibot-rag-dw`**) | Impacto en el proyecto aplicado |
|---|---|---|---|
| **Dominio y contexto** | Cadena ficticia de supermercados (*Fresi / SuperFresco*). | **Universidad Multicampus** (Admisiones, Registro, Finanzas, Bienestar, Prácticas, TI y Campus). | Caso de uso realista donde conviven datos analíticos exactos y normativa documental extensa. |
| **Base de Datos Relacional** | En `main`: sin BD. En rama `con-base-de-datos`: 1 sola tabla plana (`producto`, 40 filas) con búsqueda regex de precios. | **Data Warehouse en PostgreSQL 18 con Modelo Estrella** (`esquema dw`): **5 tablas de dimensiones** + **1 tabla de hechos** (`730` registros sintéticos) + índices + vista analítica `dw.vw_oferta_academica`. | Soporta consultas puntuales, filtros multidimensionales (ciudad, nivel, modalidad, presupuesto) y agregaciones OLAP (`GROUP BY`). |
| **Generación de datos de prueba** | Script SQL estático manual de 40 productos. | **Generadores reproducibles en Python:** `generar_datos_sinteticos_dw.py` (semilla fija para BD) + `generar_documentos_demo.py` (8 documentos incluyendo escaneados reales). | Permite recrear todo el entorno en local, Neon o Supabase con un solo comando. |
| **Documentos Escaneados (OCR)** | **No soportado:** `extraer.py` imprimía aviso y omitía `Volante_Promociones_escaneado.pdf`. | **Pipeline híbrido automático (`rag/ocr.py`):** `pypdfium2` + `RapidOCR` (ONNX local) + refinamiento visual con `gemma3:4b` cuando el OCR pega palabras o hay poco texto. Soporta PDFs escaneados y `.png`/`.jpg`. | Lee resoluciones firmadas, circulares administrativas y afiches sin capa de texto. |
| **Corpus Documental** | 7 archivos (1 escaneado quedaba por fuera). | **8 documentos heterogéneos 100% indexados** (3 `.docx`, 2 `.pdf` digitales, 2 `.pdf` escaneados sin texto nativo y 1 afiche `.png`). | Cobertura completa de trámites universitarios (homologaciones, cuotas, calendario, prácticas, inglés, bienestar, parqueaderos y soporte TI). |
| **Orquestación del Agente** | Flujo excluyente (`if productos: ... else: buscar_documentos()`): no combinaba BD y documentos en la misma respuesta. | **Orquestación Híbrida (`rag/responder.py`):** consulta PostgreSQL + ChromaDB + Calculadora + adjunto OCR en la misma respuesta y fusiona sus evidencias. | Responde preguntas mixtas (ej. valor con beca desde BD + fecha límite de entrega en PDF escaneado). |
| **Memoria Conversacional** | Sin memoria: cada mensaje era aislado. | **Memoria corta por usuario (`rag/memoria.py`):** historial deslizante de 3 turnos con TTL y reescritura automática de consultas de seguimiento (`/nuevo` para reiniciar). | Permite conversar de forma natural (*"¿Cuánto cuesta Medicina?"* → *"¿Y cuántos cupos quedan?"*). |
| **Cálculos Financieros** | Delegados al LLM pequeño (`gemma3:4b`), propenso a errores aritméticos. | **Calculadora determinística (`rag/calculadora.py`):** aplica becas, 10% acumulable por certificado electoral (Ley 403) y desglose exacto en 3 cuotas (40%/30%/30%). | Garantiza precisión al peso en simulaciones de matrícula y cuotas. |
| **Experiencia Visual en Telegram** | Solo respuestas de texto plano; exponía nombres internos de tabla en la fuente. | **Gráficas PNG automáticas (`rag/graficas.py` con Matplotlib):** genera barras horizontales, comparativas de becas, cupos apilados o evolución histórica cuando hay ≥2 elementos comparables. Oculta jerga interna de BD al usuario (`Sistema de Admisiones y Tarifas`). | Respuestas claras y útiles para un estudiante real, manteniendo el modelo estrella intacto por debajo. |
| **Multimodalidad en Chat** | Telegram solo procesaba `filters.TEXT`. | **Telegram multimodal (`bot_telegram.py`):** recibe fotos y documentos PDF/imagen en vivo, los valida, aplica OCR y responde cruzándolos con el reglamento y tarifas. | El usuario puede fotografiar un volante, circular o certificado y consultarlo al instante. |
| **Observabilidad y Evaluación** | Solo `comparar_modelos.py` con 1 pregunta fija. | **Bitácora anónima (`rag/bitacora.py` + `/metricas`)** + **suite técnica (`tests_verificacion.py`, 6 bloques)** + **evaluador automático (`evaluar_bot.py`, 10 casos con % de aciertos y latencia)**. | Evidencia objetiva de calidad, rendimiento y funcionamiento para la sustentación. |

---

## 2. Mejoras de Rendimiento y Calidad de Ingeniería

1. **Cliente ChromaDB Singleton (`rag/base_vectorial.py`):** en la versión base se creaba una nueva instancia `chromadb.PersistentClient(...)` en cada pregunta. Ahora se reutiliza una única instancia en memoria, eliminando reaperturas repetidas en disco.
2. **Fragmentación sin desbordes (`rag/fragmentar.py`):** en la versión base, un párrafo largo que superara `TAMANO_FRAGMENTO` no se dividía nunca. Ahora `_dividir_linea_larga()` parte por oraciones/palabras respetando el tamaño objetivo y conserva metadatos del método de extracción (`digital`, `ocr_escaneado`, `ocr_imagen`).
3. **Compatibilidad Cloud-Ready para PostgreSQL (`cargar_dw.py` y `rag/consultas_dw.py`):** se configuró `prepare_threshold=None` en `psycopg` y scripts sin `CREATE DATABASE`, permitiendo correr sin cambios tanto en **PostgreSQL local** como en **Neon** o **Supabase (Session/Transaction Pooler)**.
4. **Renderizado de gráficas seguro en concurrencia (`rag/graficas.py`):** uso exclusivo de la API orientada a objetos (`Figure` + `FigureCanvasAgg`) sin estado global `pyplot`, generando PNG en memoria (`io.BytesIO`) sin dejar archivos basura en disco.

---

## 3. Comparativa de Seguridad (*Security Hardening*)

| Vulnerabilidad / Riesgo en la Base | Mitigación Implementada en UniBot | Módulo Responsable |
|---|---|---|
| **Conexión a BD con superusuario `postgres`** | Creación del rol de mínimo privilegio **`unibot_lector`** (solo `SELECT` sobre `dw.*`), transacciones forzadas a `READ ONLY` y `statement_timeout = 3000ms` por sesión. | `datos/03_rol_solo_lectura.sql`, `rag/consultas_dw.py` |
| **Riesgo de Inyección SQL o consultas abusivas** | Consultas 100% parametrizadas (`%s`) + **guardia SQL (`validar_sql_solo_lectura`)** con lista blanca de tablas `dw.*`, bloqueo de `;`, `--`, `/*`, DML/DDL, catálogos `pg_catalog`/`information_schema` y `LIMIT` obligatorio. | `rag/seguridad.py`, `rag/consultas_dw.py` |
| **Prompt Injection indirecto desde documentos o fotos** | Delimitadores XML `<datos_recuperados>` con neutralización de etiquetas de cierre inyectadas, límite de 500 caracteres por pregunta y reglas anti-inyección en el *system prompt*. | `rag/seguridad.py`, `rag/responder.py` |
| **Saturación de RAM/CPU en Telegram (DoS)** | **`LimitadorTasa`** por usuario (6 consultas/minuto en ventana deslizante) + **`asyncio.Semaphore(2)`** para acotar inferencias simultáneas hacia Ollama. | `rag/seguridad.py`, `bot_telegram.py` |
| **Archivos falsificados o *zip-bombs* en `.docx`** | Validación de tamaño máximo (5 MB en chat / 15 MB en indexación), verificación de ***magic bytes*** reales (`%PDF-`, PNG, JPEG, ZIP), inspección de ratio de descompresión en `.docx` y tope de páginas OCR. | `rag/seguridad.py`, `rag/extraer.py`, `bot_telegram.py` |
| **Fuga de credenciales en logs o Git** | Filtro automático que redacta contraseñas en URLs `postgresql://user:***@...`, verificación de permisos `0600` sobre `.env` y `.gitignore` ampliado (`.env.*`, `logs/`, `.pgdata/`). | `rag/seguridad.py`, `.gitignore` |
