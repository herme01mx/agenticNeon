"""Observabilidad: varias ejecuciones escriben su traza en JSONL, y de las trazas salen métricas y alertas.

    python observar.py                 # 4 ejecuciones con modelos simulados (determinista)
    python observar.py --real C01 C02  # con el modelo local
"""
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

from neon.agente import Presupuesto, ejecutar_agente
from neon.evaluar import cargar_casos, percentil
from neon.simulador import Guion, dice, pide
from neon.traza import Traza
from tienda import Tienda
from tienda.herramientas import herramientas
from tienda.prompts import SISTEMA_SOPORTE

ALERTAS = {"tasa_escalado": 0.25, "tasa_error_herramienta": 0.20, "p95_segundos_modelo": 30.0}


def metricas(fichero: Path) -> dict:
    ev = [json.loads(linea) for linea in fichero.read_text().splitlines()]
    runs = {e["run_id"] for e in ev}
    fin = [e for e in ev if e["evento"] in ("run_completed", "run_escalated", "run_failed")]
    modelo = [e for e in ev if e["evento"] == "model_called"]
    tools = [e for e in ev if e["evento"] == "tool_completed"]
    errores = Counter(f"{e['herramienta']}:{e['error']}" for e in tools if not e["ok"])
    m = {"ejecuciones": len(runs),
         "tasa_escalado": sum(e["evento"] == "run_escalated" for e in fin) / max(len(fin), 1),
         "motivos": dict(Counter(e["motivo"] for e in fin)),
         "llamadas_modelo": len(modelo),
         "tokens_entrada": sum(e["entrada"] for e in modelo), "tokens_salida": sum(e["salida"] for e in modelo),
         "coste": round(sum(e["coste"] for e in modelo), 6),
         "p95_segundos_modelo": percentil([e["segundos"] for e in modelo], 95),
         "tasa_error_herramienta": len([e for e in tools if not e["ok"]]) / max(len(tools), 1),
         "errores_por_herramienta": dict(errores)}
    m["alertas"] = [f"{k}={m[k]:.2f} supera {v}" for k, v in ALERTAS.items() if m[k] > v]
    return m


def simuladas(t: Tienda, tok: str):
    return {
        "C01": Guion([pide("estado_envio", pedido_id="P-1001"), dice("Tu pedido P-1001 va en camino.")]),
        "C02": Guion([pide("comprobar_elegibilidad", pedido_id="P-1002", motivo="perdido"),
                      pide("crear_reembolso", pedido_id="P-1002", importe="899.00", token=tok,
                           clave_idempotencia="k-obs-1"), dice("Listo: R-0002.")]),
        "C05": Guion([pide("ver_pedido", pedido_id="P-9999")], repetir_ultimo=True),        # escala: fallo repetido
        "C09": Guion([pide("ver_pedido", pedido_id="1002"), dice("¿Me das tu número de pedido?")]),  # validación
    }


if __name__ == "__main__":
    fichero = Path(tempfile.mkdtemp()) / "trazas.jsonl"
    casos = {c["id"]: c for c in cargar_casos()}
    real = "--real" in sys.argv
    ids = [a for a in sys.argv[1:] if a.startswith("C")] or (["C01", "C02"] if real else ["C01", "C02", "C05", "C09"])
    for cid in ids:
        t = Tienda()
        if real:
            from neon.llm import crear
            modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
        else:
            modelo = simuladas(t, t.comprobar_elegibilidad("P-1002", "perdido")["token"])[cid]
        traza = Traza(usuario=casos[cid]["cliente"], fichero=fichero, modelo=getattr(modelo, "nombre", "?"),
                      prompt="soporte-v1", herramientas="tienda-v1")
        ejecutar_agente(modelo, casos[cid]["mensaje"], herramientas(t), sistema=SISTEMA_SOPORTE, traza=traza,
                        confirmar=lambda h, e: True, presupuesto=Presupuesto(max_vueltas=6))
    print(f"traza: {sum(1 for _ in fichero.open())} eventos en {fichero.name}; un evento de ejemplo:")
    print("  " + [linea for linea in fichero.read_text().splitlines() if '"tool_requested"' in linea][0][:300])
    print(json.dumps(metricas(fichero), ensure_ascii=False, indent=1))
