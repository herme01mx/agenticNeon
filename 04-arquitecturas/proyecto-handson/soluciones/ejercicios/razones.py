"""Ejercicio 5: los códigos de la política, en palabras para el cliente. Una tabla, no un modelo."""
RAZONES = {
    "envio_perdido": "el envío se perdió",
    "fuera_de_plazo": "han pasado más de 30 días desde la entrega, que es el plazo para devoluciones",
    "no_pagado": "el pedido no está pagado, así que no hay nada que reembolsar",
    "ya_reembolsado": "este pedido ya se reembolsó",
    "motivo_no_valido": "el motivo no está cubierto por la política de reembolsos",
    "envio_en_curso": "el pedido todavía está en camino; si no llega, escríbenos y lo revisamos",
}


def explicar(razon: str) -> str:
    if razon.startswith("producto_"):
        return "ese producto no admite devolución"
    return RAZONES.get(razon, "no cumple la política de reembolsos; una persona puede revisarlo contigo")
