"""Una llamada a un modelo, y lo que cuesta: texto, tokens, segundos.

    python hola.py                      # el modelo local (MODELO_LOCAL)
    python hola.py openrouter:google/gemma-4-31b-it:free
"""
import os
import sys

from neon.llm import crear

nombre = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")
m = crear(nombre)
r = m.responder([{"role": "system", "content": "Responde en español, en una sola frase."},
                 {"role": "user", "content": "¿Qué es un agente de IA?"}], max_tokens=2000)
print(f"modelo: {r.modelo_real or r.modelo}")
print(f"respuesta: {r.texto.strip()}")
print(f"tokens: entrada={r.entrada} salida={r.salida}  segundos={r.segundos:.1f}  coste=${r.coste:.6f}")
