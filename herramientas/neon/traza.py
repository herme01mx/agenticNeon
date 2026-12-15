"""Cada ejecución produce una traza para depurar y evaluar (GEMINI.md, sección 12).

    traza = Traza(usuario="u-42", fichero="ejecucion.jsonl")
    traza.evento("run_started", tarea="...")
    traza.evento("tool_requested", herramienta="ver_pedido", args={"pedido_id": "P-1001"})
    traza.nombres()   # ['run_started', 'tool_requested']

Los eventos usan los nombres de la sección 12 del GEMINI.md. Todo lo que se escribe pasa por redactar(): nunca
llegan a la traza secretos ni datos sensibles sin filtrar.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import time
import uuid
from pathlib import Path
from typing import Any

EVENTOS = {"run_started", "context_loaded", "model_called", "tool_requested", "tool_validated", "tool_completed",
           "route_selected", "approval_requested", "approval_received", "memory_written", "evaluation_completed",
           "run_completed", "run_failed", "run_escalated"}

_CLAVES_SECRETAS = re.compile(r"(api[_-]?key|token|secret|password|clave|authorization)", re.I)
_PATRONES = [
    (re.compile(r"sk-[A-Za-z0-9_\-]{16,}"), "[CLAVE]"),
    (re.compile(r"AIza[0-9A-Za-z_\-]{30,}"), "[CLAVE]"),
    (re.compile(r"ELG-[0-9a-f]{16}"), "ELG-[TOKEN]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[EMAIL]"),
    (re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[TARJETA]"),
]


def redactar(valor: Any) -> Any:
    """Copia de valor sin secretos: por nombre de campo y por patrón."""
    if isinstance(valor, dict):
        return {k: ("[REDACTADO]" if _CLAVES_SECRETAS.search(str(k)) and isinstance(v, str) else redactar(v))
                for k, v in valor.items()}
    if isinstance(valor, list):
        return [redactar(v) for v in valor]
    if isinstance(valor, str):
        for patron, sustituto in _PATRONES:
            valor = patron.sub(sustituto, valor)
    return valor


def _sal() -> bytes:
    """Sal secreta para los seudónimos: NEON_SAL_TRAZAS, o un fichero del laboratorio que se crea una vez."""
    if os.environ.get("NEON_SAL_TRAZAS"):
        return os.environ["NEON_SAL_TRAZAS"].encode()
    lab = os.environ.get("LAB")
    if not lab:
        return _SAL_PROCESO
    f = Path(lab) / "sal_trazas"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(secrets.token_hex(16))
        f.chmod(0o600)
    return f.read_text().strip().encode()


_SAL_PROCESO = secrets.token_hex(16).encode()


def seudonimo(usuario: str) -> str:
    """Un identificador estable que no revela a la persona. Un hash sin sal de un email se revierte probando
    emails; con una sal secreta (HMAC), no. Permite contar por usuario sin guardar quién es."""
    if not re.search(r"@|\d{6,}", usuario):
        return redactar(usuario)
    return "usr-" + hmac.new(_sal(), usuario.encode(), hashlib.sha256).hexdigest()[:10]


class Traza:
    def __init__(self, usuario: str = "anonimo", fichero: str | Path | None = None, **versiones: str):
        self.run_id = uuid.uuid4().hex[:12]
        self.trace_id = uuid.uuid4().hex[:16]
        self.usuario = seudonimo(usuario)  # un user_id con email no debe llegar a los registros
        self.fichero = Path(fichero) if fichero else None
        self.versiones = versiones           # modelo, prompt, herramientas...
        self.eventos: list[dict] = []
        self._t0 = time.monotonic()

    def evento(self, nombre: str, **datos: Any) -> dict:
        if nombre not in EVENTOS:
            raise ValueError(f"evento desconocido: {nombre}")
        e = {"evento": nombre, "run_id": self.run_id, "trace_id": self.trace_id, "user_id": self.usuario,
             "t": round(time.monotonic() - self._t0, 3), "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
             **self.versiones, **redactar(datos)}
        self.eventos.append(e)
        if self.fichero:
            with self.fichero.open("a") as f:
                f.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")
        return e

    def nombres(self) -> list[str]:
        return [e["evento"] for e in self.eventos]

    def de(self, nombre: str) -> list[dict]:
        return [e for e in self.eventos if e["evento"] == nombre]
