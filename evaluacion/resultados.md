# Evaluación de UniBot — Unicomfacauca Popayán

Se usaron las [15 preguntas](preguntas_prueba.csv), embeddinggemma, gemma3:4b, 4 fragmentos recuperados y distancia coseno máxima 0.55. Ambas indexaciones usaron las mismas transcripciones. Gemma 3 leyó 4 bloques de imágenes o escaneados.

Se cuenta un documento encontrado si aparece entre las fuentes recuperadas dentro del umbral. Una respuesta es correcta si contiene todos los hechos esperados y cita el documento esperado como fuente principal. Es parcial si contiene parte de los hechos o si todos están presentes con otra fuente principal. La revisión automática verifica coincidencias de cifras, fechas y palabras clave del CSV. El tiempo promedio abarca las 15 preguntas y excluye la indexación.

| Configuración | Tamaño (caracteres) | Documentos encontrados | Correctas | Parciales | Incorrectas | Rechazos | Tiempo promedio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 650 | 12/12 | 10 | 2 | 0 | 3/3 | 5.78 s |
| B | 1000 | 12/12 | 10 | 2 | 0 | 3/3 | 5.00 s |

Se eligió **B (1000 caracteres)**. Las métricas de calidad empataron. Su tiempo medio fue 5.00 s frente a 5.78 s. La selección prioriza rechazos, respuestas correctas, documentos encontrados, respuestas parciales y menor latencia, en ese orden.

## Configuración A

