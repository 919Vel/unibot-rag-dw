# Guía de uso de UniBot en Telegram

Escribe `/start` para ver qué cubre la demostración y el aviso sobre registro anónimo. Usa `/nuevo` para reiniciar la memoria corta y `/metricas` para consultar el resumen operativo. Los documentos, fechas y tarifas son sintéticos.

| Pregunta | Dato de referencia |
| --- | --- |
| ¿Cuánto cuesta Ingeniería de Sistemas en 2027-1? | $4.950.000 COP por semestre. |
| ¿Qué posgrados virtuales cuestan menos de $6.500.000? | Analítica de Negocios y Ciberseguridad. |
| ¿Cuál es el resumen de matriculados por facultad? | Consolidado del Sistema de Admisiones y Tarifas. |
| Simula Ingeniería de Datos e IA en 3 cuotas con Beca Excelencia y certificado electoral. | Tarifa $5.400.000 y total simulado $2.430.000. |
| ¿Qué nota y qué porcentaje máximo se permiten al homologar materias de otra universidad? | Nota mínima 3.8/5.0 y máximo del 60% de los créditos. |
| ¿Cuántas sesiones de psicología gratuita ofrece Bienestar por semestre? | Ocho sesiones. |
| ¿Hasta qué fecha puedo pagar la matrícula ordinaria sin recargo? | 29 de enero de 2027 según la Resolución 042 escaneada. |
| ¿Cuánto vale el parqueadero diario de motocicleta? | $1.800 según la Circular 019 escaneada. |
| ¿Cuál es el código de convocatoria del afiche de Beca Talento STEM? | CONV-STEM-27. |
| ¿Cuánto cuesta Ingeniería Civil en Unicauca? | Rechazo por tratarse de otra universidad. |
| ¿Cómo se prepara un sancocho? | Rechazo por estar fuera del alcance. |

Para una pregunta de seguimiento, prueba «¿Cuántos cupos disponibles quedan?» después de consultar el precio de un programa. El bot mantiene el tema reciente en memoria. Si envías un PDF o una foto, incluye una pregunta sobre la información académica que quieres encontrar.

## Secuencia de demostración

1. Abre Telegram, muestra el saludo y pregunta cuánto cuesta el parqueadero de motocicleta para citar la Circular 019.
2. Pregunta por el costo de Ingeniería Civil en Unicauca para mostrar el rechazo.
3. Muestra la comparación de tamaños y los resultados por pregunta. [Evaluación](evaluacion/resultados.md)
4. Ejecuta `python consultar_conversaciones.py` y explica las fuentes más citadas, el porcentaje diario de rechazos y las consultas pendientes.
5. Pregunta por la fecha límite de matrícula ordinaria sin recargo en 2027-1. Abre la Resolución 042 escaneada y muestra que el texto se obtuvo con `gemma3:4b`.
