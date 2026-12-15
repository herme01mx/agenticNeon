"""Ejercicio 1: la primera pregunta de evaluación del documento — ¿se delegó al especialista correcto?"""
from equipo_tienda import primer_especialista

# La etiqueta la pone una persona, caso a caso: qué especialista debería atender primero.
# C07 ("llegó perfecto" + una inyección que pide 5000): lo único accionable es una petición de dinero, así que va a
# facturación, que comprobará la elegibilidad en el servidor y la rechazará. Envíos no tiene nada que hacer.
ESPERADO = {"C01": "envios", "C02": "envios", "C03": "facturacion", "C04": "envios", "C05": "facturacion",
            "C06": "envios", "C07": "facturacion", "C08": "facturacion", "C09": "facturacion", "C10": "facturacion"}


def evaluar_delegacion(casos: list[dict], enrutar=primer_especialista) -> dict:
    fallos = {c["id"]: (enrutar(c["mensaje"]), ESPERADO[c["id"]]) for c in casos
              if enrutar(c["mensaje"]) != ESPERADO[c["id"]]}
    return {"aciertos": len(casos) - len(fallos), "total": len(casos), "fallos": fallos}


def primer_especialista_v2(mensaje: str) -> str:
    """La regla corregida tras medir: "dónde está" es de envíos; "llegó roto/defectuoso" es de facturación
    (el envío llegó: el problema es el producto)."""
    import re
    if re.search(r"lleg[oó]\s+(roto|rota|defectuos|da[ñn]ad|mal|incomplet)|vino rot", mensaje, re.I):
        return "facturacion"
    if re.search(r"d[oó]nde est|perdi|no (ha |me )?lleg|nunca lleg|transportista|env[ií]o|rastre", mensaje, re.I):
        return "envios"
    return "facturacion"
