-- 1. Documentos más citados
SELECT documento_citado, COUNT(*) AS veces_citado
FROM public.conversaciones
WHERE respondida AND documento_citado IS NOT NULL
GROUP BY documento_citado
ORDER BY veces_citado DESC, documento_citado;

-- 2. Porcentaje de preguntas sin respuesta por día en Colombia
SELECT DATE(fecha_hora AT TIME ZONE 'America/Bogota') AS fecha,
       COUNT(*) AS total_preguntas,
       COUNT(*) FILTER (WHERE NOT respondida) AS sin_respuesta,
       ROUND(100.0 * COUNT(*) FILTER (WHERE NOT respondida) / COUNT(*), 2) AS porcentaje
FROM public.conversaciones
GROUP BY fecha
ORDER BY fecha;

-- 3. Preguntas sin respuesta
SELECT fecha_hora AT TIME ZONE 'America/Bogota' AS fecha_hora_bogota, pregunta
FROM public.conversaciones
WHERE respondida = FALSE
ORDER BY fecha_hora, id;
