"""Memoria del agente: cada tipo en su sitio (GEMINI.md, sección 9).

| Tipo                 | Aquí                      | Se recupera            |
|----------------------|---------------------------|------------------------|
| Estado de sesión     | dict en memoria (Sesion)  | lectura exacta         |
| Hechos estructurados | SQLite (Hechos)           | consulta por clave     |
| Comprensión semántica| SQLite + embeddings       | similitud (Semantica)  |
| Artefactos           | ficheros (Artefactos)     | referencia explícita   |

    sem = Semantica(Memorias("mem.db"), embebedor=EmbebedorOllama())
    sem.recordar("user-42", "Prefiere respuestas técnicas breves", 0.86, "session-7")
    sem.buscar("user-42", "¿cómo le gusta que le respondan?")
    sem.inspeccionar("user-42"); sem.corregir(mid, "..."); sem.olvidar(mid); sem.olvidar_usuario("user-42")

Reglas de escritura del documento que aplica el código: los hechos confirmados se escriben al momento; una
memoria semántica exige confianza suficiente; se guarda fuente, fecha, dueño, confianza y caducidad; las
duplicadas se fusionan; y el usuario puede ver, corregir y borrar lo suyo.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import sqlite3
import uuid
from dataclasses import dataclass
from pathlib import Path


class Sesion(dict):
    """Estado de la sesión actual: objetivo, resultados de herramientas. Muere con la sesión."""


class Memorias:
    """La base de datos de hechos y memorias semánticas (un fichero SQLite)."""

    def __init__(self, ruta: str = ":memory:"):
        self.db = sqlite3.connect(ruta)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS hechos (user_id TEXT, clave TEXT, valor TEXT, fuente TEXT, escrito TEXT,
                                             PRIMARY KEY (user_id, clave));
          CREATE TABLE IF NOT EXISTS memorias (memory_id TEXT PRIMARY KEY, user_id TEXT, statement TEXT,
              embedding TEXT, confidence REAL, source_session_ids TEXT, created_at TEXT, last_confirmed_at TEXT,
              expires_at TEXT, sensitivity TEXT);
        """)


class Hechos:
    """Hechos exactos (pedido, fecha, suscripción): se escriben de inmediato y se leen por clave."""

    def __init__(self, m: Memorias):
        self.db = m.db

    def escribir(self, user_id: str, clave: str, valor, fuente: str) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO hechos VALUES (?, ?, ?, ?, ?)",
                            (user_id, clave, json.dumps(valor, ensure_ascii=False), fuente, _ahora()))

    def leer(self, user_id: str, clave: str):
        f = self.db.execute("SELECT valor FROM hechos WHERE user_id = ? AND clave = ?", (user_id, clave)).fetchone()
        return json.loads(f[0]) if f else None

    def todos(self, user_id: str) -> dict:
        return {f["clave"]: json.loads(f["valor"])
                for f in self.db.execute("SELECT clave, valor FROM hechos WHERE user_id = ?", (user_id,))}


# --- embeddings ----------------------------------------------------------------------------------------------

class EmbebedorFalso:
    """Bolsa de palabras con hash: determinista y sin red, para las pruebas. No entiende sinónimos."""
    nombre = "falso"

    def __call__(self, textos: list[str], tipo: str = "documento") -> list[list[float]]:
        vecs = []
        for t in textos:
            v = [0.0] * 64
            for w in re.findall(r"\w+", t.lower()):
                if len(w) > 3:
                    v[int(hashlib.md5(w[:6].encode()).hexdigest(), 16) % 64] += 1.0
            vecs.append(v)
        return vecs


class EmbebedorOllama:
    """nomic-embed-text en Ollama, por la API compatible con OpenAI (/v1/embeddings)."""

    def __init__(self, modelo: str = "nomic-embed-text", url: str | None = None):
        import os
        from openai import OpenAI
        self.nombre = f"ollama:{modelo}"
        self.modelo = modelo
        self.cliente = OpenAI(base_url=url or os.environ.get("OLLAMA_URL", "http://localhost:11434/v1"),
                              api_key="ollama")

    def __call__(self, textos: list[str], tipo: str = "documento") -> list[list[float]]:
        # nomic-embed-text se entrenó con un prefijo que distingue lo que se guarda de lo que se busca
        prefijo = "search_query: " if tipo == "consulta" else "search_document: "
        r = self.cliente.embeddings.create(model=self.modelo, input=[prefijo + t for t in textos])
        return [d.embedding for d in r.data]


def coseno(a: list[float], b: list[float]) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


@dataclass
class Memoria:
    memory_id: str
    user_id: str
    statement: str
    confidence: float
    source_session_ids: list[str]
    created_at: str
    last_confirmed_at: str
    expires_at: str | None
    sensitivity: str
    similitud: float = 0.0


