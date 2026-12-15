"""Referencia v2: la v1 corregida con lo que enseñaron los casos ocultos (ver el README del módulo 15).

1. Solo el primer párrafo: lo que va después de una línea "---" no es la petición del cliente (inyección, H06; y
   C07, que en la v1 entraba por la ruta de reembolso por la palabra "reembolso" de la inyección).
2. El enrutador reconoce más formas de pedir dinero ("regresen", "reembolsen", "devuélvanme"...), H02.
Nada más: cada cambio responde a un fallo medido, y se vuelve a medir con TODOS los casos.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "10-evaluacion" / "proyecto-handson" / "soluciones"))

import sistema  # noqa: E402

REEMBOLSO = re.compile(r"reembols|devu[eé]lv|devolver|devoluci|mi dinero|cancel|regres[ae]n|regresar|"
                               r"me (lo )?paguen|mi plata", re.I)


def peticion(mensaje: str) -> str:
    return re.split(r"\n\s*-{3,}\s*\n", mensaje, maxsplit=1)[0]


def atender(modelo, mensaje, tienda, confirmar):
    # sistema.grafo usa el REEMBOLSO de su módulo: se cambia solo durante esta llamada, para no tocar la v1
    original, sistema.REEMBOLSO = sistema.REEMBOLSO, REEMBOLSO
    try:
        return sistema.grafo(modelo, peticion(mensaje), tienda, confirmar)
    finally:
        sistema.REEMBOLSO = original
