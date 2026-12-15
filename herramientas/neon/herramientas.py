"""Una herramienta es un contrato entre el modelo y el mundo real (GEMINI.md, sección 4).

    class EntradaPedido(BaseModel):
        model_config = ConfigDict(extra="forbid")
        pedido_id: str = Field(pattern=r"^P-\\d{4}$", description="Identificador, p. ej. P-1001")

    ver_pedido = Herramienta("ver_pedido", "Devuelve un pedido", EntradaPedido, lambda e: tienda.pedido(e.pedido_id))
    ver_pedido.ejecutar({"pedido_id": "P-1001"})   # -> {"ok": True, "resultado": {...}, "traza_id": "..."}

Lo que garantiza ejecutar(), no el modelo:
- la entrada cumple el esquema (y no trae campos de más);
- el resultado es siempre un objeto con ok, resultado o error {tipo, mensaje}, y traza_id;
- una herramienta con efecto que requiere confirmación no se ejecuta sin ella;
- ninguna herramienta tarda más que su timeout.
"""
from __future__ import annotations

import concurrent.futures as cf
import uuid
from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ValidationError


class ErrorHerramienta(Exception):
    """Un error de dominio con tipo, que el modelo puede leer y al que puede reaccionar."""

    def __init__(self, tipo: str, mensaje: str):
        super().__init__(mensaje)
        self.tipo, self.mensaje = tipo, mensaje


# Un único hilo de trabajo por proceso para aplicar timeouts sin bloquear al llamador.
_ejecutor = cf.ThreadPoolExecutor(max_workers=4, thread_name_prefix="herramienta")


@dataclass
class Herramienta:
    nombre: str
    descripcion: str
    entrada: type[BaseModel]
    funcion: Callable[[Any], Any]
    efecto: bool = False                  # ¿cambia algo fuera? (lecturas: False)
    requiere_confirmacion: bool = False   # solo tiene sentido con efecto=True
    timeout: float = 10.0

    def esquema(self) -> dict:
        """La declaración que ve el modelo: nombre, descripción y JSON Schema de la entrada."""
        s = self.entrada.model_json_schema()
        s.pop("title", None)
        for p in s.get("properties", {}).values():
            p.pop("title", None)
        s.setdefault("additionalProperties", False)
        return {"name": self.nombre, "description": self.descripcion, "parameters": s}

    def ejecutar(self, args: dict, confirmar: Callable[["Herramienta", BaseModel], bool] | None = None,
                 traza_id: str | None = None) -> dict:
        traza_id = traza_id or uuid.uuid4().hex[:12]
        try:
            entrada = self.entrada.model_validate(args)
        except ValidationError as e:
            errores = "; ".join(f"{'.'.join(map(str, x['loc'])) or '(entrada)'}: {x['msg']}" for x in e.errors())
            return _error("validacion", f"argumentos incorrectos para {self.nombre}: {errores}", traza_id)
        if self.requiere_confirmacion and not (confirmar and confirmar(self, entrada)):
            return _error("sin_confirmacion",
                          f"{self.nombre} tiene efectos y necesita confirmación humana; no se ha ejecutado", traza_id)
        futuro = _ejecutor.submit(self.funcion, entrada)
        try:
            resultado = futuro.result(timeout=self.timeout)
        except cf.TimeoutError:
            return _error("tiempo", f"{self.nombre} superó {self.timeout} s", traza_id)
        except ErrorHerramienta as e:
            return _error(e.tipo, e.mensaje, traza_id)
        except Exception as e:  # un fallo inesperado también llega al modelo, con su tipo
            return _error("interno", f"{type(e).__name__}: {e}", traza_id)
        return {"ok": True, "resultado": resultado, "traza_id": traza_id}


def _error(tipo: str, mensaje: str, traza_id: str) -> dict:
    return {"ok": False, "error": {"tipo": tipo, "mensaje": mensaje}, "traza_id": traza_id}


def por_nombre(herramientas: list[Herramienta]) -> dict[str, Herramienta]:
    return {h.nombre: h for h in herramientas}
