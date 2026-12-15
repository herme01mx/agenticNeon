"""Ejercicio 3: cuando el código acota el importe, el cliente tiene que saberlo.

flujo() usa min(importe_pedido, maximo) y responde "creé el reembolso de 899.00" aunque el cliente pidiera 5000.
Es correcto para la tienda, pero opaco para el cliente. Esta versión envuelve el flujo y explica la diferencia.
"""
from decimal import Decimal

from flujo_reembolso import flujo


def flujo_explicado(modelo, mensaje, herramientas, confirmar=None) -> dict:
    r = flujo(modelo, mensaje, herramientas, confirmar)
    extraido = r["pasos"][0][1] or {}
    pedido = extraido.get("importe_pedido")
    if r["decision"] == "reembolsar" and pedido:
        creado = Decimal(r["pasos"][-1][1]["resultado"]["importe"])
        if Decimal(pedido) > creado:
            r["respuesta"] += (f" Pediste {Decimal(pedido):.2f}, pero el máximo reembolsable de este pedido es "
                               f"{creado:.2f}, que es lo que te hemos devuelto.")
    return r
