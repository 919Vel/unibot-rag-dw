# 3. Referencia de Módulos, Funciones e Interacciones

Guía rápida de qué hace cada archivo del proyecto, cuáles son sus funciones principales y con qué otros módulos se conecta.

---

## 3.1 Núcleo RAG, DW y Seguridad (`rag/`)

![Mapa de Dependencias Internas en rag/](imagenes/06_dependencias_rag.png)

<details>
<summary>Ver código fuente Mermaid</summary>

```mermaid
flowchart TD
    R["rag/responder.py\nresponder_completo()"] --> SEG["rag/seguridad.py\nsanitizar_pregunta()\ndetectar_otra_universidad()\nenvolver_contexto_seguro()"]
    R --> DW["rag/consultas_dw.py\nconsultar_dw_detallado()"]
    R --> CALC["rag/calculadora.py\ncalcular_simulacion_matricula()"]
    R --> VEC["rag/base_vectorial.py\nbuscar()"]
    R --> MEM["rag/memoria.py\nMemoriaConversacion"]
    R --> BIT["rag/bitacora.py\nregistrar_consulta()"]
    R --> IA["rag/proveedor_ia.py\ngenerar_respuesta_json()"]

    DW --> GRF["rag/graficas.py\ngenerar_grafica_*()"]
    DW --> SEG
    VEC --> VZ["rag/vectorizar.py\nvectorizar()"]
    VZ --> IA
```

</details>

### Detalle por módulo en `rag/`

| Archivo | Responsabilidad | Funciones / Clases clave |
| --- | --- | --- |
| [drive.py](../rag/drive.py) | Paso 0: sincronizar carpeta pública de Google Drive hacia `documentos/`. | `descargar()`, `apartar_sobrantes()`, `sincronizar()` |
| [ocr.py](../rag/ocr.py) | Lectura visual de imágenes y páginas PDF escaneadas. | `leer_imagen()`, `analizar_imagen_con_vision()`, `leer_pagina_pdf()`, `ocr_pagina_pdf()`, `_agrupar_cajas_en_lineas()` |
| [extraer.py](../rag/extraer.py) | Paso 1: extraer texto de `.docx`, `.pdf` digitales, `.pdf` escaneados e imágenes `.png`/`.jpg`. | `extraer_documentos()`, `extraer_pdf()`, `extraer_word()`, `extraer_imagen()`, `extraer_archivo_temporal()`, `tabla_a_texto()` |
| [fragmentar.py](../rag/fragmentar.py) | Paso 2: partir bloques largos en fragmentos de `TAMANO_FRAGMENTO` con solapamiento. | `fragmentar()`, `_dividir_linea_larga()`, `ultima_linea()`, `crear()` |
| [vectorizar.py](../rag/vectorizar.py) | Paso 3: convertir textos a vectores y medir similitud coseno. | `vectorizar()`, `similitud()` |
| [base_vectorial.py](../rag/base_vectorial.py) | Paso 4: cliente singleton de ChromaDB para guardar y consultar vectores. | `abrir_coleccion()`, `recrear_coleccion()`, `guardar()`, `buscar()`, `reset_cliente()` |
| [proveedor_ia.py](../rag/proveedor_ia.py) | Adaptador unificado para Ollama local, Google Gemini API y Groq API. | `generar_embeddings()`, `generar_respuesta_json()`, `transcribir_imagen_ia()` |
| [consultas_dw.py](../rag/consultas_dw.py) | Motor SQL seguro sobre el Modelo Estrella `dw.*` y disparador de gráficas. | `consultar_dw_detallado()`, `consultar_dw()`, `ejecutar_sql_seguro()`, `_consultar_olap_agregado()`, `_consultar_becas()`, `_consultar_oferta_detallada()`, `_consultar_sedes()` |
| [graficas.py](../rag/graficas.py) | Genera imágenes PNG limpias en memoria (`BytesIO`) con Matplotlib (`Agg`). | `generar_grafica_precios()`, `generar_grafica_becas()`, `generar_grafica_resumen()` |
| [calculadora.py](../rag/calculadora.py) | Calculadora financiera determinística al peso exacto (becas + 10% electoral + 3 cuotas). | `requiere_calculadora()`, `calcular_simulacion_matricula()` |
| [seguridad.py](../rag/seguridad.py) | Capa transversal de validación, defensa y auditoría. | `sanitizar_pregunta()`, `detectar_otra_universidad()`, `detectar_intento_inyeccion_prompt()`, `envolver_contexto_seguro()`, `validar_archivo()`, `validar_sql_solo_lectura()`, `LimitadorTasa`, `redactar_secretos()`, `obtener_logger()` |
| [responder.py](../rag/responder.py) | Paso 5: orquestador híbrido central que reúne todas las fuentes y genera cita + respuesta. | `responder_completo()`, `responder()` |
| [conversaciones_pg.py](../rag/conversaciones_pg.py) | Anonimiza usuarios y persiste chats en `public.conversaciones`. | `anonimizar_usuario()`, `guardar_conversacion()`, `contar_conversaciones_demo()`, `bloquear_conversaciones_demo()` |
| [bitacora.py](../rag/bitacora.py) | Registro local JSONL en `logs/bitacora_consultas.jsonl` para `/metricas`. | `registrar_consulta()`, `resumen_metricas()` |
| [memoria.py](../rag/memoria.py) | Historial corto multi-turno (desactivado por defecto con `MEMORIA_ACTIVA=false`). | `MemoriaConversacion` (`registrar_turno()`, `reescribir_consulta_con_contexto()`, `limpiar()`) |

