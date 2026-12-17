"""Paso 2. Partir los bloques en fragmentos pequeños, con metadatos y corte seguro.

Corrige el desborde de líneas largas: si un párrafo supera TAMANO_FRAGMENTO,
se divide en oraciones o palabras sin superar el tamaño objetivo.

Prueba:  python -m rag.fragmentar
"""
import re

from config import TAMANO_FRAGMENTO
from rag.extraer import extraer_documentos


def nombre_legible(archivo: str) -> str:
    """'Resolucion_042_Calendario_2027_escaneado.pdf' -> 'Resolucion 042 Calendario 2027 escaneado'."""
    return archivo.rsplit(".", 1)[0].replace("_", " ")


def _dividir_linea_larga(linea: str, tamano: int) -> list[str]:
    """Parte una línea que excede `tamano` respetando oraciones o palabras."""
    if len(linea) <= tamano:
        return [linea]

    oraciones = re.split(r"(?<=[.!?])\s+", linea)
    partes: list[str] = []
    actual = ""

    for oracion in oraciones:
        if len(oracion) > tamano:
            if actual:
                partes.append(actual.strip())
                actual = ""
            # Corte por palabras si una sola oración excede el límite
            for palabra in oracion.split():
                if actual and len(actual) + 1 + len(palabra) > tamano:
                    partes.append(actual.strip())
                    actual = palabra
                else:
                    actual = f"{actual} {palabra}".strip()
        elif actual and len(actual) + 1 + len(oracion) > tamano:
            partes.append(actual.strip())
            actual = oracion
        else:
            actual = f"{actual} {oracion}".strip()

    if actual.strip():
        partes.append(actual.strip())
    return partes


def fragmentar(bloques: list[dict], tamano: int = TAMANO_FRAGMENTO) -> list[dict]:
    """Acumula líneas hasta llegar al tamaño máximo y corta fragmentos con solapamiento."""
    fragmentos = []
    for bloque in bloques:
        encabezado = f"[{nombre_legible(bloque['documento'])} - {bloque['ubicacion']}]\n"
        limite_cuerpo = max(180, tamano - len(encabezado))
        lineas_brutas = [l.strip() for l in bloque["texto"].splitlines() if l.strip()]
        lineas: list[str] = []
        for l in lineas_brutas:
            lineas.extend(_dividir_linea_larga(l, limite_cuerpo))

        actual = ""
        for linea in lineas:
            if actual and len(actual) + len(linea) + 1 > limite_cuerpo:
                fragmentos.append(crear(bloque, encabezado + actual, len(fragmentos)))
                solape = ultima_linea(actual)
                actual = solape if len(solape) + len(linea) + 1 <= limite_cuerpo else ""
            actual += linea + "\n"
        if actual.strip():
            fragmentos.append(crear(bloque, encabezado + actual, len(fragmentos)))
    return fragmentos


def ultima_linea(texto: str) -> str:
    """Devuelve la última línea del texto para conservar continuidad semántica."""
    return texto.strip().splitlines()[-1] + "\n"


def crear(bloque: dict, texto: str, numero: int) -> dict:
    return {
        "id": f"frag-{numero:04d}",
        "documento": bloque["documento"],
        "ubicacion": bloque["ubicacion"],
        "metodo": bloque.get("metodo", "digital"),
        "motor_ocr": bloque.get("motor_ocr"),
        "texto": texto.strip(),
    }


if __name__ == "__main__":
    fragmentos = fragmentar(extraer_documentos())
    tamanos = [len(f["texto"]) for f in fragmentos]
    print(f"\n{len(fragmentos)} fragmentos · entre {min(tamanos)} y {max(tamanos)} caracteres\n")
    for f in fragmentos[:3]:
        print(f"--- {f['id']} ({f['metodo']}) ---")
        print(f["texto"], "\n")
