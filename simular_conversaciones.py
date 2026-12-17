"""Procesa 30 preguntas con UniBot y las guarda en PostgreSQL como demostración."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import psycopg

from config import DATABASE_URL
from rag.base_vectorial import abrir_coleccion
from rag.conversaciones_pg import (
    bloquear_conversaciones_demo,
    contar_conversaciones_demo,
    guardar_conversacion,
)
from rag.responder import responder_completo

PREGUNTAS_POR_PERSONA = (
    (
        "¿Cuánto cuesta el semestre de Ingeniería de Datos e IA en Popayán?",
        "¿Qué documentos piden para inscribirme a un pregrado?",
        "¿Qué día se publican los resultados de admisión, según la Resolución 042?",
        "¿Cuánto cobran por cada día de retraso al devolver un libro de la biblioteca?",
        "¿Qué nota se necesita para aprobar la validación por suficiencia?",
        "¿Cuál es la receta para hacer arepas con queso?",
    ),
    (
        "¿Qué posgrados virtuales cuestan menos de $6.500.000?",
        "¿Qué porcentaje de descuento tiene la Beca Excelencia Académica?",
        "¿Cuál es el costo semestral de Tecnología en Desarrollo de Software?",
        "¿Cuánto cuesta el parqueadero mensual para un automóvil según la Circular 019?",
        "¿Qué nivel de inglés debe acreditar un estudiante de pregrado para graduarse?",
        "¿Dónde se realiza la matrícula de Ingeniería Civil en la Universidad del Cauca?",
    ),
    (
        "Simula Ingeniería de Datos e IA en tres cuotas con Beca Excelencia y certificado electoral.",
        "¿Cuál es el valor de los derechos de grado según la Resolución 042?",
        "¿Qué edad máxima pueden tener las materias que quiero homologar?",
        "¿Canvas LMS se activa cuando pago la matrícula o tengo que pedir el acceso?",
        "¿Qué países aparecen como destinos de intercambio internacional?",
        "¿Quién pintó La noche estrellada?",
    ),
    (
        "¿Cuántos créditos tiene Ingeniería de Sistemas?",
        "¿En qué fecha comienzan las clases de 2027-1 según la Resolución 042?",
        "¿Qué código de formulario aparece para solicitar una beca en la Resolución 042?",
        "¿Cuál es el valor del almuerzo subsidiado para estudiantes?",
        "¿Me cobran por usar el biciparqueadero según la Circular 019?",
        "¿Cuándo comienza el semestre en la Universidad del Valle?",
    ),
    (
        "¿Cuál es el valor de la matrícula semestral de Contaduría Pública?",
        "¿Qué promedio debo tener para iniciar una práctica profesional?",
        "¿Cuánto tiempo puedo usar un portátil prestado en la biblioteca?",
        "¿Cómo se distribuyen los pagos del crédito directo de matrícula?",
        "¿Cuánto tiempo dura el diplomado de profundización como opción de grado?",
        "¿Cuánto vale la entrada a un concierto en Bogotá?",
    ),
)


def main() -> None:
    if not DATABASE_URL:
        raise SystemExit("Configure DATABASE_URL en .env.")
    with psycopg.connect(DATABASE_URL, connect_timeout=4, prepare_threshold=None) as conexion:
        existentes = contar_conversaciones_demo(conexion)
    if existentes:
        print(f"Ya hay {existentes} registros de demostración en PostgreSQL.")
        return
    if not abrir_coleccion().count():
        raise SystemExit("El corpus no está indexado. Ejecute primero python indexar.py.")

    total = sum(map(len, PREGUNTAS_POR_PERSONA))
    ahora = datetime.now(ZoneInfo("America/Bogota"))
    lote = []
    for persona, preguntas in enumerate(PREGUNTAS_POR_PERSONA, start=1):
        for pregunta in preguntas:
            indice = len(lote)
            print(f"[{indice + 1}/{total}] Participante simulado {persona} · {pregunta}")
            respuesta = responder_completo(pregunta, canal="demostracion")
            fecha = ahora - timedelta(days=2 - indice // 10)
            lote.append((persona, pregunta, respuesta, fecha))

    with psycopg.connect(DATABASE_URL, connect_timeout=4, prepare_threshold=None) as conexion:
        conexion.execute("SET TRANSACTION READ WRITE")
        bloquear_conversaciones_demo(conexion)
        if contar_conversaciones_demo(conexion):
            print("Otra ejecución ya guardó el lote de demostración.")
            return
        for persona, pregunta, respuesta, fecha in lote:
            guardar_conversacion(
                persona, pregunta, respuesta, fecha_hora=fecha,
                demostracion=True, conexion=conexion,
            )

    respondidas = sum(respuesta["respondida"] for _, _, respuesta, _ in lote)
    print(f"Guardadas {len(lote)} preguntas de {len(PREGUNTAS_POR_PERSONA)} participantes simulados.")
    print(f"{respondidas} con respuesta y {len(lote) - respondidas} sin respuesta.")
    print("Las fechas de demostración se reparten en tres días de la zona America/Bogota.")


if __name__ == "__main__":
    main()
