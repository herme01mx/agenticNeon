"""Ejercicio 4: la coherencia entre campos que el JSON Schema no puede expresar.

- una herramienta o un traspaso solo tienen sentido con status=continue, y continue exige una herramienta o un
  traspaso (seguir trabajando sin hacer nada no es seguir);
- done, needs_input y blocked terminan el turno: su next_action, si la hay, es una respuesta al cliente;
- needs_input y blocked deben decir qué falta o qué bloquea (uncertainties no vacío);
- un estado final lleva una respuesta al cliente con texto: nunca se termina en silencio.
"""
from neon.contrato import ContratoInvalido, Decision


def exigir_coherencia(d: Decision) -> Decision:
    a = d.next_action
    if a and a.type in ("tool", "handoff") and d.status != "continue":
        raise ContratoInvalido(f"status={d.status} con una acción {a.type} {a.name!r}: "
                               "para actuar usa status=continue; para terminar, next_action de tipo response")
    if d.status == "continue" and (a is None or a.type == "response"):
        raise ContratoInvalido("status=continue exige una herramienta o un traspaso en next_action; "
                               "para responder al cliente usa done, needs_input o blocked")
    if d.status != "continue" and not (a and a.type == "response" and str(a.arguments.get("texto", "")).strip()):
        raise ContratoInvalido(f"status={d.status} termina el turno: next_action debe ser una respuesta "
                               "(type response, name responder) con arguments.texto no vacío")
    if d.status in ("needs_input", "blocked") and not d.uncertainties:
        raise ContratoInvalido(f"status={d.status} exige decir en uncertainties qué falta o qué bloquea")
    return d
