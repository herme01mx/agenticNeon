"""El bucle Plan → Act → Observe → Check → Improve, acotado (GEMINI.md, sección 6).

    r = run_loop(tarea, Presupuesto(max_iteraciones=4, max_coste=0.01), actuar, evaluador)
    r.situacion   # "exito" | "escalado"
    r.motivo      # aprobado | max_iteraciones | max_coste | max_segundos | fallo_repetido | accion_no_permitida

Es la traducción directa del pseudocódigo del documento. Lo importante es lo que NO decide el modelo:
- el evaluador es código (o un modelo distinto, en otro contexto): el agente no se puntúa a sí mismo;
- el éxito es una condición medible (score.passed), no "ya está mejor";
- la acción propuesta se valida contra una lista antes de ejecutarse;
- el mismo fallo dos veces seguidas corta el bucle, y al agotar el presupuesto se escala a un humano.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class Presupuesto:
    max_iteraciones: int = 5
    max_segundos: float = 600.0
    max_coste: float = 0.05
    max_fallos_repetidos: int = 2
    acciones_permitidas: set[str] = field(default_factory=lambda: {"proponer"})


@dataclass
class Puntuacion:
    passed: bool
    score: float
    fallos: list[str] = field(default_factory=list)   # qué criterios no se cumplen: es la retroalimentación


@dataclass
class Propuesta:
    accion: str
    contenido: Any
    coste: float = 0.0


@dataclass
class Estado:
    tarea: Any
    intentos: list[dict] = field(default_factory=list)
    coste: float = 0.0
    repeated_failure_count: int = 0

    def record(self, propuesta: Propuesta, observacion: Any, score: Puntuacion) -> None:
        previo = self.intentos[-1]["score"] if self.intentos else None
        if not score.passed and previo is not None and sorted(previo.fallos) == sorted(score.fallos):
            self.repeated_failure_count += 1
        elif not score.passed:
            self.repeated_failure_count = 1
        self.coste += propuesta.coste
        self.intentos.append({"propuesta": propuesta, "observacion": observacion, "score": score})


@dataclass
class ResultadoBucle:
    situacion: str
    motivo: str
    estado: Estado

    @property
    def iteraciones(self) -> int:
        return len(self.estado.intentos)

    @property
    def ultimo(self) -> Any:
        return self.estado.intentos[-1]["observacion"] if self.estado.intentos else None


def run_loop(tarea: Any, budget: Presupuesto, actuar: Callable[[Estado], Propuesta],
             evaluator: Callable[[Any, Any], Puntuacion],
             execute: Callable[[Propuesta], Any] = lambda p: p.contenido) -> ResultadoBucle:
    state = Estado(tarea)
    t0 = time.monotonic()
    for _ in range(budget.max_iteraciones):
        proposal = actuar(state)
        if proposal.accion not in budget.acciones_permitidas:          # validate_action
            state.coste += proposal.coste
            return ResultadoBucle("escalado", "accion_no_permitida", state)
        observation = execute(proposal)
        score = evaluator(tarea, observation)
        state.record(proposal, observation, score)
        if score.passed:
            return ResultadoBucle("exito", "aprobado", state)
        if state.coste >= budget.max_coste:
            return ResultadoBucle("escalado", "max_coste", state)
        if time.monotonic() - t0 >= budget.max_segundos:
            return ResultadoBucle("escalado", "max_segundos", state)
        if state.repeated_failure_count >= budget.max_fallos_repetidos:
            return ResultadoBucle("escalado", "fallo_repetido", state)
    return ResultadoBucle("escalado", "max_iteraciones", state)   # escalate_to_human(state)
