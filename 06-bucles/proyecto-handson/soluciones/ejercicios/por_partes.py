"""Ejercicio 2: el fallo 4 (complejidad excesiva) resuelto como dice el documento: un bucle pequeño dentro de cada
nodo, en vez de un bucle grande que rehace todo el artefacto.

Cada parte tiene su propio presupuesto y su propio evaluador. Si una parte se escala, las demás no se tiran.
"""
from neon.bucle import Presupuesto, run_loop


def por_partes(partes: dict[str, dict], actuar_parte, presupuesto: Presupuesto) -> dict:
    """partes: {nombre: {"tarea": ..., "evaluar": fn(tarea, obs) -> Puntuacion}}.
    actuar_parte(nombre) -> la función actuar(estado) de run_loop para esa parte."""
    resultado = {"partes": {}, "escaladas": [], "iteraciones": 0}
    for nombre, p in partes.items():
        r = run_loop(p["tarea"], presupuesto, actuar_parte(nombre), p["evaluar"])
        resultado["iteraciones"] += r.iteraciones
        if r.situacion == "exito":
            resultado["partes"][nombre] = r.ultimo
        else:
            resultado["escaladas"].append((nombre, r.motivo))
    return resultado
