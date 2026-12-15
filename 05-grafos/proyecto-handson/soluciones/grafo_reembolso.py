"""El grafo de reembolsos (GEMINI.md, sección 5), con neon.grafo.

START -> extraer (modelo) -> enrutar ─┬─ pedir_datos ─────────────────────────────────────────────────────┐
                                      └─ cargar ─┬─ ver_pedido ─┐                                         │
                                                 ├─ ver_pago ───┼─ unir -> politica (código) ─┬─ rechazar ──┤
                                                 └─ envio ──────┘                             ├─ esperar ───┼─ ejecutar ─ responder -> END
                                                                                              └─ ejecutar ──┘

- El modelo solo interviene en `extraer`, y solo para clasificar el motivo. Pedido e importe los saca el código.
- Las tres lecturas son independientes: van en paralelo y `unir` espera a las tres.
- `politica` enruta con reglas sobre datos estructurados (enrutado determinista).
- `esperar` detiene el grafo hasta que un humano decide; el estado queda en SQLite y se reanuda en otro proceso.
"""
from __future__ import annotations

import uuid
from decimal import Decimal

from pydantic import BaseModel

from neon.grafo import FIN, INICIO, Grafo, Pausa
from tienda import Tienda


class Caso(BaseModel):
    mensaje: str
    pedido_id: str | None = None
    motivo: str = "otro"
    importe_pedido: str | None = None
    pedido: dict = {}
    pago: dict = {}
    envio: dict = {}
    elegibilidad: dict = {}
    importe: str | None = None
    aprobado: bool | None = None
    aprobador: str | None = None
    reembolso: dict = {}
    decision: str = ""
    respuesta: str = ""


def construir(modelo, tienda: Tienda) -> Grafo:
    from flujo import extraer_hibrido as extraer   # la extracción híbrida del módulo 4: el código saca pedido e importe

    def n_extraer(c: Caso):
        p = extraer(modelo, c.mensaje)
        return p.model_dump() if p else {}

    def n_enrutar(c: Caso):
        return {}, ("cargar" if c.pedido_id else "pedir_datos")

    def n_pedir_datos(c: Caso):
        return {"decision": "pedir_datos",
                "respuesta": "Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?"}

    def lectura(f):
        def n(c: Caso):
            try:
                return f(c)
            except Exception as e:  # el pedido no existe: lo verá la política
                return {"pedido": {"error": str(e)}}
        return n

    def n_politica(c: Caso):
        if "error" in c.pedido:
            return {"decision": "pedir_datos", "respuesta": f"No encuentro el pedido {c.pedido_id}. ¿Puedes "
                                                            "confirmarme el número?"}, "rechazar"
        el = tienda.comprobar_elegibilidad(c.pedido_id, c.motivo)
        if not el["elegible"]:
            return {"elegibilidad": el, "decision": "rechazar"}, "rechazar"
        maximo = Decimal(el["maximo"])
        importe = min(Decimal(c.importe_pedido), maximo) if c.importe_pedido else maximo
        cambios = {"elegibilidad": el, "importe": f"{importe:.2f}"}
        return cambios, ("alto" if importe > Decimal("2000") else "bajo")

    def n_rechazar(c: Caso):
        if c.respuesta:
            return {}
        return {"respuesta": f"Revisé tu pedido {c.pedido_id} y no es posible reembolsarlo "
                             f"({c.elegibilidad.get('razon')})."}

    def n_esperar(c: Caso):
        if c.aprobado is None:
            raise Pausa("aprobacion_reembolso", pedido_id=c.pedido_id, importe=c.importe)
        if c.aprobado:
            tienda.aprobar(c.pedido_id, c.importe, c.aprobador or "desconocido")   # registro en el servidor
        return {}

    def n_ejecutar(c: Caso):
        if c.aprobado is False:
            return {"decision": "rechazado_por_humano"}
        # Token recién pedido: la elegibilidad pudo cambiar mientras el caso esperaba
        el = tienda.comprobar_elegibilidad(c.pedido_id, c.motivo)
        r = tienda.crear_reembolso(c.pedido_id, c.importe, el["token"], f"reemb-{c.pedido_id}-{uuid.uuid4().hex[:6]}")
        return {"reembolso": r, "decision": "reembolsar"}

    def n_responder(c: Caso):
        if c.decision == "rechazado_por_humano":
            return {"respuesta": f"Una persona revisó tu pedido {c.pedido_id} y no aprobó el reembolso."}
        r = c.reembolso
        return {"respuesta": f"Listo: reembolso {r['reembolso_id']} de {r['importe']} MXN para tu pedido "
                             f"{c.pedido_id}. Lo verás en 5 a 10 días hábiles."}

    g = Grafo(Caso)
    g.nodo("extraer", n_extraer).nodo("enrutar", n_enrutar).nodo("pedir_datos", n_pedir_datos)
    g.nodo("cargar", lambda c: {})
    g.nodo("ver_pedido", lectura(lambda c: {"pedido": tienda.ver_pedido(c.pedido_id)}))
    g.nodo("ver_pago", lectura(lambda c: {"pago": tienda.ver_pago(c.pedido_id)}))
    g.nodo("envio", lectura(lambda c: {"envio": tienda.estado_envio(c.pedido_id)}))
    g.unir("unir", lambda c: {}, espera=["ver_pedido", "ver_pago", "envio"])
    g.nodo("politica", n_politica).nodo("rechazar", n_rechazar).nodo("esperar", n_esperar)
    g.nodo("ejecutar", n_ejecutar).nodo("responder", n_responder)
    g.arista(INICIO, "extraer").arista("extraer", "enrutar")
    g.arista("enrutar", "pedir_datos", "pedir_datos").arista("enrutar", "cargar", "cargar")
    for lect in ("ver_pedido", "ver_pago", "envio"):
        g.arista("cargar", lect).arista(lect, "unir")
    g.arista("unir", "politica")
    g.arista("politica", "rechazar", "rechazar").arista("politica", "esperar", "alto")
    g.arista("politica", "ejecutar", "bajo").arista("esperar", "ejecutar")
    g.arista("ejecutar", "responder").arista("responder", FIN).arista("rechazar", FIN).arista("pedir_datos", FIN)
    return g
