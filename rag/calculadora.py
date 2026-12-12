"""Calculadora financiera determinística para matrícula, becas y cuotas sin interés.

Evita errores aritméticos de los modelos pequeños (3B/4B) al aplicar descuentos
institucionales, el 10% adicional por certificado electoral (Ley 403) y el Plan
de Pago Fraccionado en 3 cuotas al 0% de interés (40% / 30% / 30%).
"""
import re
import unicodedata

PALABRAS_CALCULADORA = {
    "cuota", "cuotas", "simula", "simular", "simulacion", "calcula", "calcular",
    "calculo", "financiar", "financiacion", "fraccionado", "diferir",
    "electoral", "votacion", "votar", "certificado",
}

FRASES_CALCULADORA = (
    "cuanto queda", "cuanto pagaria", "cuanto debo pagar", "cuanto me queda",
    "con beca", "con descuento", "en cuotas", "tres cuotas", "3 cuotas",
)


def _norm(texto: str) -> str:
    sep = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sep if not unicodedata.combining(c))


def _cop(valor: float) -> str:
    return "$" + f"{round(valor):,.0f}".replace(",", ".")


def requiere_calculadora(pregunta: str) -> bool:
    norm = _norm(pregunta)
    palabras = set(re.findall(r"[a-z0-9]+", norm))
    if PALABRAS_CALCULADORA & palabras:
        return True
    return any(frase in norm for frase in FRASES_CALCULADORA)


def calcular_simulacion_matricula(
    pregunta: str,
    filas_oferta: list[dict],
    filas_becas: list[dict] | None = None,
) -> str:
    """Genera un desglose exacto en COP cuando el usuario pide simular pagos o descuentos."""
    if not filas_oferta or not requiere_calculadora(pregunta):
        return ""

    norm = _norm(pregunta)
    fila = filas_oferta[0]
    valor_base = float(fila["valor_semestre_base_cop"])
    pct_beca = float(fila.get("porcentaje_descuento", 0.0))
    nombre_beca = fila.get("nombre_beca", "Matrícula Plena (Sin Beca)")

    # Si no venía filtrada una beca en la fila pero el usuario mencionó porcentaje o beca en filas_becas
    if pct_beca == 0.0 and filas_becas:
        for b in filas_becas:
            if float(b["porcentaje_descuento"]) > pct_beca:
                pct_beca = float(b["porcentaje_descuento"])
                nombre_beca = b["nombre_beca"]

    descuento_beca = round(valor_base * (pct_beca / 100.0))
    subtotal_tras_beca = valor_base - descuento_beca

    aplica_electoral = any(k in norm for k in ("electoral", "votacion", "votar", "ley 403"))
    descuento_electoral = round(subtotal_tras_beca * 0.10) if aplica_electoral else 0
    total_neto = subtotal_tras_beca - descuento_electoral

    # Plan de Pago Fraccionado Directo (0% interés): 40% / 30% / 30%
    cuota_1 = round(total_neto * 0.40)
    cuota_2 = round(total_neto * 0.30)
    cuota_3 = round(total_neto - cuota_1 - cuota_2)

    lineas = [
        "SIMULACIÓN FINANCIERA EXACTA (CALCULADORA OFICIAL):",
        f"- Programa: {fila['nombre_programa']} | Sede: {fila['ciudad']} ({fila['modalidad']} - {fila['jornada']}) | Periodo: {fila['codigo_periodo']}",
        f"- Valor matrícula base: {_cop(valor_base)}",
    ]
    if pct_beca > 0:
        lineas.append(f"- Beneficio aplicado: {nombre_beca} (-{pct_beca:.0f}% = -{_cop(descuento_beca)})")
        lineas.append(f"- Subtotal con beca: {_cop(subtotal_tras_beca)}")
    if aplica_electoral:
        lineas.append(f"- Descuento adicional certificado electoral Ley 403 (-10% acumulable = -{_cop(descuento_electoral)})")
    lineas.append(f"- VALOR TOTAL NETO A PAGAR: {_cop(total_neto)}")
    lineas.append(
        f"- Plan de Pago Fraccionado en 3 cuotas sin interés (estratos 1, 2 y 3 con codeudor): "
        f"Cuota 1 (40% al matricularse): {_cop(cuota_1)} | "
        f"Cuota 2 (30% mes 2): {_cop(cuota_2)} | "
        f"Cuota 3 (30% antes de finales): {_cop(cuota_3)}"
    )
    return "\n".join(lineas)
