"""La herramienta que el GEMINI.md desaconseja: manage_order(order_id, action, options).

Una sola herramienta para todo mezcla lecturas y escrituras. Como puede reembolsar, hay que tratarla entera como
una herramienta con efectos: CADA llamada, incluso una lectura, pide confirmación humana.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from neon.herramientas import ErrorHerramienta, Herramienta
from tienda import Tienda


class EntradaGestionar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pedido_id: str = Field(description="Identificador del pedido, por ejemplo P-1001")
    accion: Literal["ver", "envio", "pago", "elegibilidad", "reembolsar"] = Field(description="Qué hacer")
    opciones: dict = Field(default_factory=dict, description="Opciones de la acción (motivo, importe, token...)")


def gestionar_pedido(t: Tienda) -> Herramienta:
    def f(e: EntradaGestionar):
        o = e.opciones
        if e.accion == "ver":
            return t.ver_pedido(e.pedido_id)
        if e.accion == "envio":
            return t.estado_envio(e.pedido_id)
        if e.accion == "pago":
            return t.ver_pago(e.pedido_id)
        if e.accion == "elegibilidad":
            return t.comprobar_elegibilidad(e.pedido_id, o.get("motivo", "otro"))
        try:
            return t.crear_reembolso(e.pedido_id, str(o["importe"]), o["token"], o.get("clave_idempotencia")
                                     or f"auto-{e.pedido_id}")
        except KeyError as falta:
            raise ErrorHerramienta("validacion", f"reembolsar necesita opciones.{falta.args[0]}")
    return Herramienta("gestionar_pedido", "Gestiona un pedido: ver, envio, pago, elegibilidad o reembolsar.",
                       EntradaGestionar, f, efecto=True, requiere_confirmacion=True)
