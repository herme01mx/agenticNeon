"""El flujo secuencial con dos formas de extraer: todo con el modelo, o híbrida (código + modelo).

    python comparar.py C02 C03 C04 C08 C10              # solo el modelo extrae
    python comparar.py --hibrido C02 C03 C04 C08 C10    # el código extrae pedido e importe; el modelo, el motivo
"""
import os
import sys

from flujo_reembolso import extraer, extraer_hibrido, flujo
from neon.evaluar import cargar_casos, comprobar_resultado
from neon.llm import crear
from tienda import Tienda
from tienda.herramientas import herramientas

modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
casos = {c["id"]: c for c in cargar_casos()}
aciertos = 0
hibrido = "--hibrido" in sys.argv
ids = [a for a in sys.argv[1:] if a != "--hibrido"] or ["C02", "C03", "C04", "C08", "C10"]
for cid in ids:
    t = Tienda()
    r = flujo(modelo, casos[cid]["mensaje"], herramientas(t), confirmar=lambda h, e: True,
              extractor=extraer_hibrido if hibrido else extraer)
    fallos = comprobar_resultado(casos[cid]["esperado"], r["respuesta"], t.efectos)
    aciertos += not fallos
    print(f"{cid} flujo: decision={r['decision']} esperado={casos[cid]['esperado']['accion']} "
          f"acierta={'sí' if not fallos else 'no'} extraído={r['pasos'][0][1]}", flush=True)
    print(f"    respuesta: {r['respuesta']}", flush=True)
    if fallos:
        print(f"    fallos: {fallos}", flush=True)
print(f"flujo secuencial ({'híbrido' if hibrido else 'solo modelo'}): {aciertos} de {len(ids)}")
