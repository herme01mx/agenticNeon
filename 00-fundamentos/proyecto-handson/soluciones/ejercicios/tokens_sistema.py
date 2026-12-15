"""Ejercicio 1: ¿cuántos tokens cuesta, en CADA petición, el prompt de sistema del agente de soporte?"""
import os

from neon.llm import crear
from tienda.prompts import SISTEMA_SOPORTE

m = crear(os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b"))
usuario = {"role": "user", "content": "Hola"}
sin = m.responder([usuario], max_tokens=1).entrada
con = m.responder([{"role": "system", "content": SISTEMA_SOPORTE}, usuario], max_tokens=1).entrada
print(f"entrada sin sistema: {sin} tokens; con sistema: {con} tokens; el prompt cuesta {con - sin} por petición")
print(f"un caso de 3 vueltas lo paga 3 veces: {3 * (con - sin)} tokens")
