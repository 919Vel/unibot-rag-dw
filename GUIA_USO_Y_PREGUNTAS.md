# Guía Completa de Ejecución y Catálogo de Preguntas — UniBot

Esta guía resume **cómo encender todos los componentes de UniBot**, qué funcionalidades tiene disponibles y **más de 25 preguntas listas para copiar y probar** en terminal o Telegram (ideales para una demostración o sustentación del curso).

---

## 1. Puesta en marcha paso a paso (en terminal)

Abre una terminal en la carpeta del proyecto y activa el entorno virtual de Python 3.12:

```bash
cd /home/camilov/Documentos/unibot-rag-dw
source .venv/bin/activate
```

### Paso A — Encender la base de datos PostgreSQL
- **Opción 1: PostgreSQL 18 local (sin `sudo`, puerto `5433`):**
  ```bash
  ./iniciar_pg_local.sh start
  ```
  *(Para detenerlo al terminar: `./iniciar_pg_local.sh stop`.)*
- **Opción 2: PostgreSQL en la nube (Neon o Supabase):**
  Edita `.env` y pega tu cadena `DATABASE_URL` y `DATABASE_URL_ADMIN` con `?sslmode=require`.

### Paso B — Cargar o regenerar el Data Warehouse (Modelo Estrella)
Solo es necesario la primera vez (o cuando quieras reiniciar los 730 registros sintéticos):
```bash
python cargar_dw.py
```
*(Si deseas regenerar el archivo SQL sintético antes de cargar: `python cargar_dw.py --regenerar`.)*

### Paso C — Generar los 8 documentos universitarios e indexarlos en ChromaDB
Solo se corre la primera vez o cuando agregues documentos nuevos en `documentos/`:
```bash
python generar_documentos_demo.py
python indexar.py
```

### Paso D — Verificar que todo funciona
```bash
# 1. Suite técnica integral (6 bloques: OCR, 8 docs en ChromaDB, Modelo Estrella,
#    memoria/gráficas/calculadora/bitácora, seguridad y respuesta híbrida)
python tests_verificacion.py

# 2. Evaluación automática de calidad (10 preguntas con porcentaje de aciertos y latencia)
python evaluar_bot.py
```

### Paso E — Usar el asistente
- **En consola interactiva (con comandos `nuevo`, `metricas` y `salir`):**
  ```bash
  python preguntar.py
  ```
- **En Telegram (texto, gráficas PNG automáticas y fotos/PDFs escaneados):**
  ```bash
  python bot_telegram.py
  ```

---

## 2. ¿Qué puede hacer tu bot?

1. **Responder tarifas, cupos, becas y estadísticas académicas:** consulta internamente el Modelo Estrella de PostgreSQL (`dw.*`) mostrando al usuario solo la fuente institucional amigable (`📊 Sistema de Admisiones y Tarifas`).
2. **Enviar gráficas PNG automáticas en el chat:** cuando la consulta compara 2 o más programas, presupuestos, becas, facultades, sedes o evolución por periodo, genera una imagen limpia en memoria y la envía junto con la respuesta.
3. **Recordar el hilo de la conversación (Memoria corta):** recuerda los últimos 3 turnos por usuario para responder preguntas de seguimiento (*"¿Y cuántos cupos quedan?"*, *"¿Y en Bogotá?"*). Se reinicia con `/nuevo`.
4. **Simular pagos al peso exacto (Calculadora oficial):** combina becas institucionales, el **10% acumulable por certificado electoral (Ley 403)** y divide el saldo en el **Plan de 3 cuotas sin interés (40% / 30% / 30%)** sin errores aritméticos del LLM.
5. **Leer 8 documentos institucionales (digitales y escaneados):**
   - **Word (`.docx`):** Admisiones/Homologaciones, Prácticas/Grado/Inglés, Soporte TI/Canvas LMS.
   - **PDF digitales:** Matrícula Financiera/Crédito, Bienestar/Salud/Intercambios.
   - **PDFs escaneados sin capa de texto (OCR + Visión):** Resolución 042 (Calendario 2027-1 y Derechos Pecuniarios) y Circular 019 (Horarios, Biblioteca y Parqueaderos).
   - **Imagen (`.png`):** Afiche Convocatoria Beca Talento STEM 2027.
6. **Analizar fotos o PDFs escaneados enviados en vivo por Telegram:** valida tamaño y *magic bytes*, extrae el texto por OCR/Visión y responde cruzándolo con la normativa vigente.
7. **Reportar estadísticas de uso (`/metricas`):** muestra en el chat cuántas preguntas resolvió cada fuente, cuántas gráficas envió y el tiempo promedio de respuesta.

---

## 3. Catálogo de preguntas recomendadas para probar y sustentar

