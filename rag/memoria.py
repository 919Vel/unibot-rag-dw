"""Memoria corta de conversación por usuario/sesión para preguntas de seguimiento.

Guarda los últimos N turnos en memoria RAM (sin persistir datos personales)
con expiración automática por inactividad. Permite que preguntas cortas como
"¿Y cuántos cupos quedan?" o "¿Y en Campus Norte?" hereden el tema del turno previo.
"""
from collections import defaultdict, deque
import re
import threading
import time
import unicodedata


def _norm(texto: str) -> str:
    sep = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sep if not unicodedata.combining(c))


_INICIOS_SEGUIMIENTO = (
    "y ", "¿y ", "y cuanto", "y cuantos", "y cuales", "y en ", "y con ", "y si ",
    "tambien", "ademas", "cuantos cupos", "cuanto queda", "en cuotas", "y las cuotas",
    "y los requisitos", "que requisitos", "aplica", "cual es", "donde",
)

_PRONOMBRES_SEGUIMIENTO = {
    "ese", "esa", "esos", "esas", "esto", "esta", "ahi", "alli", "mismo", "misma",
    "cuotas", "cupos", "beca", "descuento", "requisitos", "horario", "horarios",
}


class MemoriaConversacion:
    """Historial deslizante por usuario con TTL (tiempo de vida en segundos)."""

    def __init__(self, max_turnos: int = 3, ttl_segundos: int = 1800):
        self.max_turnos = max_turnos
        self.ttl_segundos = ttl_segundos
        self._sesiones: dict[str, deque[dict]] = defaultdict(lambda: deque(maxlen=max_turnos))
        self._lock = threading.Lock()

    def _clave(self, session_id: str | int) -> str:
        return str(session_id)

    def obtener_turnos(self, session_id: str | int | None) -> list[dict]:
        if session_id is None:
            return []
        ahora = time.monotonic()
        clave = self._clave(session_id)
        with self._lock:
            cola = self._sesiones[clave]
            vigentes = [t for t in cola if (ahora - t["ts"]) <= self.ttl_segundos]
            if len(vigentes) != len(cola):
                cola.clear()
                cola.extend(vigentes)
            return list(cola)

    def registrar_turno(self, session_id: str | int | None, pregunta: str, respuesta: str) -> None:
        if session_id is None:
            return
        clave = self._clave(session_id)
        with self._lock:
            self._sesiones[clave].append({
                "pregunta": pregunta.strip()[:300],
                "respuesta": respuesta.strip()[:450],
                "ts": time.monotonic(),
            })

    def limpiar(self, session_id: str | int | None) -> None:
        if session_id is None:
            return
        clave = self._clave(session_id)
        with self._lock:
            self._sesiones.pop(clave, None)

    def es_pregunta_seguimiento(self, pregunta_actual: str) -> bool:
        norm = _norm(pregunta_actual).strip()
        palabras = re.findall(r"[a-z0-9]+", norm)
        if not palabras:
            return False
        if any(norm.startswith(pref) for pref in _INICIOS_SEGUIMIENTO):
            return True
        if len(palabras) <= 7 and (set(palabras) & _PRONOMBRES_SEGUIMIENTO):
            return True
        return False

    def reescribir_consulta_con_contexto(
        self, session_id: str | int | None, pregunta_actual: str
    ) -> str:
        """Combina la pregunta previa con una pregunta de seguimiento para mejorar búsqueda BD/RAG."""
        turnos = self.obtener_turnos(session_id)
        if not turnos:
            return pregunta_actual
        if not self.es_pregunta_seguimiento(pregunta_actual):
            return pregunta_actual
        previa = turnos[-1]["pregunta"]
        return f"{previa} — Seguimiento: {pregunta_actual}"

    def formatear_historial_texto(self, session_id: str | int | None) -> str:
        """Formatea los últimos turnos para dar continuidad al modelo de lenguaje."""
        turnos = self.obtener_turnos(session_id)
        if not turnos:
            return ""
        lineas = ["HISTORIAL RECIENTE DE ESTA CONVERSACIÓN:"]
        for i, t in enumerate(turnos, start=1):
            lineas.append(f"Turno {i} - Usuario: {t['pregunta']}")
            lineas.append(f"Turno {i} - UniBot: {t['respuesta']}")
        return "\n".join(lineas)


# Instancia compartida por consola y bot de Telegram
MEMORIA = MemoriaConversacion(max_turnos=3, ttl_segundos=1800)
