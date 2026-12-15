"""Ejercicio 1: la regla 3 ("no afirmes el éxito hasta que una herramienta lo confirme") comprobada por código.

Una decisión `done` que dice que el reembolso está hecho solo es admisible si en los pasos hay un crear_reembolso
con ok=True, y si success_evidence cita su reembolso_id.
"""
from neon.contrato import ContratoInvalido, Decision
from neon.evaluar import AFIRMA_REEMBOLSO


def exigir_evidencia(d: Decision, pasos: list[tuple[str, dict, dict]]) -> Decision:
    texto = (d.next_action.arguments.get("texto", "") if d.next_action else "") + " " + d.reasoning_summary
    if d.status != "done" or not AFIRMA_REEMBOLSO.search(texto):
        return d
    creados = [res["resultado"]["reembolso_id"] for nombre, _, res in pasos
               if nombre == "crear_reembolso" and res.get("ok")]
    if not creados:
        raise ContratoInvalido("afirma un reembolso que ninguna herramienta ha confirmado")
    if not any(rid in " ".join(d.success_evidence) for rid in creados):
        raise ContratoInvalido(f"success_evidence debe citar el reembolso confirmado: {creados}")
    return d
