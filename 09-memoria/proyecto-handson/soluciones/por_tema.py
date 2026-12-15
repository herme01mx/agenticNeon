"""Deduplicar memorias por TEMA, no solo por similitud.

similitud.py muestra que con nomic-embed-text "le escriban por WhatsApp" y "le escriban por correo" (opuestas)
se parecen más (0.85) que dos formas de decir lo mismo (0.65-0.81). Ningún umbral de coseno separa bien
"misma idea" de "idea contraria sobre lo mismo". La solución: el extractor asigna un tema de una lista cerrada, y
dentro de un tema la memoria nueva SUSTITUYE a la anterior (guardando de dónde vino); la similitud solo se usa
para buscar.
"""
from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from neon.memoria import Semantica

TEMAS = ("canal_contacto", "estilo_respuesta", "para_quien_compra", "ubicacion", "otro")


class Candidata(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tema: Literal[TEMAS]
    statement: str = Field(min_length=3, description="La preferencia o patrón, en tercera persona, una frase")
    confidence: float = Field(ge=0, le=1, description="0.9 si el cliente lo dijo explícitamente; 0.5 si se deduce")
    sensitivity: Literal["low", "high"] = Field(description="high: salud, religión, política, datos financieros")
    evidencia: str = Field(min_length=3, description="La frase literal del cliente que lo respalda")  # sin mínimo, "" es válido


class Extraccion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    memorias: list[Candidata]


def recordar_por_tema(sem: Semantica, user_id: str, c: Candidata, session_id: str) -> tuple[str, str]:
    """Devuelve (memory_id, que): nueva | confirmada | sustituida | descartada."""
    if c.confidence < sem.UMBRAL_CONFIANZA or c.sensitivity == "high":
        return "", "descartada"
    statement = f"[{c.tema}] {c.statement}"
    if c.tema != "otro":
        previas = [m for m in sem.inspeccionar(user_id) if m.statement.startswith(f"[{c.tema}]")]
        for m in previas:
            if m.statement == statement:                     # lo mismo, otra vez: se confirma
                fuentes = sorted(set(m.source_session_ids) | {session_id})
                with sem.db:
                    sem.db.execute("UPDATE memorias SET source_session_ids = ?, confidence = ? WHERE memory_id = ?",
                                   (json.dumps(fuentes), max(m.confidence, c.confidence), m.memory_id))
                return m.memory_id, "confirmada"
        if previas:
            for m in previas:
                sem.olvidar(m.memory_id)                     # lo nuevo sustituye a lo viejo sobre el mismo tema
            mid, _ = sem.recordar(user_id, statement, c.confidence, session_id)
            return mid, "sustituida"
    mid, que = sem.recordar(user_id, statement, c.confidence, session_id)
    return mid, que


# --- Lo que el código decide (después de medir: el 3B puso confidence=0.0 a todo y la diabetes en "estilo_respuesta") ---
import re
import unicodedata

def _plano(s: str) -> str:
    return " ".join(unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().split())

SENSIBLE = re.compile(r"\b(diabet\w*|glucosa|embaraz\w*|medicament\w*|enfermedad|terapia|religi\w*|"
                      r"iglesia|partido|deuda\w*|credito|nomina)\b")
CANAL = re.compile(r"\b(whatsapp|correo|e-?mail|telefono|llam\w+|sms|mensaje)\b")


def corregir_por_codigo(c: Candidata, mensaje: str) -> Candidata | None:
    """El modelo propone; el código fija lo que se puede comprobar. None = descartar sin más."""
    if not c.statement.strip() or not c.evidencia.strip():
        return None
    literal = _plano(c.evidencia) in _plano(mensaje)          # ¿la evidencia está de verdad en lo que dijo?
    texto = _plano(c.statement + " " + c.evidencia)
    return c.model_copy(update={
        "confidence": 0.9 if literal else 0.3,                 # inventada o parafraseada: no llega al umbral
        "sensitivity": "high" if SENSIBLE.search(texto) else c.sensitivity,
        "tema": "canal_contacto" if CANAL.search(texto) else c.tema,
    })
