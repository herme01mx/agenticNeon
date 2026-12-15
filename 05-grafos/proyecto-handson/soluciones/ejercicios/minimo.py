"""Ejercicio 1: el grafo mínimo de la sección 5 — load_facts (código) -> razonar (modelo) -> validar (código).

El modelo recibe hechos ya cargados y solo redacta; el código valida que la respuesta no contradiga los hechos.
"""
import unicodedata

from pydantic import BaseModel

from neon.grafo import FIN, INICIO, Grafo
from tienda import Tienda


class Estado(BaseModel):
    pedido_id: str
    hechos: dict = {}
    borrador: str = ""
    valida: bool = False
    respuesta: str = ""


def sin_tildes(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def construir(modelo, tienda: Tienda) -> Grafo:
    def load_facts(e: Estado):
        return {"hechos": tienda.estado_envio(e.pedido_id)}

    def razonar(e: Estado):
        r = modelo.responder([{"role": "system", "content": "Redacta en una o dos frases, en español, el estado del "
                                                            "pedido para el cliente. Usa SOLO estos hechos."},
                              {"role": "user", "content": str(e.hechos)}], max_tokens=300)
        return {"borrador": r.texto.strip()}

    def validar(e: Estado):
        estado = e.hechos["estado"].replace("_", " ")
        ok = e.pedido_id in e.borrador and sin_tildes(estado) in sin_tildes(e.borrador)
        plantilla = f"Tu pedido {e.pedido_id} está {estado}."
        return {"valida": ok, "respuesta": e.borrador if ok else plantilla}   # si no valida: plantilla segura

    g = Grafo(Estado)
    g.nodo("load_facts", load_facts).nodo("razonar", razonar).nodo("validar", validar)
    g.arista(INICIO, "load_facts").arista("load_facts", "razonar").arista("razonar", "validar")
    g.arista("validar", FIN)
    return g