### A. Catálogo académico, tarifas y cupos (PostgreSQL)
1. `¿Cuánto cuesta el semestre de Ingeniería de Datos en Cali?`
2. `¿En qué sedes ofrecen Ingeniería de Sistemas y cuál es el puntaje de corte ICFES?`
3. `¿Qué carreras hay en Popayán y cuánto duran?`
4. `¿Cuál es la tasa de empleabilidad de Medicina en Bogotá?`

### B. Consultas que generan **Gráfica PNG automática** en Telegram
5. `¿Qué posgrados virtuales cuestan menos de 6.500.000?` *(Barras horizontales + línea de presupuesto)*
6. `Compara el precio de Ingeniería de Sistemas en todas las sedes` *(Barras comparativas por sede)*
7. `Resumen de matriculados y cupos disponibles por facultad` *(Barras apiladas por facultad)*
8. `Dame el resumen de matriculados por sede` *(Barras apiladas por campus)*
9. `Muéstrame la evolución histórica de inscritos y matriculados por periodo` *(Gráfica de tendencia 2025-1 → 2027-1)*
10. `¿Qué becas existen y qué descuento ofrece cada una?` *(Barras de porcentajes y promedio mínimo)*

### C. Simulador financiero exacto (Calculadora de becas + electoral + 3 cuotas)
11. `Simula Ingeniería de Datos en Cali en 3 cuotas con Beca Excelencia`
12. `¿Cuánto me queda Ingeniería de Sistemas en Popayán con Beca Liderazgo y certificado electoral, dividido en 3 cuotas?`
13. `Calcula las 3 cuotas sin interés de Psicología en Pasto con descuento de egresados`

### D. Secuencias de conversación multi-turno (Memoria corta)
Envía estos mensajes uno tras otro en el mismo chat (usa `/nuevo` entre secuencias):
- **Secuencia 1:**
  - Turno 1: `¿Cuánto cuesta Medicina en Cali?`
  - Turno 2: `¿Y cuántos cupos disponibles quedan?`
  - Turno 3: `¿Y cuánto queda en 3 cuotas?`
- **Secuencia 2:**
  - Turno 1: `Quiero información de la Maestría en Ciencia de Datos virtual`
  - Turno 2: `¿Y qué nivel de inglés piden para graduarme?`

### E. Reglamentos y servicios universitarios (RAG Digital — `.docx` y `.pdf`)
14. `¿Qué nota mínima y cuántos años de antigüedad piden para homologar materias?`
15. `Si me retiro antes de empezar clases, ¿qué porcentaje de la matrícula me devuelven?`
16. `¿Qué porcentaje de créditos necesito para iniciar práctica profesional y qué opciones de grado hay?`
17. `¿Qué nivel de inglés piden para graduarse de pregrado y cuál piden en Ingeniería de Datos?`
18. `¿Cuántas sesiones de psicología gratuitas ofrece Bienestar y cuánto cuesta el bono de almuerzo?`
19. `¿Con qué países hay intercambio internacional y qué promedio piden?`
20. `¿Cuándo se activa mi correo institucional y Canvas LMS, y qué beneficios de software incluye?`

### F. Documentos escaneados e imágenes (OCR + Visión)
21. `Según la Resolución 042, ¿hasta qué fecha es la matrícula ordinaria 2027-1 y cuánto es el recargo de extraordinaria?`
22. `¿Cuánto cuestan los derechos de grado y la inscripción de pregrado en 2027?`
23. `¿Cuánto vale el parqueadero de moto y de carro por día según la Circular 019?`
24. `¿Hasta qué hora abre la biblioteca en semana de finales y cuál es la multa por atraso en libros?`
25. `¿Cuál es el código oficial y el puntaje Saber 11 mínimo de la convocatoria Beca Talento STEM?`

### G. Preguntas Híbridas (PostgreSQL + Documentos escaneados)
26. `¿Qué porcentaje cubre la Beca Excelencia y hasta qué fecha debo entregar el formulario F-BEC-01 según la Resolución 042?`
27. `¿Cuánto cuesta Ingeniería de Datos en Cali con la Beca Talento STEM y a qué correo envío los documentos?`

### H. Prueba multimodal en vivo (Telegram)
28. Toma una foto (o reenvía `documentos/Circular_019_Parqueaderos_Biblioteca_y_Horarios_escaneado.pdf` o `documentos/Afiche_Convocatoria_Becas_STEM_2027.png`) al chat del bot con el comentario: `Resume las cifras importantes de este documento escaneado`.

### I. Comandos de control
- `/start` — Bienvenida y botones rápidos.
- `/nuevo` — Reinicia la memoria de conversación del usuario.
- `/metricas` — Muestra estadísticas anónimas de uso (consultas por fuente, gráficas y latencia).
