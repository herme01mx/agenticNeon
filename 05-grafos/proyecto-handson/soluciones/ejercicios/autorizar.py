"""Ejercicio 3: solo un aprobador autorizado puede reanudar, y nunca el propio cliente.

El motor no comprueba quién aprueba: eso es la capa Guard, delante de reanudar().
"""
import json

from neon.grafo import Almacen, Grafo


class NoAutorizado(PermissionError):
    pass


async def reanudar_autorizado(grafo: Grafo, run_id: str, evento: dict, almacen: Almacen, aprobadores: set[str],
                              traza=None):
    quien = evento.get("aprobador")
    if quien not in aprobadores:
        raise NoAutorizado(f"{quien!r} no está en la lista de aprobadores")
    estado = json.loads(almacen.cargar(run_id)[0])     # leer sin consumir la pausa
    if quien == estado.get("cliente"):
        raise NoAutorizado("nadie aprueba su propio reembolso")
    return await grafo.reanudar(run_id, evento, almacen, traza)