class Semantica:
    UMBRAL_CONFIANZA = 0.7     # por debajo, no se guarda: "solo con señales suficientemente fuertes"
    UMBRAL_DUPLICADO = 0.9     # por encima, es la misma memoria: se fusiona

    def __init__(self, m: Memorias, embebedor=None, hoy: dt.date | None = None):
        self.db = m.db
        self.emb = embebedor or EmbebedorFalso()
        self.hoy = hoy

    def _fila(self, f, sim: float = 0.0) -> Memoria:
        return Memoria(f["memory_id"], f["user_id"], f["statement"], f["confidence"],
                       json.loads(f["source_session_ids"]), f["created_at"], f["last_confirmed_at"],
                       f["expires_at"], f["sensitivity"], sim)

    def _vigentes(self, user_id: str):
        hoy = (self.hoy or dt.date.today()).isoformat()
        return self.db.execute("SELECT * FROM memorias WHERE user_id = ? AND (expires_at IS NULL OR expires_at > ?)",
                               (user_id, hoy)).fetchall()

    def recordar(self, user_id: str, statement: str, confidence: float, session_id: str,
                 caduca_en_dias: int | None = None, sensitivity: str = "low") -> tuple[str, str]:
        """Devuelve (memory_id, que): que = nueva | fusionada | descartada."""
        if confidence < self.UMBRAL_CONFIANZA:
            return "", "descartada"
        if sensitivity == "high":   # lo sensible no se guarda como memoria semántica
            return "", "descartada"
        v = self.emb([statement])[0]
        for f in self._vigentes(user_id):
            if coseno(v, json.loads(f["embedding"])) >= self.UMBRAL_DUPLICADO:
                fuentes = sorted(set(json.loads(f["source_session_ids"])) | {session_id})
                with self.db:
                    self.db.execute("UPDATE memorias SET confidence = ?, source_session_ids = ?, last_confirmed_at = ?"
                                    " WHERE memory_id = ?", (max(confidence, f["confidence"]), json.dumps(fuentes),
                                                             _ahora(), f["memory_id"]))
                return f["memory_id"], "fusionada"
        mid = f"mem-{uuid.uuid4().hex[:8]}"
        caduca = ((self.hoy or dt.date.today()) + dt.timedelta(days=caduca_en_dias)).isoformat() \
            if caduca_en_dias else None
        with self.db:
            self.db.execute("INSERT INTO memorias VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (mid, user_id, statement, json.dumps(v), confidence, json.dumps([session_id]),
                             _ahora(), _ahora(), caduca, sensitivity))
        return mid, "nueva"

    def buscar(self, user_id: str, consulta: str, k: int = 3, minimo: float = 0.0) -> list[Memoria]:
        v = self.emb([consulta], tipo="consulta")[0]
        puntuadas = [self._fila(f, coseno(v, json.loads(f["embedding"]))) for f in self._vigentes(user_id)]
        return sorted([m for m in puntuadas if m.similitud >= minimo], key=lambda m: -m.similitud)[:k]

    # --- controles del usuario ----------------------------------------------------------------------------
    def inspeccionar(self, user_id: str) -> list[Memoria]:
        return [self._fila(f) for f in self.db.execute("SELECT * FROM memorias WHERE user_id = ?", (user_id,))]

    def corregir(self, memory_id: str, statement: str) -> None:
        with self.db:
            self.db.execute("UPDATE memorias SET statement = ?, embedding = ?, last_confirmed_at = ? WHERE memory_id = ?",
                            (statement, json.dumps(self.emb([statement])[0]), _ahora(), memory_id))

    def olvidar(self, memory_id: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM memorias WHERE memory_id = ?", (memory_id,))

    def olvidar_usuario(self, user_id: str) -> int:
        with self.db:
            return self.db.execute("DELETE FROM memorias WHERE user_id = ?", (user_id,)).rowcount


class Artefactos:
    """Los ficheros (audio, capturas, adjuntos) van a almacenamiento de objetos y se citan por referencia.
    No se convierten en memoria automáticamente."""

    def __init__(self, carpeta: str | Path):
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)

    def guardar(self, nombre: str, datos: bytes) -> str:
        ref = f"art-{hashlib.sha256(datos).hexdigest()[:12]}-{Path(nombre).name}"
        (self.carpeta / ref).write_bytes(datos)
        return ref

    def leer(self, ref: str) -> bytes:
        return (self.carpeta / Path(ref).name).read_bytes()


def contexto_inicial(user_id: str, consulta: str, hechos: Hechos, sem: Semantica, k: int = 3,
                     max_caracteres: int = 1200) -> str:
    """Inicio de sesión: hechos exactos + memorias relevantes, en un contexto acotado."""
    partes = ["Hechos confirmados del cliente:"] + \
             [f"- {c}: {json.dumps(v, ensure_ascii=False)}" for c, v in hechos.todos(user_id).items()]
    mems = sem.buscar(user_id, consulta, k=k, minimo=0.3)
    if mems:
        partes += ["Preferencias aprendidas (con su confianza):"] + \
                  [f"- {m.statement} (confianza {m.confidence:.2f})" for m in mems]
    return "\n".join(partes)[:max_caracteres]


def _ahora() -> str:
    return dt.datetime.now().replace(microsecond=0).isoformat()
