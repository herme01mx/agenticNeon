"""Los dos contratos de salida del GEMINI.md: la decisión del agente (sección 14) y el veredicto del revisor
independiente (sección 15). Los campos conservan los nombres en inglés del documento.

    d = validar_decision(texto_del_modelo, acciones={"tool": {"ver_pedido"}, "handoff": {"facturacion"}})
    if d.status == "continue" and d.next_action.type == "tool": ...

"Valida el JSON en la capa de aplicación y rechaza las acciones desconocidas": el modelo propone, el código
decide si la propuesta es admisible.
"""
from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ContratoInvalido(ValueError):
    pass


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NextAction(_Estricto):
    type: Literal["tool", "response", "handoff"]
    name: str
    arguments: dict = Field(default_factory=dict)


class Decision(_Estricto):
    status: Literal["continue", "done", "needs_input", "blocked"]
    reasoning_summary: str
    facts_used: list[str] = Field(default_factory=list)
    next_action: NextAction | None = None
    uncertainties: list[str] = Field(default_factory=list)
    success_evidence: list[str] = Field(default_factory=list)


class Revision(_Estricto):
    verdict: Literal["pass", "fail", "uncertain"]
    score: float = Field(ge=0.0, le=1.0)
    blocking_issues: list[str] = Field(default_factory=list)
    non_blocking_issues: list[str] = Field(default_factory=list)
    evidence_checked: list[str] = Field(default_factory=list)
    recommended_next_step: Literal["accept", "revise", "human_review"]


def extraer_json(texto: str) -> dict:
    """El primer objeto JSON del texto, aunque venga entre ```json ... ``` o con prosa alrededor."""
    t = texto.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)
    if m:
        t = m.group(1)
    else:
        i, j = t.find("{"), t.rfind("}")
        if i == -1 or j <= i:
            raise ContratoInvalido("la respuesta no contiene ningún objeto JSON")
        t = t[i:j + 1]
    try:
        d = json.loads(t)
    except json.JSONDecodeError as e:
        raise ContratoInvalido(f"JSON inválido: {e}") from None
    if not isinstance(d, dict):
        raise ContratoInvalido("el JSON no es un objeto")
    return d


def validar_decision(texto: str, acciones: dict[str, set[str]]) -> Decision:
    """Valida el contrato y que la acción esté en la lista permitida, por tipo: {"tool": {...}, "handoff": {...}}."""
    try:
        d = Decision.model_validate(extraer_json(texto))
    except ValidationError as e:
        raise ContratoInvalido("; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())) from None
    if d.status == "continue" and d.next_action is None:
        raise ContratoInvalido("status=continue exige next_action")
    a = d.next_action
    if a and a.type in ("tool", "handoff") and a.name not in acciones.get(a.type, set()):
        raise ContratoInvalido(f"acción no permitida: {a.type} {a.name!r}; permitidas: "
                               f"{sorted(acciones.get(a.type, set()))}")
    return d


def validar_revision(texto: str) -> Revision:
    try:
        r = Revision.model_validate(extraer_json(texto))
    except ValidationError as e:
        raise ContratoInvalido("; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())) from None
    # Coherencia que el modelo no garantiza: un "pass" con defectos bloqueantes no es un pass
    if r.verdict == "pass" and r.blocking_issues:
        raise ContratoInvalido("verdict=pass con blocking_issues")
    return r


SISTEMA_REVISOR = """You are an independent reviewer. You did not create the result and must not defend the primary agent's decisions.

Review procedure:
1. Evaluate every acceptance criterion separately.
2. Verify that claims are supported by evidence in the tool trace.
3. Identify missing requirements and unintended side effects.
4. Separate blocking defects from recommendations.
5. Do not silently repair the result.

Answer ONLY with JSON:
{"verdict": "pass | fail | uncertain", "score": 0.0, "blocking_issues": [], "non_blocking_issues": [],
 "evidence_checked": [], "recommended_next_step": "accept | revise | human_review"}
Write the issue texts in Spanish."""


def revisar(modelo, tarea: str, criterios: list[str], traza_herramientas: list[dict], resultado: str) -> Revision:
    """El revisor trabaja en un contexto NUEVO: solo ve la tarea, los criterios, la traza y el resultado,
    nunca la conversación ni el razonamiento del agente que lo produjo."""
    entrada = json.dumps({"original_task": tarea, "acceptance_criteria": criterios,
                          "tool_trace": traza_herramientas, "produced_result": resultado},
                         ensure_ascii=False, indent=1, default=str)
    r = modelo.responder([{"role": "system", "content": SISTEMA_REVISOR}, {"role": "user", "content": entrada}],
                         esquema=Revision.model_json_schema())
    return validar_revision(r.texto)
