# UniBot 🎓 — Asistente Académico Unicomfacauca (Popayán)

UniBot responde en Telegram preguntas sobre programas, tarifas, admisiones, prácticas, bienestar y servicios del campus. El escenario académico de 2027-1 usa **documentos y datos sintéticos** creados por el proyecto. Las tarifas, sedes, códigos SNIES, fechas y resoluciones son material de demostración.

## Documentos y fuentes

La carpeta [documentos](documentos/LEEME.md) se reproduce con `generar_documentos_demo.py`. Los PDF digitales aportan **24 páginas con texto seleccionable**. Los tres Word aportan **11 páginas estimadas** según los saltos explícitos. Las tres páginas escaneadas y el afiche se procesan por separado con visión.

| Archivo | Formato | Fuente y contenido |
| --- | --- | --- |
| `Portafolio_Programas_y_Tarifas_2027.pdf` | PDF digital, 10 páginas | Generador documental y [semilla del catálogo](generar_datos_sinteticos_dw.py). Doce programas, perfiles, sedes, modalidades y tarifas semestrales. |
| `Reglamento_Admisiones_y_Homologaciones.docx` | Word, 5 páginas | Generador documental. Inscripción, transferencias, homologación, validaciones y devoluciones. |
| `Guia_Matricula_Financiera_y_Credito.pdf` | PDF digital, 8 páginas | Generador documental. Crédito en tres cuotas, medios de pago y beneficios del escenario. El descuento electoral acumulable es una regla de la simulación, inspirada en el estímulo de la [Ley 403 de 1997](https://jurinfo.jep.gov.co/normograma/compilacion/docs/ley_0403_1997.htm). |
| `Reglamento_Practicas_Pasantias_y_Grado.docx` | Word, 4 páginas | Generador documental. Práctica profesional, opciones de grado e inglés B1/B2. |
| `Manual_Bienestar_Salud_y_Movilidad_Internacional.pdf` | PDF digital, 6 páginas | Generador documental. Acompañamiento psicológico, deporte, alimentación y movilidad. |
| `Guia_Soporte_TI_Plataforma_LMS_y_Carne.docx` | Word, 2 páginas | Generador documental. Cuenta institucional, Canvas LMS, beneficios de software y carné. |
| `Resolucion_042_Calendario_2027_escaneado.pdf` | PDF de imágenes, 2 páginas | Resolución simulada. Calendario, formulario de becas F-BEC-01 y derechos pecuniarios. |
| `Circular_019_Parqueaderos_Biblioteca_y_Horarios_escaneado.pdf` | PDF de imagen, 1 página | Circular simulada. Horarios, servicios de biblioteca y tarifas de parqueadero. |
| `Afiche_Convocatoria_Becas_STEM_2027.png` | PNG | Afiche simulado. Requisitos y código de convocatoria STEM. |

## Instalación y ejecución

Requisitos de ejecución local. Python 3.12, PostgreSQL, Ollama y un token entregado por BotFather.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
ollama pull embeddinggemma
ollama pull gemma3:4b
```

Con Ollama en ejecución, configure `TELEGRAM_TOKEN`, `DATABASE_URL` y `DATABASE_URL_ADMIN` en `.env`. Para PostgreSQL 18 local, `./iniciar_pg_local.sh start` muestra las dos URL. En otro servidor, use una cuenta administradora para preparar el esquema y `unibot_lector` para ejecutar el bot. Configure una clave propia para el rol lector al usar un servidor remoto. El rol lee el esquema `dw` y puede insertar y consultar `public.conversaciones`. Configure `CONVERSACIONES_ANON_SALT` con un valor privado estable antes de la recolección para que el mismo usuario conserve su código durante el estudio.

```bash
python generar_datos_sinteticos_dw.py
python cargar_dw.py
python generar_documentos_demo.py
python indexar.py                               # perfil local -> base_vectorial/
python -m rag.responder "¿Cuánto cuesta al día el parqueadero de motocicleta con carné?"
./iniciar_pg_local.sh start                     # inicia PostgreSQL local si está detenido
./iniciar_local.sh                              # lanza el bot con la configuración de .env
```

`cargar_dw.py` reconstruye las dimensiones y los hechos sintéticos y conserva los registros de `public.conversaciones`. `indexar.py` usa la carpeta local cuando `CARPETA_DRIVE` está vacía. Para activar la sincronización, configure en [config.py](config.py) el enlace público de la carpeta aprobada o proporciónelo en `.env` mediante `CARPETA_DRIVE`.

### Modos de IA: modelo local (Ollama) vs. API (Gemini / Groq)

El proyecto soporta ejecución **100 % local** o mediante **API**, usando el selector `PERFIL_IA` en `.env` o la bandera `--perfil` al arrancar cualquier script (ver [config.py](config.py)):

| Perfil | Embeddings | LLM | OCR de escaneados/imágenes | Carpeta ChromaDB |
| :--- | :--- | :--- | :--- | :--- |
| `local` | Ollama `embeddinggemma` (768 dim) | Ollama `gemma3:4b` | `gemma3:4b` (respaldo `RapidOCR`) | `base_vectorial/` |
| `gemini` | Gemini `gemini-embedding-2` (768 dim) | `gemini-3.5-flash-lite` | `gemini-3.5-flash-lite` | `base_vectorial_gemini/` |
| `hibrido` | Ollama `embeddinggemma` (768 dim) | `gemini-3.5-flash-lite` | `RapidOCR` | `base_vectorial/` |
| `groq` | Ollama `embeddinggemma` (768 dim) | Groq `openai/gpt-oss-20b` | `RapidOCR` | `base_vectorial/` |

```bash
# Ejecutar el bot forzando un perfil específico
./iniciar_local.sh --perfil local
./iniciar_local.sh --perfil gemini

# Indexar la base correspondiente cuando cambien documentos o modelos
.venv/bin/python indexar.py                  # actualiza base_vectorial/
.venv/bin/python indexar.py --perfil gemini  # actualiza base_vectorial_gemini/
```

- **No se re-indexa al arrancar:** al cambiar entre `local` y `gemini`, el bot solo abre la carpeta ChromaDB correspondiente (`base_vectorial/` o `base_vectorial_gemini/`) para no mezclar embeddings de distintos modelos. En cada consulta únicamente vectoriza la pregunta del usuario.
- **Prioridad de variables:** si `.env` define claves individuales (`CARPETA_BASE`, `OCR_MODO`, `MODELO_LLM`, `MODELO_EMBEDDINGS`), estas sobrescriben el valor por defecto de `PERFIL_IA`. Pasar `--perfil local` o `--perfil gemini` en la línea de comandos fuerza los valores limpios de ese perfil.

## Mejoras y funcionalidades añadidas sobre la versión base

Además de adaptar el asistente de SuperFresco a Unicomfacauca Popayán, se incorporaron módulos orientados a precisión, datos estructurados y seguridad:

| Funcionalidad | Archivo principal | Qué resuelve |
| :--- | :--- | :--- |
| **Calculadora financiera determinística** | [rag/calculadora.py](rag/calculadora.py) | Evita errores aritméticos de modelos locales pequeños (3B/4B) al simular descuentos de becas, el 10 % electoral del escenario y el plan en **3 cuotas al 0 % (40 % / 30 % / 30 %)** en COP exactos. |
| **Data Warehouse Modelo Estrella** | [datos/](datos/), [cargar_dw.py](cargar_dw.py), [rag/consultas_dw.py](rag/consultas_dw.py) | Esquema `dw.*` en PostgreSQL compartido con el portafolio documental para consultas exactas de tarifas, cupos, sedes y comparativas, protegido por el rol de solo lectura `unibot_lector`. |
| **Gráficas PNG automáticas** | [rag/graficas.py](rag/graficas.py) | Genera gráficas limpias en memoria con Matplotlib (`Agg`, seguro en hilos) cuando el usuario compara 2 o más programas, presupuestos, becas, facultades o periodos, y las envía por Telegram. |
| **OCR y visión multimodal** | [rag/ocr.py](rag/ocr.py) | Lee los PDF escaneados sin texto seleccionable y el afiche PNG con **`gemma3:4b`** (perfil `local`), Gemini Vision (`gemini`) o `RapidOCR` como respaldo / en perfiles `hibrido` y `groq`. |
| **Adjuntos en vivo en Telegram** | [bot_telegram.py](bot_telegram.py) | Permite enviar una foto o un PDF escaneado (hasta 5 MB y 3 páginas OCR) junto con una pregunta en el comentario del mensaje. |
| **Seguridad y control de alcance** | [rag/seguridad.py](rag/seguridad.py), [rag/conversaciones_pg.py](rag/conversaciones_pg.py) | Rechaza consultas sobre **otras universidades** sin bloquear preguntas válidas de homologación; aplica guardia SQL, límite de tasa, semáforo de concurrencia, validación de archivos y seudónimos SHA-256 con salt en PostgreSQL. |
| **Memoria corta de seguimiento** | [rag/memoria.py](rag/memoria.py) | Soporta preguntas de seguimiento por sesión con `/nuevo` para reiniciar el hilo (en RAM y sin datos personales; desactivada por defecto mediante `MEMORIA_ACTIVA=false` en [config.py](config.py)). |
| **Bitácora operativa (`/metricas`)** | [rag/bitacora.py](rag/bitacora.py) | Registra métricas anónimas en `logs/bitacora_consultas.jsonl` (fuente usada, uso de gráfica/calculadora y latencia). |
| **Multi-proveedor y despliegue VPS** | [config.py](config.py), [deploy/unibot.service](deploy/unibot.service) | Permite alternar entre Ollama local, Gemini y Groq y ejecutar el bot 24/7 como servicio `systemd`. |
| **Suite de pruebas y evaluación** | [evaluar_rubrica.py](evaluar_rubrica.py), [evaluar_bot.py](evaluar_bot.py), [tests_verificacion.py](tests_verificacion.py) | Verifica OCR, ChromaDB, Modelo Estrella, seguridad, calculadora, gráficas y la comparativa A/B exigida por la rúbrica. |

## Funcionamiento

```mermaid
flowchart TD
    D["Drive o corpus generado"] --> X["Extracción Word, PDF y PNG"]
    X --> O["PDF escaneado y PNG · Gemma 3 4B o RapidOCR"]
    X --> F["Fragmentación y embeddings"]
    O --> F
    F --> C["ChromaDB · búsqueda coseno"]
    T["Pregunta en Telegram"] --> S{"Filtro de alcance"}
    S -->|Consulta de otra universidad| R["Rechazo"]
    S -->|Consulta académica| C
    S -->|Consulta de catálogo| PG["PostgreSQL · esquema estrella dw"]
    C --> M["Ollama · respuesta con cita o rechazo"]
    PG --> M
    R --> B["Respuesta en Telegram"]
    M --> B
    R --> L["PostgreSQL · conversaciones con código anónimo"]
    M --> L
```

El índice conserva la procedencia, el motor de OCR y la ubicación del fragmento. Cada respuesta documentada cita la fuente que el modelo identifica como principal. Los indicadores de la oferta analítica provienen del **Sistema de Admisiones y Tarifas** y comparten la semilla sintética del portafolio. La distancia guardada es la menor distancia coseno observada en ChromaDB, incluso si supera el umbral, o un valor nulo cuando no hubo búsqueda.

Para ver los diagramas detallados del stack local, el modelo entidad-relación y el mapa de funciones de cada archivo, consulte la carpeta [arquitectura](arquitectura/01_stack_y_flujos.md):
- [01_stack_y_flujos.md](arquitectura/01_stack_y_flujos.md) — Stack local, flujos de preparación y secuencia en vivo.
- [02_modelo_datos_estrella_y_conversaciones.md](arquitectura/02_modelo_datos_estrella_y_conversaciones.md) — Modelo Estrella (`dw.*`), `public.conversaciones` y seguridad de roles.
- [03_componentes_y_funciones.md](arquitectura/03_componentes_y_funciones.md) — Inventario de módulos, funciones e interacciones.

### Ajuste de la distancia

Se fijó `DISTANCIA_MAXIMA = 0.55`. En la calibración preliminar, las 12 preguntas documentales tuvieron su primera coincidencia entre 0.24 y 0.52 con fragmentos de 1000 caracteres. El pasaje de bus a Popayán obtuvo 0.56, la receta de sancocho 0.68 y el Mundial de Fútbol 0.88. El umbral elimina esos cruces por similitud y el filtro de institución descarta por separado las preguntas sobre otra universidad, aunque su texto sea similar al portafolio.

## Resultados y pruebas

### Comandos de prueba, inspección y evaluación

Con PostgreSQL activo (`./iniciar_pg_local.sh start`) y Ollama en ejecución (si usa el perfil local):

| Comando | Qué verifica o muestra |
| :--- | :--- |
| `.venv/bin/python evaluar_rubrica.py --perfil local` | Evaluación oficial de la rúbrica: re-indexa con **650** y **1000 caracteres** por fragmento, ejecuta las 15 preguntas reales de [preguntas_prueba.csv](evaluacion/preguntas_prueba.csv), re-indexa con la ganadora y actualiza [evaluacion/resultados.md](evaluacion/resultados.md). No escribe en `public.conversaciones`. |
| `.venv/bin/python tests_verificacion.py` | Suite integral en 6 bloques: OCR real sobre escaneados/afiche, ChromaDB, Modelo Estrella, calculadora/gráficas/memoria/bitácora, seguridad (SQL, solo lectura, prompt injection, rate limit, otras universidades) y flujo híbrido. |
| `.venv/bin/python evaluar_bot.py` | 10 casos funcionales del agente (tarifas desde BD, gráficas PNG, memoria y calculadora financiera). |
| `.venv/bin/python consultar_conversaciones.py` | Ejecuta las tres consultas de [sql/02_consultas.sql](sql/02_consultas.sql) sobre `public.conversaciones`. |
| `.venv/bin/python ver_base.py --perfil local` | Lista los fragmentos en ChromaDB y su método (`digital`, `ocr_escaneado`, `ocr_imagen`). Agregue un ID (ej. `frag-0044`) para inspeccionar `motor_ocr` (`gemma3:4b`) y el texto extraído. |
| `.venv/bin/python -m rag.fragmentar` | Muestra cuántos fragmentos genera el texto digital y sus tamaños mínimo/máximo sin modificar la base vectorial. |
| `.venv/bin/python preguntar.py --perfil local` | Consola interactiva para probar preguntas puntuales sin Telegram ni registro en PostgreSQL. |

### Evaluación A/B de tamaño de fragmento

El parámetro `TAMANO_FRAGMENTO` define el **tamaño máximo en caracteres de cada fragmento** (no la cantidad de fragmentos): `650` produce más fragmentos y más cortos; `1000` produce menos fragmentos y más completos.

| Configuración | Tamaño (caracteres) | Documentos encontrados | Correctas | Parciales | Incorrectas | Rechazos | Tiempo promedio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 650 | 12/12 | 10 | 2 | 0 | 3/3 | 5.75 s |
| B | 1000 | 12/12 | 11 | 1 | 0 | 3/3 | 5.19 s |

Se eligió **B (1000 caracteres)**. Superó a A tanto en calidad (**11 correctas y 1 parcial** frente a 10 y 2) como en velocidad promedio (**5.19 s** frente a **5.75 s**), manteniendo `12/12` documentos encontrados, `0` incorrectas y `3/3` rechazos.

La [evaluación completa](evaluacion/resultados.md) incluye las 30 respuestas del experimento y el detalle de cada corrida. Las pruebas de evaluación no escriben en `public.conversaciones`.

### Consultas de conversaciones

El bot avisa que registra las preguntas con un código derivado del ID de Telegram y un valor secreto de configuración. Conserva pregunta, respuesta, cita principal, distancia, estado y duración. PostgreSQL calcula el día con la zona **America/Bogota**. Las consultas y el esquema están en [sql](sql).

Verificación controlada con cuatro preguntas de prueba el 17 de diciembre de 2026. Se ejecutaron las tres consultas en una transacción revertida. La tabla quedó con **0 filas** al terminar.

| Documento citado | Veces |
| --- | ---: |
| `Circular_019_Parqueaderos_Biblioteca_y_Horarios_escaneado.pdf` | 2 |
| `Resolucion_042_Calendario_2027_escaneado.pdf` | 1 |

La Circular 019 fue la fuente principal más citada en la prueba.

| Día en Bogotá | Total | Sin respuesta | Porcentaje |
| --- | ---: | ---: | ---: |
| 2026-12-17 | 4 | 1 | 25,00 % |

Una de las cuatro preguntas quedó sin respuesta ese día en la prueba.

| Pregunta sin respuesta | Motivo |
| --- | --- |
| ¿Cuánto cuesta Ingeniería Civil en Unicauca? | El asistente rechazó una consulta sobre otra institución. |

La consulta de preguntas sin respuesta conserva el texto y la hora local para revisar los rechazos.

La entrega requiere al menos 30 preguntas reales hechas por cinco personas o más. Después de recolectarlas, `python consultar_conversaciones.py` imprime las tres tablas Markdown para publicar resultados revisados por el equipo.

### Demostración del registro para el video

El script ejecuta 30 preguntas de cinco participantes simulados con el mismo motor de respuestas y la misma función de guardado que usa Telegram. PostgreSQL identifica el lote con códigos `demo_usr_…` y fechas repartidas en tres días. Ejecutarlo de nuevo conserva un solo lote.

```bash
.venv/bin/python simular_conversaciones.py
.venv/bin/python consultar_conversaciones.py
```

Puede mostrar el lote en el video y enviar una pregunta adicional al bot para enseñar el flujo en vivo. Los códigos `usr_…` del bot identifican consultas de Telegram. Presente el lote `demo_usr_…` como una prueba de persistencia. La recolección con personas que pide la rúbrica sigue siendo un ejercicio separado.

Esta consulta muestra los ocho registros más recientes.

```sql
SELECT id, codigo_persona, fecha_hora AT TIME ZONE 'America/Bogota' AS hora_bogota,
       pregunta, respuesta, documento_citado, distancia, respondida, segundos_tardados
FROM public.conversaciones
ORDER BY id DESC
LIMIT 8;
```

Para limpiar la demostración, el primer comando indica cuántas filas están marcadas. El segundo las elimina usando `DATABASE_URL_ADMIN` y conserva las filas de Telegram.

```bash
.venv/bin/python limpiar_conversaciones_demo.py
.venv/bin/python limpiar_conversaciones_demo.py --aplicar
```

## Limitaciones

- El asistente cubre el corpus sintético de Popayán. Las cifras históricas, los datos de cupos y las variantes de sede son parte del ejercicio.
- Gemma 3 puede transcribir mal una cifra en una imagen borrosa o confundir una fila de una tabla. Telegram muestra la fuente para verificar el dato.
- La distancia coseno y el filtro de instituciones pueden dejar pasar similitudes accidentales o excluir paráfrasis. El modelo puede devolver un rechazo si los fragmentos disponibles son insuficientes.
- **Compromiso exacto del parámetro `DISTANCIA_MAXIMA` (`0.55` vs `0.61`):** En la prueba con el lote de 30 preguntas de demostración, 3 preguntas válidas quedaron excluidas por superar `0.55`: multa por retraso en biblioteca (`0.5657` en el top-1 y `0.5769` en `Circular_019`), países de intercambio internacional (`0.5753` en `Manual_Bienestar`) y préstamo de portátiles en biblioteca (`0.6070` en `Circular_019`). Subir `DISTANCIA_MAXIMA` a `0.61` permitiría responder las tres, pero abriría la puerta a falsos positivos fuera de tema que comparten palabras como «Popayán» o «cuesta» (por ejemplo, *"¿Cuánto cuesta un pasaje de bus de Cali a Popayán?"*, cuya distancia mínima fue `0.5653`). Se mantuvo `0.55` para priorizar cero respuestas inventadas fuera de dominio, dejando documentada esa franja de solapamiento (`0.56`–`0.61`).
- En la evaluación, la configuración B (`1000` caracteres) tuvo 11 correctas y 1 parcial: la respuesta sobre el descuento electoral identificó el 10 %, pero confundió el beneficio con el que se acumula. En A (`650`), la tarifa de Ingeniería de Sistemas también se respondió con la cifra exacta (`$4.950.000`), pero citó el catálogo SQL en lugar del PDF.
- El código de persona es un seudónimo estable. El texto libre puede incluir datos que el participante escriba, por lo que el saludo pide evitar información personal.

## Despliegue en VPS (Vultr) y PostgreSQL en la nube (Supabase / Neon)

El mismo repositorio funciona tanto en local (Ollama por defecto) como desplegado 24/7 en un VPS liviano (2 vCPU, 4 GB RAM) cambiando únicamente las variables de `.env` (ver ejemplos completos en [.env.example](.env.example)):

1. **Base de datos en Supabase o Neon:** pegue la URI de conexión en `DATABASE_URL` y `DATABASE_URL_ADMIN` (en Supabase use el **Session Pooler** con `?sslmode=require`) y ejecute una vez `python cargar_dw.py`.
2. **Elegir perfil de IA en `.env` o al arrancar (`PERFIL_IA` / `--perfil`):**
   - **En VPS (`PERFIL_IA=gemini` — Free Tier, 0 MB de modelos en el servidor):** solo agregue `PERFIL_IA=gemini` y `GEMINI_API_KEY=...` en `.env`. Usa `gemini-embedding-2` (`base_vectorial_gemini/`), `gemini-3.5-flash-lite` y `OCR_MODO=gemini`.
   - **En local con switch rápido al arrancar:** deje `PERFIL_IA=local` en `.env` y elija el modo sin editar el archivo usando `--perfil`:
     ```bash
     .venv/bin/python preguntar.py --perfil local
     .venv/bin/python preguntar.py --perfil gemini
     .venv/bin/python bot_telegram.py --perfil hibrido
     ```
   - Perfiles disponibles en [config.py](config.py): `local`, `gemini`, `hibrido` (Ollama embeddings + Gemini LLM) y `groq` (Ollama embeddings + Groq `openai/gpt-oss-20b`).
3. **Indexar y activar como servicio permanente (`systemd`):**
   ```bash
   python indexar.py
   sudo cp deploy/unibot.service /etc/systemd/system/unibot.service
   sudo systemctl daemon-reload && sudo systemctl enable --now unibot
   ```

## Enlaces de entrega

- **Google Drive público** · [Carpeta de documentos en Google Drive](https://drive.google.com/drive/folders/1ZrPmNdZGaqUeZYVif5ASu_XrC4lEckfK?usp=sharing) (los 9 archivos configurados también en `CARPETA_DRIVE` dentro de [config.py](config.py)).
- **Video del equipo** · Pendiente de agregar el enlace. Duración máxima de cinco minutos. Debe incluir una respuesta de Telegram con fuente, un rechazo, la tabla A/B, las tres consultas SQL y una pregunta exclusiva de la Resolución 042 escaneada.

Los tres integrantes registran sus propios commits. Si el repositorio es privado, el equipo da acceso a Esteban Ordoñez.
