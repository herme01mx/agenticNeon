"""Ejercicio 2: el enrutador determinista de la arquitectura de producción (GEMINI.md, sección 3).

Antes de llamar a ningún modelo, código barato decide el camino:
- sin número de pedido                      -> pedir_datos (respuesta fija, 0 tokens)
- pide dinero / devolver / reembolsar       -> flujo de reembolso (módulo 4)
- pregunta dónde está / cuándo llega        -> respuesta simple con estado_envio (0 tokens)
- cualquier otra cosa                       -> agente (el caso que de verdad necesita flexibilidad)
"""
import re

PEDIDO = re.compile(r"\bP-\d{4}\b")
REEMBOLSO = re.compile(r"reembols|devu[eé]lv|devolver|devoluci|mi dinero|cancel", re.I)
ESTADO = re.compile(r"d[oó]nde est[aá]|cu[aá]ndo llega|no ha llegado|rastre|seguimiento", re.I)


def enrutar(mensaje: str) -> str:
    if not PEDIDO.search(mensaje):
        return "pedir_datos"
    if REEMBOLSO.search(mensaje):
        return "reembolso"
    if ESTADO.search(mensaje):
        return "estado"
    return "agente"


def respuesta_estado(tienda, mensaje: str) -> str:
    pid = PEDIDO.search(mensaje).group(0)
    e = tienda.estado_envio(pid)
    return f"Tu pedido {pid} está {e['estado'].replace('_', ' ')}" + (f" (guía {e['guia']})." if e.get("guia") else ".")
