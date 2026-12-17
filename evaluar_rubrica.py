"""Compara tamaños 650 y 1000 con el mismo corpus y sin grabar conversaciones."""
import csv
import re
from collections import Counter
from pathlib import Path
from statistics import mean

from config import DISTANCIA_MAXIMA, FRAGMENTOS_A_RECUPERAR, MODELO_EMBEDDINGS, MODELO_LLM
from indexar import indexar, preparar_corpus
from rag.consultas_dw import sin_tildes
from rag.responder import responder_completo
from rag.vectorizar import vectorizar

CARPETA = Path(__file__).resolve().parent / "evaluacion"
CONFIGURACIONES = {"A": 650, "B": 1000}


def cargar_preguntas() -> list[dict]:
    with (CARPETA / "preguntas_prueba.csv").open(encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames != ["pregunta", "respuesta_esperada", "documento_esperado"]:
            raise ValueError("La cabecera del CSV debe seguir la rúbrica.")
        casos = list(lector)
    rechazos = sum(caso["documento_esperado"] == "RECHAZO" for caso in casos)
    if len(casos) != 15 or rechazos != 3:
        raise ValueError("La evaluación requiere 12 preguntas documentales y 3 fuera de tema.")
    return casos


def _normalizar(texto: str) -> str:
    texto = sin_tildes(texto)
    texto = re.sub(r"(?<=\d)[.,\u00a0 ](?=\d{3}\b)", "", texto)
    texto = re.sub(r"(?<=\d),(?=\d)", ".", texto)
    texto = re.sub(r"\s*%", "%", texto)
    texto = re.sub(r"\bocho\b", "8", texto)
    texto = re.sub(r"\bveinticuatro\b", "24", texto)
    texto = re.sub(r"(?<=\d)\)(?=\s+[a-z])", "", texto)
    return " ".join(texto.split())


def _cobertura(respuesta: str, esperada: str) -> tuple[int, int]:
    hechos = Counter(_normalizar(hecho).lstrip("$") for hecho in esperada.split("|"))
    texto = _normalizar(respuesta)
    aciertos = 0
    for hecho, cantidad in hechos.items():
        patron = rf"(?<!\w){re.escape(hecho)}(?!\w)"
        if hecho == "beca":
            patron = r"\bbecas?\b"
        apariciones = len(re.findall(patron, texto))
        if cantidad == 2 and apariciones == 1 and re.search(
            rf"\b(?:cada una|cada cuota|las dos|las otras dos|segunda y tercera)\b", texto
        ):
            apariciones = 2
        aciertos += min(cantidad, apariciones)
    return aciertos, sum(hechos.values())


def evaluar(casos: list[dict]) -> list[dict]:
    filas = []
    # Igualar el arranque del modelo de embeddings después de reconstruir cada colección.
    vectorizar(["Consulta académica de Unicomfacauca Popayán"])
    for numero, caso in enumerate(casos, start=1):
        resultado = responder_completo(caso["pregunta"], canal="evaluacion")
        documento = caso["documento_esperado"]
        if documento == "RECHAZO":
            categoria = "Aceptada" if resultado["respondida"] else "Rechazada"
        else:
            aciertos, total = _cobertura(resultado["respuesta"], caso["respuesta_esperada"])
            if resultado["respondida"] and aciertos == total:
                categoria = "Correcta" if resultado["documento_citado"] == documento else "Parcial"
            elif resultado["respondida"] and aciertos:
                categoria = "Parcial"
            else:
                categoria = "Incorrecta"
        filas.append({
            **caso, **resultado, "categoria": categoria,
            "encontrado": documento in resultado["documentos_recuperados"],
        })
        print(f"  {numero:2d}. {categoria:10s} {resultado['latencia_seg']:6.2f} s · {resultado['documento_citado'] or '—'}")
    return filas


def resumir(filas: list[dict]) -> dict:
    conteo = Counter(fila["categoria"] for fila in filas)
    return {
        "encontrados": sum(fila["encontrado"] for fila in filas),
        "correctas": conteo["Correcta"],
        "parciales": conteo["Parcial"],
        "incorrectas": conteo["Incorrecta"],
        "rechazos": conteo["Rechazada"],
        "promedio": mean(fila["latencia_seg"] for fila in filas),
    }


def _celda(valor) -> str:
    return str(valor).replace("|", r"\|").replace("\n", " ") if valor is not None else "—"


def escribir_resultados(evaluaciones: dict, ganador: str, corpus: list[dict]) -> None:
    resumenes = {letra: resumir(filas) for letra, filas in evaluaciones.items()}
    gemma = sum(b.get("motor_ocr") == "gemma3:4b" for b in corpus)
    texto = [
        "# Evaluación de UniBot — Unicomfacauca Popayán", "",
        f"Se usaron las [15 preguntas](preguntas_prueba.csv), {MODELO_EMBEDDINGS}, {MODELO_LLM}, "
        f"{FRAGMENTOS_A_RECUPERAR} fragmentos recuperados y distancia coseno máxima {DISTANCIA_MAXIMA}. "
        f"Ambas indexaciones usaron las mismas transcripciones. Gemma 3 leyó {gemma} bloques de imágenes o escaneados.",
        "",
        "Se cuenta un documento encontrado si aparece entre las fuentes recuperadas dentro del umbral. "
        "Una respuesta es correcta si contiene todos los hechos esperados y cita el documento esperado como fuente principal. "
        "Es parcial si contiene parte de los hechos o si todos están presentes con otra fuente principal. "
        "La revisión automática verifica coincidencias de cifras, fechas y palabras clave del CSV. "
        "El tiempo promedio abarca las 15 preguntas y excluye la indexación.", "",
        "| Configuración | Tamaño (caracteres) | Documentos encontrados | Correctas | Parciales | Incorrectas | Rechazos | Tiempo promedio |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for letra, r in resumenes.items():
        texto.append(
            f"| {letra} | {CONFIGURACIONES[letra]} | {r['encontrados']}/12 | {r['correctas']} | "
            f"{r['parciales']} | {r['incorrectas']} | {r['rechazos']}/3 | {r['promedio']:.2f} s |"
        )
    alternativa = next(letra for letra in resumenes if letra != ganador)
    r = resumenes[ganador]
    otro = resumenes[alternativa]
    if r["rechazos"] > otro["rechazos"]:
        razon = f"Rechazó {r['rechazos']} de las 3 consultas fuera de tema, frente a {otro['rechazos']}."
    elif r["correctas"] > otro["correctas"]:
        razon = f"Respondió correctamente {r['correctas']} preguntas, frente a {otro['correctas']}."
    elif r["encontrados"] > otro["encontrados"]:
        razon = f"Encontró {r['encontrados']} documentos esperados, frente a {otro['encontrados']}."
    elif r["parciales"] > otro["parciales"]:
        razon = f"Produjo {r['parciales']} respuestas parciales, frente a {otro['parciales']}."
    else:
        razon = (
            f"Las métricas de calidad empataron. Su tiempo medio fue {r['promedio']:.2f} s "
            f"frente a {otro['promedio']:.2f} s."
        )
    texto += [
        "", f"Se eligió **{ganador} ({CONFIGURACIONES[ganador]} caracteres)**. {razon} "
        "La selección prioriza rechazos, respuestas correctas, documentos encontrados, respuestas parciales y menor latencia, en ese orden.",
        "",
    ]
    for letra, filas in evaluaciones.items():
        texto += [
            f"## Configuración {letra}", "",
            "| # | Pregunta | Hechos esperados | Encontrado | Cita principal | Distancia | Resultado | Segundos | Respuesta |",
            "| ---: | --- | --- | --- | --- | ---: | --- | ---: | --- |",
        ]
        for numero, fila in enumerate(filas, start=1):
            distancia = fila["distancia"]
            datos = [
                numero, fila["pregunta"], fila["respuesta_esperada"],
                "—" if fila["documento_esperado"] == "RECHAZO" else ("Sí" if fila["encontrado"] else "No"),
                fila["documento_citado"], f"{distancia:.3f}" if distancia is not None else None,
                fila["categoria"], f"{fila['latencia_seg']:.2f}", fila["respuesta"],
            ]
            texto.append("| " + " | ".join(map(_celda, datos)) + " |")
        texto.append("")
    (CARPETA / "resultados.md").write_text("\n".join(texto), encoding="utf-8")


def main() -> None:
    casos = cargar_preguntas()
    corpus = preparar_corpus()
    evaluaciones = {}
    for letra, tamano in CONFIGURACIONES.items():
        print(f"Configuración {letra} · {tamano} caracteres")
        indexar(corpus, tamano)
        evaluaciones[letra] = evaluar(casos)

    def prioridad(letra):
        r = resumir(evaluaciones[letra])
        return r["rechazos"], r["correctas"], r["encontrados"], r["parciales"], -r["promedio"]

    ganador = max(evaluaciones, key=prioridad)
    print(f"Reindexando la configuración ganadora {ganador}.")
    indexar(corpus, CONFIGURACIONES[ganador])
    escribir_resultados(evaluaciones, ganador, corpus)
    print(f"Resultados escritos en {CARPETA / 'resultados.md'}.")
    if resumir(evaluaciones[ganador])["rechazos"] != 3:
        raise SystemExit("La configuración ganadora no rechazó las tres preguntas fuera de tema.")


if __name__ == "__main__":
    main()
