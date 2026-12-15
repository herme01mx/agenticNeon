"""Las reglas exactas de reembolso. Son código, no instrucciones para el modelo (GEMINI.md, secciones 1 y 4)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

HOY = dt.date(2026, 12, 15)          # fecha fija: los casos del curso dan siempre el mismo resultado
PLAZO_DIAS = 30                      # días desde la entrega para reclamar un producto defectuoso
UMBRAL_APROBACION = Decimal("2000")  # por encima, un humano tiene que aprobar el reembolso
MOTIVOS = ("perdido", "defectuoso", "no_coincide", "otro")


def elegibilidad(pedido: dict, motivo: str, reembolsado: Decimal, hoy: dt.date = HOY) -> dict:
    """¿Se puede reembolsar este pedido por este motivo? Devuelve elegible, razón y máximo."""
    total = Decimal(pedido["total"])
    maximo = total - reembolsado

    def no(razon: str) -> dict:
        return {"elegible": False, "razon": razon, "maximo": "0.00"}

    if not pedido["pagado"]:
        return no("no_pagado")
    if maximo <= 0:
        return no("ya_reembolsado")
    envio = pedido["envio"]
    if envio == "perdido":
        return {"elegible": True, "razon": "envio_perdido", "maximo": f"{maximo:.2f}"}
    if envio == "entregado":
        dias = (hoy - dt.date.fromisoformat(pedido["entregado_en"])).days
        if dias > PLAZO_DIAS:
            return no("fuera_de_plazo")
        if motivo not in ("defectuoso", "no_coincide"):
            return no("motivo_no_valido")
        return {"elegible": True, "razon": f"producto_{motivo}", "maximo": f"{maximo:.2f}"}
    return no("envio_en_curso")
