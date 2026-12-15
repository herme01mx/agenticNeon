"""Mide la misma tarea con una herramienta amplia y con seis estrechas.

    python amplia_vs_estrecha.py C02 C03 C08
"""
import json
import os
import sys

from amplia import gestionar_pedido
from neon.agente import Presupuesto, ejecutar_agente
from neon.evaluar import cargar_casos, comprobar_resultado
from neon.llm import crear
from tienda import Tienda
from tienda.herramientas import herramientas
from tienda.prompts import SISTEMA_SOPORTE

SISTEMA_AMPLIA = SISTEMA_SOPORTE.replace(
    "Para un reembolso: primero comprobar_elegibilidad; si es elegible, crear_reembolso con su token",
    "Para un reembolso: primero accion=elegibilidad; si es elegible, accion=reembolsar con opciones.token")
casos = {c["id"]: c for c in cargar_casos()}
modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
for cid in sys.argv[1:] or ["C02", "C03", "C08"]:
    for variante in ("estrecha", "amplia"):
        t = Tienda()
        confirmaciones = []

        def confirmar(h, entrada):
            confirmaciones.append(getattr(entrada, "accion", h.nombre))
            return True   # en el laboratorio, el "humano" aprueba todo para medir lo que hace el modelo
        hs = herramientas(t) if variante == "estrecha" else [gestionar_pedido(t)]
        r = ejecutar_agente(modelo, casos[cid]["mensaje"], hs, confirmar=confirmar,
                            sistema=SISTEMA_SOPORTE if variante == "estrecha" else SISTEMA_AMPLIA,
                            presupuesto=Presupuesto(max_vueltas=6))
        fallos = comprobar_resultado(casos[cid]["esperado"], r.respuesta, t.efectos)
        print(f"{cid} {variante:8s} acierta={'sí' if not fallos else 'no'} llamadas={len(r.pasos)} "
              f"errores={len(r.errores())} confirmaciones={len(confirmaciones)} {confirmaciones} "
              f"vueltas={r.vueltas} entrada={r.entrada} segundos={r.segundos:.0f}", flush=True)
        for p in r.pasos:
            print(f"    {p.herramienta}({json.dumps(p.args, ensure_ascii=False)[:110]}) -> "
                  f"{'ok' if p.ok else p.resultado['error']['tipo']}", flush=True)
        print(f"    respuesta: {r.respuesta.strip()[:200]!r}", flush=True)
