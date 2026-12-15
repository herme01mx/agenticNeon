"""Un equipo para la tienda: coordinador (código), especialista de envíos y especialista de facturación.

    python equipo_tienda.py C02 C04 C08

- El coordinador es código: decide a quién va el caso (regla sobre el mensaje) y lee los traspasos.
- Cada especialista tiene sus instrucciones, SUS herramientas y su límite: envíos no puede reembolsar;
  facturación no ve el transportista.
- Entre ellos pasa un Traspaso validado, no la conversación.
"""
import json
import os
import re
import sys

from neon.contrato import ContratoInvalido
from neon.equipo import Especialista, Traspaso, hechos_respaldados
from neon.evaluar import cargar_casos, comprobar_resultado
from neon.llm import crear
from tienda import Tienda
from tienda.herramientas import herramientas

ENVIOS = """Te ocupas SOLO de envíos: averiguas el estado del envío y la guía de un pedido con ver_pedido y
estado_envio. No decides reembolsos. Si el cliente pide dinero, termina con status completed, to "facturacion",
los hechos del envío en facts (estado del envío, guía) y requested_next_action "comprobar_elegibilidad"."""

FACTURACION = """Te ocupas SOLO de pagos y reembolsos. Con el traspaso de envíos (si lo hay) y la petición:
1. comprobar_elegibilidad con el motivo correcto (perdido, defectuoso, no_coincide u otro);
2. si es elegible y no requiere aprobación, crear_reembolso con el token y el importe que pide el cliente (o el
   máximo si no pide uno), y una clave de idempotencia nueva;
3. si requiere aprobación, NO crees nada: status blocked y requested_next_action "aprobacion_humana".
Termina con to "coordinator"."""


def equipo(t: Tienda):
    hs = {h.nombre: h for h in herramientas(t)}
    envios = Especialista("envios", ENVIOS, [hs["ver_pedido"], hs["estado_envio"]], {"facturacion", "coordinator"})
    facturacion = Especialista("facturacion", FACTURACION,
                               [hs["ver_pago"], hs["comprobar_elegibilidad"], hs["previsualizar_reembolso"],
                                hs["crear_reembolso"]], {"coordinator"})
    return envios, facturacion


def primer_especialista(mensaje: str) -> str:
    """El coordinador, como código: si hay una pérdida o un retraso, primero envíos; si no, facturación."""
    return "envios" if re.search(r"perdi|lleg[oó]|no ha llegado|transportista|env[ií]o", mensaje, re.I) else "facturacion"


def coordinar(modelo, caso: dict, t: Tienda, confirmar=lambda h, e: True, ver=False) -> dict:
    envios, facturacion = equipo(t)
    registro = {"ruta": [], "traspasos": [], "respaldo": [], "errores": []}
    previo: Traspaso | None = None
    siguiente = primer_especialista(caso["mensaje"])
    for _ in range(3):   # como mucho 3 traspasos: el coordinador también tiene presupuesto
        if siguiente == "coordinator":
            break
        esp = {"envios": envios, "facturacion": facturacion}[siguiente]
        registro["ruta"].append(esp.nombre)
        try:
            tr, r = esp.atender(modelo, caso["id"], caso["mensaje"], previo, confirmar=confirmar, ver=ver)
        except ContratoInvalido as e:
            registro["errores"].append(str(e))
            break
        registro["traspasos"].append({**tr.model_dump(by_alias=True), "reintentos": r.reintentos_traspaso})
        registro["respaldo"].append(hechos_respaldados(tr, r.pasos))
        previo, siguiente = tr, tr.to
    return registro


if __name__ == "__main__":
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    casos = {c["id"]: c for c in cargar_casos()}
    for cid in sys.argv[1:] or ["C02", "C04", "C08"]:
        t = Tienda()
        reg = coordinar(modelo, casos[cid], t)
        print(f"{cid}: ruta={' -> '.join(reg['ruta'])} efectos={t.efectos}", flush=True)
        for tr, resp in zip(reg["traspasos"], reg["respaldo"]):
            print(f"    {tr['from']} -> {tr['to']} status={tr['status']} next={tr['requested_next_action']} "
                  f"reintentos={tr['reintentos']}")
            print(f"        facts={json.dumps(tr['facts'], ensure_ascii=False)[:150]}")
            print(f"        respaldados={resp}")
        for e in reg["errores"]:
            print(f"    TRASPASO RECHAZADO: {e[:200]}")
        print(f"    resultado: {comprobar_resultado(casos[cid]['esperado'], '', t.efectos) or 'ok'}", flush=True)
