"""Ejercicio 2: la segunda pregunta — ¿llegaron los hechos correctos sin perder las actualizaciones del usuario?

El cliente cambia de idea a mitad de la conversación ("mejor solo 300"). Si el traspaso lleva el importe viejo,
el siguiente especialista actuará sobre un dato caducado.
"""
import re

IMPORTE = re.compile(r"(\d+(?:\.\d{1,2})?)\s*(?:pesos|mxn)\b|\$\s*(\d+(?:\.\d{1,2})?)", re.I)


def ultimo_importe(mensajes_cliente: list[str]) -> str | None:
    for m in reversed(mensajes_cliente):          # gana lo ÚLTIMO que dijo el cliente
        if x := IMPORTE.search(m):
            return f"{float(x.group(1) or x.group(2)):.2f}"
    return None


def actualizaciones_perdidas(facts: dict, mensajes_cliente: list[str]) -> list[str]:
    perdidas = []
    ultimo = ultimo_importe(mensajes_cliente)
    if ultimo is not None:
        en_traspaso = facts.get("importe_pedido")
        if en_traspaso is None:
            perdidas.append(f"el cliente pidió {ultimo} y el traspaso no lo lleva")
        elif f"{float(en_traspaso):.2f}" != ultimo:
            perdidas.append(f"el traspaso lleva {float(en_traspaso):.2f} y lo último que pidió el cliente es {ultimo}")
    return perdidas
