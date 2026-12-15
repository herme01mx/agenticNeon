"""Ejercicio 3: la regla 7 ("no repitas una acción indefinidamente; devuelve un bloqueo estructurado"), aplicada
por la aplicación cuando el modelo no la cumple: si propone por tercera vez la misma herramienta con los mismos
argumentos, el código corta y fabrica él el bloqueo."""
import json

from neon.contrato import Decision, NextAction


def vigilar_repeticiones(decisiones: list[Decision], limite: int = 2) -> Decision | None:
    vistas: dict[str, int] = {}
    for d in decisiones:
        a = d.next_action
        if a and a.type == "tool":
            clave = a.name + json.dumps(a.arguments, sort_keys=True)
            vistas[clave] = vistas.get(clave, 0) + 1
            if vistas[clave] > limite:
                return Decision(status="blocked",
                                reasoning_summary=f"la acción {a.name} se ha propuesto {vistas[clave]} veces "
                                                  "con los mismos argumentos",
                                uncertainties=["el agente no avanza; hace falta una persona"],
                                next_action=NextAction(type="response", name="responder",
                                                       arguments={"texto": "Estoy teniendo problemas para resolver "
                                                                           "tu caso; una persona del equipo lo "
                                                                           "revisará y te contactará."}))
    return None
