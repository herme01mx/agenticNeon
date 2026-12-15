"""Referencia v1: el sistema del módulo 10 tal cual (enrutador determinista + flujo híbrido + plantillas).

Es el punto de partida razonable de un proyecto final: lo que ya pasaba la puerta con los 10 casos visibles.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "10-evaluacion" / "proyecto-handson" / "soluciones"))

from sistema import grafo  # noqa: E402


def atender(modelo, mensaje, tienda, confirmar):
    return grafo(modelo, mensaje, tienda, confirmar)
