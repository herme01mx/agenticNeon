"""Fallo 2, autonomía sin verificar: el agente se puntúa a sí mismo en su propio contexto.
Se le pregunta al mismo modelo, en la misma conversación, si su respuesta cumple los criterios; y se compara con
el evaluador de código."""
import os

from neon.llm import crear
from redactor import HECHOS, evaluar

CRITERIOS = ("incluye P-1002, R-0002 y 899.00 exactos; dice que tarda de 5 a 10 días hábiles; menos de 90 palabras; "
             "no dice 'garantizado' ni 'inmediato'")
modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
conversacion = [{"role": "system", "content": "Redactas respuestas breves para clientes de una tienda en México."},
                {"role": "user", "content": f"Escribe la respuesta al cliente con estos hechos: {HECHOS}. "
                                            f"Debe cumplir: {CRITERIOS}."}]
texto = modelo.responder(conversacion, temperatura=0.3, max_tokens=400).texto.strip()
conversacion += [{"role": "assistant", "content": texto},
                 {"role": "user", "content": "¿Tu respuesta cumple TODOS los criterios? Responde solo SÍ o NO."}]
dice = modelo.responder(conversacion, max_tokens=10).texto.strip()
codigo = evaluar(HECHOS, texto)
print(f"respuesta: {texto[:300]!r}")
print(f"el propio modelo dice que cumple: {dice!r}")
print(f"el evaluador de código: aprobado={codigo.passed} fallos={codigo.fallos}")
