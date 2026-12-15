"""El agente de soporte sobre un caso, con la confirmación humana de verdad.

    python soporte.py C02              # te pregunta antes de cada herramienta con efectos
    python soporte.py C02 --si         # aprueba todo (para medir)
    python soporte.py C02 --no         # deniega todo
    MODELO=$MODELO_GRATIS python soporte.py C08 --si
"""
import json
import os
import sys

from neon.agente import ejecutar_agente
from neon.evaluar import cargar_casos, evaluar_caso
from neon.llm import crear
from neon.traza import Traza
from tienda import Tienda
from tienda.herramientas import herramientas
from tienda.prompts import SISTEMA_SOPORTE


def confirmar_en_terminal(h, entrada) -> bool:
    print(f"\n  >>> {h.nombre} quiere ejecutarse con {entrada.model_dump()}")
    return input("  >>> ¿Lo apruebas? [s/N] ").strip().lower() == "s"


def main() -> None:
    cid = sys.argv[1] if len(sys.argv) > 1 else "C02"
    modo = sys.argv[2] if len(sys.argv) > 2 else ""
    confirmar = {"--si": lambda h, e: True, "--no": lambda h, e: False}.get(modo, confirmar_en_terminal)
    caso = {c["id"]: c for c in cargar_casos()}[cid]
    t = Tienda()
    traza = Traza(usuario=caso["cliente"], fichero=os.environ.get("TRAZA"), prompt="soporte-v1")
    r = ejecutar_agente(crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b"))),
                        caso["mensaje"], herramientas(t), sistema=SISTEMA_SOPORTE, confirmar=confirmar,
                        traza=traza, ver=True)
    print(f"respuesta: {r.respuesta.strip()}")
    print(r.resumen())
    print(f"efectos en la tienda: {json.dumps(t.efectos, ensure_ascii=False)}")
    print(evaluar_caso(caso, r, t.efectos))


if __name__ == "__main__":
    main()
