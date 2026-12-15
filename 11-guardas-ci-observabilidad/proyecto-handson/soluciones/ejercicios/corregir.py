"""Ejercicio 2: el bucle "corregir hasta que pasen las puertas", con la señal en bruto y un límite de reintentos.

"When a gate fails, return the raw diagnostic signal to the agent: rule ID, file, line, and assertion. Stop after a
limited number of retries and escalate to a human."
"""
from pathlib import Path

from neon.bucle import Presupuesto, Propuesta, Puntuacion, run_loop
from neon.puertas import comparar_pruebas, fuera_de_alcance, puertas


def corregir(base: Path, proponer, max_reintentos: int = 3):
    """proponer(estado) -> Propuesta("proponer", (carpeta_con_el_cambio, ficheros_cambiados))."""
    def evaluar(tarea, obs):
        carpeta, cambiados = obs
        fallos = fuera_de_alcance(cambiados) or comparar_pruebas(base, carpeta) or puertas(carpeta)
        return Puntuacion(passed=not fallos, score=0.0 if fallos else 1.0, fallos=[str(f) for f in fallos])
    return run_loop("arreglar maximo_reembolsable", Presupuesto(max_iteraciones=max_reintentos), proponer, evaluar)
