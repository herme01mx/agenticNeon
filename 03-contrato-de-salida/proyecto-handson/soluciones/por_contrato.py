"""El agente por contrato completo, con y sin la comprobación de coherencia del ejercicio 4.

    python por_contrato.py C01 C02          # 2 variantes por caso
"""
import os
import sys

from decision import agente_por_contrato
from ejercicios.coherencia import exigir_coherencia
from neon.evaluar import cargar_casos
from neon.llm import crear
from tienda import Tienda
from tienda.herramientas import herramientas

modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
casos = {c["id"]: c for c in cargar_casos()}
for cid in sys.argv[1:] or ["C01", "C02"]:
    for nombre, comprobar in (("solo contrato", None), ("con coherencia", exigir_coherencia)):
        print(f"{cid} {nombre}:", flush=True)
        r = agente_por_contrato(modelo, casos[cid]["mensaje"], herramientas(Tienda()), confirmar=lambda h, e: False,
                                comprobar=comprobar, ver=True)
        print(f"    => status={r['status']} herramientas={len(r['pasos'])} rechazos={len(r['rechazos'])} "
              f"respuesta={r['respuesta'][:160]!r}", flush=True)
