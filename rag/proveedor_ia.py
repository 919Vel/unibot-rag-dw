"""Adaptador multi-proveedor de IA para UniBot (Ollama local, Google Gemini API y Groq API).

Permite ejecutar exactamente el mismo código:
  - En local (por defecto): PROVEEDOR_EMBEDDINGS=ollama, PROVEEDOR_LLM=ollama
  - En VPS Opción 1 (todo Gemini Free Tier): PROVEEDOR_EMBEDDINGS=gemini, PROVEEDOR_LLM=gemini
  - En VPS Opción 2 (híbrido): PROVEEDOR_EMBEDDINGS=ollama, PROVEEDOR_LLM=groq (o gemini)
"""
from typing import Any

import ollama
import requests

from config import (
    DIMENSIONES_EMBEDDINGS,
    GEMINI_API_KEY,
    GROQ_API_KEY,
    GROQ_BASE_URL,
    MODELO_EMBEDDINGS,
    MODELO_LLM,
    PROVEEDOR_EMBEDDINGS,
    PROVEEDOR_LLM,
)

_CLIENTE_GEMINI: Any = None
_LOTE_MAX_GEMINI_EMBED = 100


def _obtener_cliente_gemini():
    """Inicializa el cliente oficial google-genai de forma perezosa."""
    global _CLIENTE_GEMINI
    if not GEMINI_API_KEY:
        raise ValueError(
            "Falta GEMINI_API_KEY en .env para usar el proveedor 'gemini'."
        )
    if _CLIENTE_GEMINI is None:
        from google import genai

        _CLIENTE_GEMINI = genai.Client(api_key=GEMINI_API_KEY)
    return _CLIENTE_GEMINI


def generar_embeddings(
    textos: list[str],
    modelo: str | None = None,
    proveedor: str | None = None,
) -> list[list[float]]:
    """Convierte una lista de textos en vectores usando Ollama o Gemini API."""
    prov = (proveedor or PROVEEDOR_EMBEDDINGS).strip().lower()
    mod = modelo or MODELO_EMBEDDINGS

    if prov == "ollama":
        respuesta = ollama.embed(model=mod, input=textos)
        return respuesta.embeddings

    if prov == "gemini":
        from google.genai import types

        cliente = _obtener_cliente_gemini()
        vectores: list[list[float]] = []
        for i in range(0, len(textos), _LOTE_MAX_GEMINI_EMBED):
            lote = textos[i : i + _LOTE_MAX_GEMINI_EMBED]
            # En gemini-embedding-2 una lista plana de str agrega todo en 1 vector;
            # envolver cada texto en types.Content devuelve 1 vector por elemento.
            contenidos = [
                types.Content(parts=[types.Part.from_text(text=t)])
                for t in lote
            ]
            resp = cliente.models.embed_content(
                model=mod,
                contents=contenidos,
                config=types.EmbedContentConfig(
                    output_dimensionality=DIMENSIONES_EMBEDDINGS,
                ),
            )
            vectores.extend(list(item.values) for item in resp.embeddings)
        return vectores

    raise ValueError(
        f"PROVEEDOR_EMBEDDINGS no soportado: '{prov}'. Use 'ollama' o 'gemini'."
    )


def _soporta_temperature_gemini(modelo: str) -> bool:
    """Gemini 3.5 Flash-Lite, 3.6+ y Gemini 4 deprecan `temperature`."""
    mod = modelo.lower()
    return "gemini-1." in mod or "gemini-2." in mod


def generar_respuesta_json(
    instrucciones: str,
    prompt_usuario: str,
    formato_json: dict,
    modelo: str | None = None,
    proveedor: str | None = None,
) -> str:
    """Genera una respuesta JSON estructurada usando Ollama, Gemini API o Groq API."""
    prov = (proveedor or PROVEEDOR_LLM).strip().lower()
    mod = modelo or MODELO_LLM

    if prov == "ollama":
        salida = ollama.chat(
            model=mod,
            messages=[
                {"role": "system", "content": instrucciones},
                {"role": "user", "content": prompt_usuario},
            ],
            format=formato_json,
            options={"temperature": 0, "seed": 42, "num_predict": 400},
            think=False,
        )
        return salida.message.content or "{}"

    if prov == "gemini":
        from google.genai import types

        cliente = _obtener_cliente_gemini()
        cfg = {
            "system_instruction": instrucciones,
            "max_output_tokens": 500,
            "response_mime_type": "application/json",
            "response_json_schema": formato_json,
        }
        if _soporta_temperature_gemini(mod):
            cfg["temperature"] = 0
        resp = cliente.models.generate_content(
            model=mod,
            contents=prompt_usuario,
            config=types.GenerateContentConfig(**cfg),
        )
        return (resp.text or "{}").strip()

    if prov == "groq":
        if not GROQ_API_KEY:
            raise ValueError(
                "Falta GROQ_API_KEY en .env para usar el proveedor 'groq'."
            )
        instrucciones_json = (
            f"{instrucciones}\n"
            'Responde ÚNICAMENTE con un objeto JSON válido con las claves exactas '
            '"respuesta" (string) y "fuentes" (lista de enteros).'
        )
        resp = requests.post(
            f"{GROQ_BASE_URL.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": mod,
                "messages": [
                    {"role": "system", "content": instrucciones_json},
                    {"role": "user", "content": prompt_usuario},
                ],
                "temperature": 0,
                "max_tokens": 500,
                "response_format": {"type": "json_object"},
            },
            timeout=30,
        )
        resp.raise_for_status()
        cuerpo = resp.json()
        return (cuerpo["choices"][0]["message"]["content"] or "{}").strip()

    raise ValueError(
        f"PROVEEDOR_LLM no soportado: '{prov}'. Use 'ollama', 'gemini' o 'groq'."
    )


def transcribir_imagen_ia(
    img_bytes: bytes,
    instruccion: str,
    proveedor: str = "ollama",
    modelo: str = "gemma3:4b",
) -> str:
    """Transcribe texto y tablas de una imagen usando Ollama Vision (gemma3) o Gemini Vision."""
    prov = proveedor.strip().lower()

    if prov == "ollama":
        salida = ollama.chat(
            model=modelo,
            messages=[{
                "role": "user",
                "content": instruccion,
                "images": [img_bytes],
            }],
            options={"temperature": 0, "seed": 42, "num_predict": 2048},
            think=False,
        )
        return (salida.message.content or "").strip()

    if prov == "gemini":
        from google.genai import types

        cliente = _obtener_cliente_gemini()
        cfg = {"max_output_tokens": 2048}
        if _soporta_temperature_gemini(modelo):
            cfg["temperature"] = 0
        resp = cliente.models.generate_content(
            model=modelo,
            contents=[
                instruccion,
                types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
            ],
            config=types.GenerateContentConfig(**cfg),
        )
        return (resp.text or "").strip()

    raise ValueError(f"Proveedor de visión no soportado: '{prov}'.")
