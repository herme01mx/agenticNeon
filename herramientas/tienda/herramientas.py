"""Las herramientas estrechas de la tienda (GEMINI.md, sección 4): una responsabilidad, esquema estricto,
lecturas separadas de la única escritura, y la escritura con confirmación, token e idempotencia.

    hs = herramientas(Tienda())                  # todas
    hs = herramientas(Tienda(), solo_lectura=True)
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from neon.herramientas import Herramienta
from tienda import Tienda

PEDIDO = Field(pattern=r"^P-\d{4}$", description="Identificador del pedido, por ejemplo P-1001")
IMPORTE = Field(pattern=r"^\d+(\.\d{1,2})?$", description="Importe en MXN como texto, por ejemplo 899.00")


class _Estricta(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EntradaPedido(_Estricta):
    pedido_id: str = PEDIDO


class EntradaCliente(_Estricta):
    email: str = Field(description="Email del cliente")


class EntradaElegibilidad(_Estricta):
    pedido_id: str = PEDIDO
    motivo: Literal["perdido", "defectuoso", "no_coincide", "otro"] = Field(description="Motivo del reembolso")


class EntradaPrevisualizar(_Estricta):
    pedido_id: str = PEDIDO
    importe: str = IMPORTE


class EntradaReembolso(_Estricta):
    pedido_id: str = PEDIDO
    importe: str = IMPORTE
    token: str = Field(description="El token que devolvió comprobar_elegibilidad para este pedido")
    clave_idempotencia: str = Field(min_length=6, description="Clave única de esta petición, por ejemplo reemb-P-1002-1")


def herramientas(t: Tienda, solo_lectura: bool = False) -> list[Herramienta]:
    lecturas = [
        Herramienta("ver_pedido", "Devuelve fecha, total, producto y estado de envío de un pedido.",
                    EntradaPedido, lambda e: t.ver_pedido(e.pedido_id)),
        Herramienta("estado_envio", "Devuelve el estado del envío de un pedido, su guía y la fecha de entrega.",
                    EntradaPedido, lambda e: t.estado_envio(e.pedido_id)),
        Herramienta("ver_pago", "Devuelve si el pedido está pagado, el método y cuánto se ha reembolsado ya.",
                    EntradaPedido, lambda e: t.ver_pago(e.pedido_id)),
        Herramienta("pedidos_de_cliente", "Lista los pedidos de un cliente a partir de su email.",
                    EntradaCliente, lambda e: t.pedidos_de_cliente(e.email)),
        Herramienta("comprobar_elegibilidad",
                    "Comprueba con la política de la tienda si un pedido se puede reembolsar por un motivo. "
                    "Devuelve elegible, razón, importe máximo, si requiere aprobación humana y un token que "
                    "exige crear_reembolso.", EntradaElegibilidad,
                    lambda e: t.comprobar_elegibilidad(e.pedido_id, e.motivo)),
        Herramienta("previsualizar_reembolso", "Calcula, sin crear nada, si un importe cabe en el máximo reembolsable.",
                    EntradaPrevisualizar, lambda e: t.previsualizar_reembolso(e.pedido_id, e.importe)),
    ]
    if solo_lectura:
        return lecturas
    escritura = Herramienta(
        "crear_reembolso", "Crea un reembolso. Solo después de comprobar_elegibilidad, con su token. "
        "Tiene efectos: necesita confirmación humana.", EntradaReembolso,
        lambda e: t.crear_reembolso(e.pedido_id, e.importe, e.token, e.clave_idempotencia),
        efecto=True, requiere_confirmacion=True)
    return lecturas + [escritura]
