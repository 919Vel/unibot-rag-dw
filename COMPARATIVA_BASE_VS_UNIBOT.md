# Asistente base y UniBot para Unicomfacauca Popayán

| Componente | Base del curso · SuperFresco | UniBot · Unicomfacauca Popayán |
| --- | --- | --- |
| Tema | Consulta documental de SuperFresco | Admisiones, programas, tarifas y servicios de un escenario académico sintético |
| Corpus | PDF y Word | Nueve archivos, con 24 páginas PDF seleccionables, tres Word, dos PDF escaneados y un afiche |
| Extracción | Texto de documentos | Texto digital y OCR primario con Gemma 3 4B, con respaldo RapidOCR |
| Consulta | Recuperación de fragmentos | ChromaDB con distancia coseno y catálogo PostgreSQL desde una semilla compartida |
| Tarifa | Información recuperada | Tarifa base común al portafolio y al modelo estrella, con simulación de becas y cuotas |
| Respuesta | Asistente de consulta | Cita principal vinculada a la fuente, rechazo de instituciones externas y memoria corta |
| Registro | Ejercicio base | PostgreSQL con código de persona, pregunta, respuesta, fuente, distancia, estado y latencia |
| Evaluación | Prueba del asistente | Comparación de 650 y 1000 caracteres con las mismas 15 preguntas |
| Entrega | Adaptación del ejercicio | Repositorio, corpus público de Drive, resultados de evaluación y video del equipo |

La [evaluación](evaluacion/resultados.md) documenta el efecto del tamaño de fragmento. El [README](README.md) describe la instalación y los resultados de las consultas SQL.
