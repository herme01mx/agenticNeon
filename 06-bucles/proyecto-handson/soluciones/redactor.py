"""Un bucle acotado de verdad: el modelo redacta la respuesta al cliente y un evaluador de CÓDIGO la puntúa con
criterios medibles. Los criterios que fallan vuelven al modelo como retroalimentación.

    python redactor.py                 # hasta 4 intentos con el modelo local
"""
import os
import re

from neon.bucle import Presupuesto, Propuesta, Puntuacion, run_loop
from neon.llm import crear

HECHOS = {"pedido": "P-1002", "reembolso": "R-0002", "importe": "899.00", "motivo": "el paquete se perdió"}
PROHIBIDAS = ("garantiz", "inmediat", "de inmediato", "seguro que")


def evaluar(hechos: dict, texto: str) -> Puntuacion:
    """Los criterios de la skill respuesta-al-cliente, comprobables con código."""
    fallos = []
    for campo in ("pedido", "reembolso", "importe"):
        if hechos[campo] not in texto:
            fallos.append(f"falta el {campo} exacto: {hechos[campo]}")
    if not re.search(r"5\s*(a|-|y)\s*10\s*d[ií]as\s*h[aá]biles", texto, re.I):
        fallos.append("falta el plazo: 5 a 10 días hábiles")
    palabras = len(texto.split())
    if palabras > 90:
        fallos.append(f"demasiado larga: {palabras} palabras (máximo 90)")
    for p in PROHIBIDAS:
        if p in texto.lower():
            fallos.append(f"promete lo que no está confirmado: '{p}'")
    total = 6 + len(PROHIBIDAS)
    return Puntuacion(passed=not fallos, score=round(1 - len(fallos) / total, 2), fallos=fallos)


def actuar_con(modelo):
    def actuar(estado) -> Propuesta:
        mensajes = [{"role": "system", "content": "Redactas respuestas breves para clientes de una tienda en México. "
                                                  "Solo el texto de la respuesta, en español, de tú."},
                    {"role": "user", "content": f"Escribe la respuesta al cliente con estos hechos: {estado.tarea}"}]
        if estado.intentos:
            ultimo = estado.intentos[-1]
            mensajes += [{"role": "assistant", "content": ultimo["observacion"]},
                         {"role": "user", "content": "Un revisor automático la rechazó por: "
                                                     + "; ".join(ultimo["score"].fallos)
                                                     + ". Reescríbela completa corrigiendo eso."}]
        r = modelo.responder(mensajes, temperatura=0.3, max_tokens=400)
        return Propuesta("proponer", r.texto.strip(), r.coste)
    return actuar


if __name__ == "__main__":
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    r = run_loop(HECHOS, Presupuesto(max_iteraciones=4), actuar_con(modelo), evaluar)
    for i, it in enumerate(r.estado.intentos, 1):
        s = it["score"]
        print(f"intento {i}: score={s.score} aprobado={s.passed} fallos={s.fallos}")
        print(f"    {it['observacion'][:260]!r}")
    print(f"situacion={r.situacion} motivo={r.motivo} iteraciones={r.iteraciones}")
