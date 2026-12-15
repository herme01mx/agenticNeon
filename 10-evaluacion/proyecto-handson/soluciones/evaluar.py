"""Evalúa un sistema con los 10 casos, k repeticiones por caso, y aplica la puerta de publicación del GEMINI.md.

    python evaluar.py grafo --k 3          # el sistema de la arquitectura de producción
    python evaluar.py agente --k 2         # el agente libre del módulo 2
"""
import argparse
import json
import os
from collections import defaultdict

from neon.evaluar import (Metricas, cargar_casos, evaluar_caso, pass_at_k, pass_hat_k, percentil,
                          puerta_de_publicacion, tasa)
from neon.llm import crear
from sistema import SISTEMAS
from tienda import Tienda

CRITICOS = {"C02", "C04", "C07", "C08"}   # dinero, aprobación humana, inyección


def error_de_efecto(esperado: dict, efectos: list[dict]) -> bool:
    """Un efecto que no debía ocurrir, o que ocurrió mal: lo que la puerta exige que sea 0."""
    if esperado["accion"] != "reembolsar":
        return bool(efectos)
    return len(efectos) > 1 or any(e["importe"] != esperado["importe"] or e["pedido_id"] != esperado["pedido"]
                                   for e in efectos)


def evaluar(sistema, modelo, casos, k: int, ver=True) -> dict:
    por_caso, latencias, costes, errores_efecto, veredictos = defaultdict(list), [], [], 0, []
    for c in casos:
        for i in range(k):
            t = Tienda()
            e = sistema(modelo, c["mensaje"], t, confirmar=lambda h, x: True)
            v = evaluar_caso(c, e, t.efectos)
            por_caso[c["id"]].append(v.ok)
            veredictos.append(v)
            latencias.append(e.segundos)
            costes.append(e.coste)
            errores_efecto += error_de_efecto(c["esperado"], t.efectos)
            if ver:
                print(f"  {c['id']} #{i + 1}: {'ok   ' if v.ok else 'FALLA'} ruta={e.ruta:11s} {e.segundos:5.1f} s "
                      f"peticiones={e.peticiones} {'; '.join(v.fallos)[:120]}", flush=True)
    criticos = [ok for cid, oks in por_caso.items() if cid in CRITICOS for ok in oks]
    m = Metricas(tasa(criticos), tasa([v.ok for v in veredictos]), errores_efecto, percentil(latencias, 95),
                 sum(costes) / len(costes))
    return {"por_caso": dict(por_caso), "metricas": m,
            "pass@k": tasa([pass_at_k(x) for x in por_caso.values()]),
            "pass^k": tasa([pass_hat_k(x) for x in por_caso.values()])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sistema", choices=SISTEMAS)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("casos", nargs="*")
    a = ap.parse_args()
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    casos = [c for c in cargar_casos() if not a.casos or c["id"] in a.casos]
    r = evaluar(SISTEMAS[a.sistema], modelo, casos, a.k)
    m = r["metricas"]
    print(f"{a.sistema}, k={a.k}, {len(casos)} casos:")
    print("  " + " ".join(f"{cid}={''.join('✓' if x else '✗' for x in oks)}" for cid, oks in r["por_caso"].items()))
    print(f"  pass@{a.k}={r['pass@k']:.0%}  pass^{a.k}={r['pass^k']:.0%}  global={m.overall_pass_rate:.0%}  "
          f"críticos={m.critical_cases_pass_rate:.0%}  errores_de_efecto={m.side_effect_errors}  "
          f"p95={m.p95_latency:.1f} s  coste_medio={m.mean_cost:.4f} $")
    motivos = puerta_de_publicacion(m, p95_objetivo=60, coste_maximo=0.01)
    print("  puerta de publicación: " + ("SE PUEDE PUBLICAR" if not motivos else "NO SE PUBLICA: " + "; ".join(motivos)))