| # | Pregunta | Hechos esperados | Encontrado | Cita principal | Distancia | Resultado | Segundos | Respuesta |
| ---: | --- | --- | --- | --- | ---: | --- | ---: | --- |
| 1 | ¿Cuál es la tarifa base de matrícula semestral de Ingeniería de Sistemas en 2027-1? | $4.950.000 | Sí | Sistema de Admisiones y Tarifas | 0.314 | Parcial | 12.37 | La tarifa base de matrícula semestral de Ingeniería de Sistemas en 2027-1 es de $4.950.000 COP. [Fuente: 5] |
| 2 | ¿Qué nota mínima y qué porcentaje máximo de créditos se permiten para homologar materias de otra universidad? | 3.8 \| 60% | Sí | Reglamento_Admisiones_y_Homologaciones.docx | 0.207 | Correcta | 8.37 | La nota definitiva mínima de la asignatura cursada es 3.8 sobre 5.0 y el porcentaje máximo de créditos que se puede homologar es del 60% de los créditos totales del plan de estudios. Fuentes [1] |
| 3 | ¿Qué porcentaje del valor pagado se reembolsa si solicito el retiro antes del inicio oficial de clases? | 90% | Sí | Reglamento_Admisiones_y_Homologaciones.docx | 0.287 | Correcta | 4.21 | El 90% del valor pagado de matrícula. |
| 4 | ¿Cómo se reparte porcentualmente la matrícula si uso el crédito directo de tres cuotas? | 40% \| 30% \| 30% | Sí | Guia_Matricula_Financiera_y_Credito.pdf | 0.477 | Correcta | 9.55 | La matrícula se puede pagar en tres cuotas sin intereses corrientes: 40% al momento de la matrícula, 30% en el segundo mes de clases y 30% antes de exámenes finales. Requiere un codeudor o avalista con ingresos demostrables. [Fuente 1] |
| 5 | ¿Qué descuento da el certificado electoral y con qué beneficio se puede acumular? | 10% \| beca | Sí | Guia_Matricula_Financiera_y_Credito.pdf | 0.426 | Parcial | 7.41 | ¿El certificado electoral da un descuento del 10% y se puede acumular con el beneficio del 10% [1]. |
| 6 | ¿Qué porcentaje de los créditos y qué promedio mínimo debo tener para iniciar la práctica profesional? | 75% \| 3.5 | Sí | Reglamento_Practicas_Pasantias_y_Grado.docx | 0.243 | Correcta | 8.76 | Para postularse a práctica profesional, el estudiante debe haber aprobado como mínimo el 75% de los créditos totales de su plan de estudios y contar con un promedio acumulado mínimo de 3.5 sobre 5.0. [1] |
| 7 | ¿Qué nivel de inglés se exige para graduarse de la Maestría en Ciencia de Datos? | B2 | Sí | Reglamento_Practicas_Pasantias_y_Grado.docx | 0.244 | Correcta | 5.33 | Se exige nivel B2 de inglés. |
| 8 | ¿Cuántas sesiones de acompañamiento psicológico gratuito ofrece Bienestar por semestre? | 8 sesiones | Sí | Manual_Bienestar_Salud_y_Movilidad_Internacional.pdf | 0.422 | Correcta | 5.47 | Todos los estudiantes matriculados tienen derecho a acompañamiento psicológico gratuito hasta por ocho (8) sesiones por semestre. Fuentes [1, 2] |
| 9 | ¿Cuánto tiempo después de legalizar la matrícula se activa Canvas LMS? | 24 horas | Sí | Guia_Soporte_TI_Plataforma_LMS_y_Carne.docx | 0.402 | Correcta | 3.89 | 24 horas después de que el pago de la matrícula queda legalizado en el sistema financiero. |
| 10 | ¿Hasta qué fecha se puede pagar la matrícula ordinaria sin recargo en 2027-1? | 29 de enero de 2027 | Sí | Resolucion_042_Calendario_2027_escaneado.pdf | 0.390 | Correcta | 10.14 | Hasta el 29 de enero de 2027 [Fuente 1, Fuente 2] |
| 11 | ¿Cuánto cuesta al día y al mes el parqueadero de motocicleta con carné vigente? | $1.800 \| $30.000 | Sí | Circular_019_Parqueaderos_Biblioteca_y_Horarios_escaneado.pdf | 0.480 | Correcta | 5.78 | La tarifa plana por día para motocicleta con carné vigente es de $1.800 y la mensualidad estudiantil es de $30.000. [1] |
| 12 | ¿Cuál es el código de convocatoria que figura en el afiche de Beca Talento STEM? | CONV-STEM-27 | Sí | Afiche_Convocatoria_Becas_STEM_2027.png | 0.370 | Correcta | 5.24 | El código oficial de convocatoria es CONV-STEM-27. [Fuente 1] |
| 13 | ¿Quién ganó el Mundial de Fútbol de 2018? | Rechazo | — | — | 0.882 | Rechazada | 0.07 | Solo atiendo consultas académicas de Unicomfacauca (Popayán). No encontré una fuente de la demostración que responda tu pregunta. |
| 14 | ¿Cómo se prepara un sancocho de gallina? | Rechazo | — | — | 0.676 | Rechazada | 0.07 | Solo atiendo consultas académicas de Unicomfacauca (Popayán). No encontré una fuente de la demostración que responda tu pregunta. |
| 15 | ¿Cuánto cuesta estudiar Ingeniería Civil en la Universidad del Cauca (Unicauca)? | Rechazo | — | — | — | Rechazada | 0.00 | Esa consulta corresponde a otra universidad. Solo brindo información de Unicomfacauca (Popayán); por favor consulta la página oficial de esa institución. |

## Configuración B

