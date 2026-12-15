"""Lecturas independientes en paralelo y una unión que espera a todas. Sin modelo: cada lectura tarda 1 s."""
import asyncio
import time

from pydantic import BaseModel

from neon.grafo import INICIO, Grafo


class Estado(BaseModel):
    pedido_id: str
    pedido: dict = {}
    pago: dict = {}
    historial: list = []
    resumen: str = ""


def lento(campo, valor):
    def n(e):
        time.sleep(1)
        return {campo: valor}
    return n


def grafo(paralelo: bool) -> Grafo:
    g = Grafo(Estado)
    g.nodo("get_order", lento("pedido", {"total": "899.00"}))
    g.nodo("get_payment", lento("pago", {"pagado": True}))
    g.nodo("get_history", lento("historial", ["R-0001"]))
    g.unir("join", lambda e: {"resumen": f"{e.pedido['total']} pagado={e.pago['pagado']} "
                                         f"reembolsos={len(e.historial)}"},
           espera=["get_order", "get_payment", "get_history"])
    if paralelo:
        for n in ("get_order", "get_payment", "get_history"):
            g.arista(INICIO, n).arista(n, "join")
    else:
        g.arista(INICIO, "get_order").arista("get_order", "get_payment").arista("get_payment", "get_history")
        g.arista("get_history", "join")
    return g


for paralelo in (False, True):
    t = time.monotonic()
    r = asyncio.run(grafo(paralelo).ejecutar(Estado(pedido_id="P-1002")))
    print(f"{'en paralelo ' if paralelo else 'en secuencia'}: {time.monotonic() - t:.1f} s  camino={r.camino}  "
          f"{r.estado.resumen}")
