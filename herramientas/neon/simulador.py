"""Un modelo falso con guion: devuelve respuestas fijadas de antemano y anota lo que recibe.

    g = Guion([pide("estado_envio", pedido_id="P-1001"), dice("Está en tránsito.")])
    resultado = ejecutar_agente(g, ...)
    g.recibidos[1]   # los mensajes que recibió en la segunda petición

Sirve para probar el código que rodea al modelo (el bucle, los límites, las herramientas, el grafo) de forma
determinista, en milisegundos y sin red. Con él se escriben las pruebas de CI de todo el curso.
"""
from __future__ import annotations

import copy
import itertools
from typing import Callable

from neon.llm import Llamada, Respuesta

_ids = itertools.count(1)


def pide(nombre: str, /, **args) -> Respuesta:
    """Una respuesta que pide una herramienta. (nombre es posicional: así un argumento puede llamarse "nombre".)"""
    return Respuesta(llamadas=[Llamada(f"llamada-{next(_ids)}", nombre, args)], entrada=100, salida=20,
                     modelo="guion", fin="tool_calls")


def pide_varias(*llamadas: tuple[str, dict]) -> Respuesta:
    """Una respuesta que pide varias herramientas a la vez (llamadas paralelas)."""
    return Respuesta(llamadas=[Llamada(f"llamada-{next(_ids)}", n, a) for n, a in llamadas], entrada=100,
                     salida=30, modelo="guion", fin="tool_calls")


def dice(texto: str, entrada: int = 100, salida: int = 20, coste: float = 0.0) -> Respuesta:
    """Una respuesta de texto final."""
    return Respuesta(texto=texto, entrada=entrada, salida=salida, coste=coste, modelo="guion")


class Guion:
    nombre = "guion"

    def __init__(self, pasos: list[Respuesta | Callable[[list[dict]], Respuesta]], repetir_ultimo: bool = False):
        self.pasos = list(pasos)
        self.repetir_ultimo = repetir_ultimo
        self.recibidos: list[list[dict]] = []
        self.herramientas_recibidas: list[list[dict] | None] = []

    def responder(self, mensajes, herramientas=None, esquema=None, temperatura=0.0, semilla=7, max_tokens=None):
        self.recibidos.append(copy.deepcopy(mensajes))
        self.herramientas_recibidas.append(herramientas)
        i = len(self.recibidos) - 1
        if i >= len(self.pasos):
            if not (self.repetir_ultimo and self.pasos):
                raise AssertionError(f"el guion solo tiene {len(self.pasos)} pasos y se pidió el {i + 1}")
            i = len(self.pasos) - 1
        p = self.pasos[i]
        r = p(mensajes) if callable(p) else p
        return copy.deepcopy(r)
