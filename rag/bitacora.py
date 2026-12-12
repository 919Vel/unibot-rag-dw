"""Bitácora ligera de métricas de uso del bot (sin almacenar datos personales).

Registra en logs/bitacora_consultas.jsonl qué fuente resolvió cada consulta,
si generó gráfica, si usó calculadora y el tiempo de respuesta en segundos.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import threading

RUTA_BITACORA = Path("logs/bitacora_consultas.jsonl")
_LOCK = threading.Lock()


def registrar_consulta(
    canal: str,
    tipo_fuente: str,
    con_grafica: bool,
    con_calculadora: bool,
    latencia_seg: float,
    ruta: Path = RUTA_BITACORA,
) -> None:
    """Agrega un evento anónimo de consulta al archivo JSONL."""
    evento = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "canal": canal,
        "tipo_fuente": tipo_fuente,
        "con_grafica": bool(con_grafica),
        "con_calculadora": bool(con_calculadora),
        "latencia_seg": round(float(latencia_seg), 2),
    }
    try:
        with _LOCK:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            with ruta.open("a", encoding="utf-8") as f:
                f.write(json.dumps(evento, ensure_ascii=False) + "\n")
    except OSError:
        pass


def resumen_metricas(ruta: Path = RUTA_BITACORA) -> str:
    """Genera un resumen legible para el comando /metricas."""
    if not ruta.exists():
        return "Aún no hay consultas registradas en la bitácora."

    eventos = []
    with _LOCK:
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            if not linea.strip():
                continue
            try:
                eventos.append(json.loads(linea))
            except json.JSONDecodeError:
                continue

    if not eventos:
        return "Aún no hay consultas registradas en la bitácora."

    conteo = Counter(e.get("tipo_fuente", "Otro") for e in eventos)
    graficas = sum(1 for e in eventos if e.get("con_grafica"))
    calculadoras = sum(1 for e in eventos if e.get("con_calculadora"))
    lat_prom = sum(float(e.get("latencia_seg", 0.0)) for e in eventos) / len(eventos)

    lineas = [
        "📈 Resumen de actividad de UniBot:",
        f"- Total de consultas atendidas: {len(eventos)}",
        f"- Solo Sistema de Admisiones y Tarifas: {conteo.get('Catálogo BD', 0)}",
        f"- Solo Documentos / Escaneados OCR: {conteo.get('Documentos/OCR', 0)}",
        f"- Consultas híbridas (Tarifas + Documentos): {conteo.get('Híbrida (BD + Docs)', 0)}",
        f"- Sin información disponible: {conteo.get('Sin información', 0)}",
        f"- Gráficas enviadas en chat: {graficas}",
        f"- Simulaciones financieras exactas: {calculadoras}",
        f"- Tiempo promedio de respuesta: {lat_prom:.1f} s",
    ]
    return "\n".join(lineas)
