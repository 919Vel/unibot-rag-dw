"""Conversar con UniBot en la consola (con memoria corta, calculadora y métricas).

Comandos en consola:
    nuevo     -> reinicia el historial de conversación
    metricas  -> muestra estadísticas de uso del bot
    salir     -> termina el programa

Uso:
    python preguntar.py
"""
from pathlib import Path

from config import resumen_perfil_ia
from rag.bitacora import resumen_metricas
from rag.memoria import MEMORIA
from rag.responder import responder_completo

SESSION_ID = "consola_local"

print("UniBot — Asistente Académico Unicomfacauca (Popayán).")
print(f"[{resumen_perfil_ia()}]")
print("Escribe tu pregunta ('nuevo' para reiniciar memoria, 'metricas' para estadísticas, 'salir' para terminar).\n")

while True:
    try:
        pregunta = input("Estudiante: ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if not pregunta or pregunta.lower() in {"salir", "exit", "chao"}:
        break
    if pregunta.lower() in {"nuevo", "/nuevo"}:
        MEMORIA.limpiar(SESSION_ID)
        print("\nUniBot: Conversación reiniciada.\n")
        continue
    if pregunta.lower() in {"metricas", "/metricas"}:
        print(f"\n{resumen_metricas()}\n")
        continue

    res = responder_completo(pregunta, session_id=SESSION_ID, canal="consola")
    print(f"\nUniBot: {res['respuesta']}")
    if res["imagen_png"]:
        ruta_img = Path("logs/ultima_grafica.png")
        ruta_img.parent.mkdir(exist_ok=True)
        ruta_img.write_bytes(res["imagen_png"])
        print(f"[Gráfica visual generada y guardada en {ruta_img}]")
    if res["fuentes"]:
        print("Fuentes:", " | ".join(res["fuentes"]))
    print()
