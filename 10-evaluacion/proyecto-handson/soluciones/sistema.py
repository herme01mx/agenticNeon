"""El sistema completo de la arquitectura de producción (GEMINI.md, sección 3), para evaluarlo contra el agente libre:

    mensaje → enrutador determinista ─┬─ pedir_datos   → texto fijo (0 tokens)
                                      ├─ estado        → estado_envio + plantilla (0 tokens)
                                      └─ reembolso     → flujo con extracción híbrida (1 petición al modelo)

Ambos devuelven un objeto con .respuesta, .pasos y .llamadas(), para que evaluar_caso() los trate igual.
"""
import re
import time
from dataclasses import dataclass, field

from flujo import extraer_hibrido, flujo
from neon.agente import Paso, Presupuesto, ejecutar_agente
from tienda.herramientas import herramientas
from tienda.prompts import SISTEMA_SOPORTE

PEDIDO = re.compile(r"\bP-\d{4}\b")
REEMBOLSO = re.compile(r"reembols|devu[eé]lv|devolver|devoluci|mi dinero|cancel", re.I)


class Contador:
    """Envuelve un modelo y suma lo que gasta: tokens, coste y peticiones."""

    def __init__(self, modelo):
        self.modelo, self.peticiones, self.entrada, self.salida, self.coste = modelo, 0, 0, 0, 0.0

    def responder(self, *a, **k):
        r = self.modelo.responder(*a, **k)
        self.peticiones += 1
        self.entrada += r.entrada
        self.salida += r.salida
        self.coste += r.coste
        return r

    def __getattr__(self, nombre):            # nombre, y lo demás que el bucle consulte, son los del modelo envuelto
        return getattr(self.modelo, nombre)


@dataclass
class Ejecucion:
    respuesta: str
    pasos: list[Paso] = field(default_factory=list)
    ruta: str = ""
    segundos: float = 0.0
    coste: float = 0.0
    peticiones: int = 0

    def llamadas(self) -> list[str]:
        return [p.herramienta for p in self.pasos]


def enrutar(mensaje: str) -> str:
    if not PEDIDO.search(mensaje):
        return "pedir_datos"
    return "reembolso" if REEMBOLSO.search(mensaje) else "estado"


def grafo(modelo, mensaje: str, t, confirmar) -> Ejecucion:
    m, t0 = Contador(modelo), time.monotonic()
    hs = herramientas(t)
    ruta = enrutar(mensaje)
    if ruta == "pedir_datos":
        e = Ejecucion("Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?")
    elif ruta == "estado":
        pid = PEDIDO.search(mensaje).group(0)
        res = [h for h in hs if h.nombre == "estado_envio"][0].ejecutar({"pedido_id": pid})
        if res["ok"]:
            r = res["resultado"]
            texto = f"Tu pedido {pid} está {r['estado'].replace('_', ' ')}" + \
                    (f"; puedes rastrearlo con la guía {r['guia']}." if r.get("guia") else ".")
        else:
            texto = f"No encuentro el pedido {pid}. ¿Puedes confirmarme el número?"
        e = Ejecucion(texto, [Paso(1, "estado_envio", {"pedido_id": pid}, res)])
    else:
        r = flujo(m, mensaje, hs, confirmar, extractor=extraer_hibrido)
        pasos = [Paso(i, n, {}, res) for i, (n, res) in enumerate(r["pasos"]) if n != "extraer"]
        e = Ejecucion(r["respuesta"], pasos)
    e.ruta, e.segundos, e.coste, e.peticiones = ruta, time.monotonic() - t0, m.coste, m.peticiones
    return e


def agente(modelo, mensaje: str, t, confirmar) -> Ejecucion:
    m, t0 = Contador(modelo), time.monotonic()
    r = ejecutar_agente(m, mensaje, herramientas(t), sistema=SISTEMA_SOPORTE, confirmar=confirmar,
                        presupuesto=Presupuesto(max_vueltas=6))
    return Ejecucion(r.respuesta, r.pasos, "agente", time.monotonic() - t0, m.coste, m.peticiones)


SISTEMAS = {"grafo": grafo, "agente": agente}