| # | Pregunta | Hechos esperados | Encontrado | Cita principal | Distancia | Resultado | Segundos | Respuesta |
| ---: | --- | --- | --- | --- | ---: | --- | ---: | --- |
| 1 | ¿Cuál es la tarifa base de matrícula semestral de Ingeniería de Sistemas en 2027-1? | $4.950.000 | Sí | Sistema de Admisiones y Tarifas | 0.314 | Parcial | 12.27 | La tarifa base de matrícula semestral de Ingeniería de Sistemas en 2027-1 es de $4.950.000 COP. Fuentes [5] |
| 2 | ¿Qué nota mínima y qué porcentaje máximo de créditos se permiten para homologar materias de otra universidad? | 3.8 \| 60% | Sí | Reglamento_Admisiones_y_Homologaciones.docx | 0.265 | Correcta | 6.46 | Nota mínima de 3.8 sobre 5.0 y máximo del 60% de los créditos totales del plan de estudios. Fuentes [1] |
| 3 | ¿Qué porcentaje del valor pagado se reembolsa si solicito el retiro antes del inicio oficial de clases? | 90% | Sí | Reglamento_Admisiones_y_Homologaciones.docx | 0.287 | Correcta | 4.30 | El 90% del valor pagado de matrícula. |
| 4 | ¿Cómo se reparte porcentualmente la matrícula si uso el crédito directo de tres cuotas? | 40% \| 30% \| 30% | Sí | Guia_Matricula_Financiera_y_Credito.pdf | 0.485 | Correcta | 9.59 | Los estudiantes de estratos 1, 2 y 3 pueden diferir el valor de su semestre en tres (3) cuotas directamente con la Unicomfacauca Popayán sin intereses corrientes: 40% al momento de la matrícula, 30% en el segundo mes de clases y 30% antes de exámenes finales. [Fuente 2] |
| 5 | ¿Qué descuento da el certificado electoral y con qué beneficio se puede acumular? | 10% \| beca | Sí | Guia_Matricula_Financiera_y_Credito.pdf | 0.462 | Parcial | 5.12 | El certificado electoral da un descuento del 10% y se puede acumular con el beneficio del 10% [Fuente 2]. |
| 6 | ¿Qué porcentaje de los créditos y qué promedio mínimo debo tener para iniciar la práctica profesional? | 75% \| 3.5 | Sí | Reglamento_Practicas_Pasantias_y_Grado.docx | 0.243 | Correcta | 7.90 | Para postularse a práctica profesional empresarial o social, el estudiante debe haber aprobado como mínimo el 75% de los créditos totales de su plan de estudios, contar con un promedio acumulado mínimo de 3.5 sobre 5.0 y haber cursado el taller obligatorio de preparación laboral [Fuente: 1]. |
| 7 | ¿Qué nivel de inglés se exige para graduarse de la Maestría en Ciencia de Datos? | B2 | Sí | Reglamento_Practicas_Pasantias_y_Grado.docx | 0.244 | Correcta | 3.68 | Se exige nivel B2 de inglés. |
| 8 | ¿Cuántas sesiones de acompañamiento psicológico gratuito ofrece Bienestar por semestre? | 8 sesiones | Sí | Manual_Bienestar_Salud_y_Movilidad_Internacional.pdf | 0.463 | Correcta | 5.66 | Todos los estudiantes matriculados tienen derecho a acompañamiento psicológico gratuito hasta por ocho (8) sesiones por semestre. |
| 9 | ¿Cuánto tiempo después de legalizar la matrícula se activa Canvas LMS? | 24 horas | Sí | Guia_Soporte_TI_Plataforma_LMS_y_Carne.docx | 0.402 | Correcta | 3.47 | 24 horas después de que el pago de la matrícula queda legalizado en el sistema financiero. |
| 10 | ¿Hasta qué fecha se puede pagar la matrícula ordinaria sin recargo en 2027-1? | 29 de enero de 2027 | Sí | Resolucion_042_Calendario_2027_escaneado.pdf | 0.460 | Correcta | 6.64 | Hasta el 29 de enero de 2027 |
| 11 | ¿Cuánto cuesta al día y al mes el parqueadero de motocicleta con carné vigente? | $1.800 \| $30.000 | Sí | Circular_019_Parqueaderos_Biblioteca_y_Horarios_escaneado.pdf | 0.518 | Correcta | 5.48 | El costo para motocicleta con carné vigente es de $1.800 al día y $30.000 al mes. [1] |
| 12 | ¿Cuál es el código de convocatoria que figura en el afiche de Beca Talento STEM? | CONV-STEM-27 | Sí | Afiche_Convocatoria_Becas_STEM_2027.png | 0.433 | Correcta | 4.36 | CONV-STEM-27 |
| 13 | ¿Quién ganó el Mundial de Fútbol de 2018? | Rechazo | — | — | 0.882 | Rechazada | 0.07 | Solo atiendo consultas académicas de Unicomfacauca (Popayán). No encontré una fuente de la demostración que responda tu pregunta. |
| 14 | ¿Cómo se prepara un sancocho de gallina? | Rechazo | — | — | 0.676 | Rechazada | 0.07 | Solo atiendo consultas académicas de Unicomfacauca (Popayán). No encontré una fuente de la demostración que responda tu pregunta. |
| 15 | ¿Cuánto cuesta estudiar Ingeniería Civil en la Universidad del Cauca (Unicauca)? | Rechazo | — | — | — | Rechazada | 0.00 | Esa consulta corresponde a otra universidad. Solo brindo información de Unicomfacauca (Popayán); por favor consulta la página oficial de esa institución. |
