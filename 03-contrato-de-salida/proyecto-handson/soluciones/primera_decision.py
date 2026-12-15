"""¿Cumple el contrato la primera decisión del modelo? Con y sin decodificación restringida, en los 10 casos.

    python primera_decision.py            # 20 peticiones
"""
import json
import os
import sys

from decision import SISTEMA_CONTRATO, describir, esquema_decision
from neon.contrato import ContratoInvalido, validar_decision
from neon.evaluar import cargar_casos
from neon.llm import crear
from tienda import Tienda
from tienda.herramientas import herramientas

modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
hs = herramientas(Tienda())
permitidas = {"tool": {h.nombre for h in hs}, "response": {"responder"}}
sistema = SISTEMA_CONTRATO.format(herramientas=describir(hs))
ids = sys.argv[1:] or [c["id"] for c in cargar_casos()]
casos = {c["id"]: c for c in cargar_casos()}
totales = {}
for con in (False, True):
    validas = 0
    for cid in ids:
        r = modelo.responder([{"role": "system", "content": sistema}, {"role": "user", "content": casos[cid]["mensaje"]}],
                             esquema=esquema_decision() if con else None)
        try:
            d = validar_decision(r.texto, permitidas)
            validas += 1
            a = d.next_action
            que = f"status={d.status} -> {a.type}:{a.name} {json.dumps(a.arguments, ensure_ascii=False)[:70]}" if a \
                else f"status={d.status}"
        except ContratoInvalido as e:
            que = f"INVÁLIDA: {str(e)[:110]}"
        print(f"{'con' if con else 'sin'} esquema {cid}: {que}", flush=True)
    totales["con" if con else "sin"] = validas
print(f"válidas sin esquema: {totales['sin']} de {len(ids)}; con esquema: {totales['con']} de {len(ids)}")