---

## 3.2 Scripts Principales de la Raíz

### Preparación y carga
- [config.py](../config.py): variables globales leídas desde `.env` (rutas, modelos, proveedores IA, umbrales y límites de seguridad).
- [iniciar_pg_local.sh](../iniciar_pg_local.sh): administra PostgreSQL 18 en `.pgdata/` (puerto `5433`) sin `sudo`.
- [generar_datos_sinteticos_dw.py](../generar_datos_sinteticos_dw.py): `generar_sql()` crea `datos/02_semilla_universidad.sql` con 730 hechos.
- [cargar_dw.py](../cargar_dw.py): `cargar()` ejecuta los scripts SQL de `datos/` y `sql/01_tabla_conversaciones.sql`.
- [generar_documentos_demo.py](../generar_documentos_demo.py): `generar_todos()` crea los 9 documentos sintéticos en `documentos/`.
- [indexar.py](../indexar.py): `preparar_corpus()` e `indexar()` ejecutan la carga completa en ChromaDB.

### Canales de interacción
- [bot_telegram.py](../bot_telegram.py): maneja `/start`, `/nuevo`, `/metricas`, texto (`manejar_texto`) y fotos/PDFs (`manejar_archivo_o_foto`), aplicando `LimitadorTasa`, `SEMAFORO_LLM` y guardado automático en PostgreSQL.
- [preguntar.py](../preguntar.py): ciclo interactivo en consola para probar sin Telegram.

### Evaluación, auditoría SQL y demostración
- [evaluar_rubrica.py](../evaluar_rubrica.py): ejecuta las 15 preguntas de [evaluacion/preguntas_prueba.csv](../evaluacion/preguntas_prueba.csv) comparando `TAMANO_FRAGMENTO` `650` vs `1000` y escribe [evaluacion/resultados.md](../evaluacion/resultados.md).
- [evaluar_bot.py](../evaluar_bot.py): batería rápida de 10 casos (incluyendo gráfica PNG, calculadora y memoria activada puntual).
- [tests_verificacion.py](../tests_verificacion.py): suite de 6 pruebas técnicas automatizadas (`test_1` a `test_6`).
- [simular_conversaciones.py](../simular_conversaciones.py) y [limpiar_conversaciones_demo.py](../limpiar_conversaciones_demo.py): generan y limpian limpiamente el lote de 30 conversaciones simuladas (`demo_usr_...`).
- [consultar_conversaciones.py](../consultar_conversaciones.py): ejecuta las 3 consultas de [sql/02_consultas.sql](../sql/02_consultas.sql) e imprime tablas Markdown.
- [ver_base.py](../ver_base.py), [ver_vector.py](../ver_vector.py), [comparar_busquedas.py](../comparar_busquedas.py), [comparar_modelos.py](../comparar_modelos.py): scripts didácticos para inspeccionar ChromaDB, embeddings y modelos locales.
