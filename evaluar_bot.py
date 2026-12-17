"""Evaluación automática de calidad de UniBot (10 casos representativos).

Mide precisión frente a cifras y reglas esperadas, latencia promedio,
generación de gráficas visuales, memoria conversacional y calculadora financiera.

Uso:
    python evaluar_bot.py
"""
import unicodedata

from config import resumen_perfil_ia
from rag.memoria import MEMORIA
from rag.responder import responder_completo


def _norm(texto: str) -> str:
    sep = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sep if not unicodedata.combining(c))


CASOS = [
    {
        "nombre": "1. Tarifa puntual (BD)",
        "pregunta": "¿Cuánto cuesta el semestre de Ingeniería de Datos en Popayán?",
        "esperados": ["5.400.000"],
        "requiere_grafica": False,
        "session_id": "eval_1",
    },
    {
        "nombre": "2. Filtro presupuesto + Gráfica (BD)",
        "pregunta": "¿Qué posgrados virtuales cuestan menos de 6.500.000?",
        "esperados": ["analitica", "ciberseguridad"],
        "requiere_grafica": True,
        "session_id": "eval_2",
    },
    {
        "nombre": "3. Resumen por facultad + Gráfica (BD)",
        "pregunta": "Dame el resumen de matriculados por facultad",
        "esperados": ["ingenieria", "850"],
        "requiere_grafica": True,
        "session_id": "eval_3",
    },
    {
        "nombre": "4. Memoria multi-turno (seguimiento)",
        "pre_pregunta": "¿Cuánto cuesta Ingeniería de Sistemas en Popayán?",
        "pregunta": "¿Y cuántos cupos disponibles quedan?",
        "esperados": ["sistemas", "cupo"],
        "requiere_grafica": False,
        "session_id": "eval_mem",
    },
    {
        "nombre": "5. Calculadora cuotas + beca + electoral",
        "pregunta": "Simula en 3 cuotas Ingeniería de Datos en Popayán con Beca Excelencia y certificado electoral",
        "esperados": ["40%", "2.430.000"],
        "requiere_grafica": False,
        "session_id": "eval_5",
    },
    {
        "nombre": "6. Reglamento homologación (DOCX)",
        "pregunta": "¿Qué nota mínima y qué porcentaje máximo de créditos permiten para homologar materias de otra universidad?",
        "esperados": ["3.8", "60%"],
        "requiere_grafica": False,
        "session_id": "eval_6",
    },
    {
        "nombre": "7. Resolución 042 escaneada (OCR)",
        "pregunta": "¿Cuánto cuestan los derechos de grado según la Resolución 042?",
        "esperados": ["680.000"],
        "requiere_grafica": False,
        "session_id": "eval_7",
    },
    {
        "nombre": "8. Circular 019 escaneada (OCR)",
        "pregunta": "¿Cuánto vale el parqueadero de moto por día y hasta qué hora abre la biblioteca?",
        "esperados": ["1.800", "9:30"],
        "requiere_grafica": False,
        "session_id": "eval_8",
    },
    {
        "nombre": "9. Prácticas e inglés (DOCX nuevo)",
        "pregunta": "¿Qué porcentaje de créditos necesito para práctica profesional y qué nivel de inglés pide pregrado?",
        "esperados": ["75%", "b1"],
        "requiere_grafica": False,
        "session_id": "eval_9",
    },
    {
        "nombre": "10. Híbrida (BD + Resolución 042 OCR)",
        "pregunta": "¿Qué descuento tiene la Beca Excelencia y hasta qué fecha debo entregar documentos según la Resolución 042?",
        "esperados": ["50", "20 de enero"],
        "requiere_grafica": False,
        "session_id": "eval_10",
    },
]


def main() -> None:
    print(f"\n=== EVALUACIÓN AUTOMÁTICA DE UNIBOT (10 CASOS) ===")
    print(f"[{resumen_perfil_ia()}]\n")
    aciertos = 0
    graficas_ok = 0
    latencias: list[float] = []

    for caso in CASOS:
        sid = caso["session_id"]
        MEMORIA.limpiar(sid)
        if "pre_pregunta" in caso:
            responder_completo(
                caso["pre_pregunta"], session_id=sid, canal="evaluacion", usar_memoria=True
            )

        res = responder_completo(
            caso["pregunta"],
            session_id=sid,
            canal="evaluacion",
            usar_memoria=True if "pre_pregunta" in caso else None,
        )
        latencias.append(res["latencia_seg"])
        norm_resp = _norm(res["respuesta"])

        cumple_texto = all(_norm(e) in norm_resp for e in caso["esperados"])
        tiene_graf = res["imagen_png"] is not None
        cumple_graf = (not caso["requiere_grafica"]) or tiene_graf
        ok = cumple_texto and cumple_graf

        if ok:
            aciertos += 1
        if tiene_graf:
            graficas_ok += 1

        estado = "PASS" if ok else "FAIL"
        g_txt = "PNG" if tiene_graf else " - "
        print(f"[{estado}] {caso['nombre']:40s} | {res['latencia_seg']:4.1f}s | {g_txt}")
        if not ok:
            print(f"       Esperados: {caso['esperados']} (graf={caso['requiere_grafica']})")
            print(f"       Respuesta: {res['respuesta'][:220]}...")

    prom = sum(latencias) / len(latencias)
    print("\n" + "-" * 66)
    print(
        f"Resultado final: {aciertos}/{len(CASOS)} aciertos ({aciertos * 100 // len(CASOS)}%) | "
        f"Latencia promedio: {prom:.1f} s | Gráficas generadas: {graficas_ok}"
    )
    print("-" * 66 + "\n")


if __name__ == "__main__":
    main()
