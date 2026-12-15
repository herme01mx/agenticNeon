"""La temperatura reparte la probabilidad; la semilla fija el sorteo.
Con la misma semilla, la misma respuesta incluso con temperatura alta: así se hacen repetibles las pruebas."""
import os

from neon.llm import crear

m = crear(os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b"))
pregunta = [{"role": "user", "content": "Inventa un nombre para una tienda de lámparas. Solo el nombre."}]
a = m.responder(pregunta, temperatura=1.2, semilla=42, max_tokens=20).texto.strip()
b = m.responder(pregunta, temperatura=1.2, semilla=42, max_tokens=20).texto.strip()
c = m.responder(pregunta, temperatura=1.2, semilla=7, max_tokens=20).texto.strip()
print(f"semilla 42: {a!r}")
print(f"semilla 42: {b!r}")
print(f"semilla 7:  {c!r}")
print("misma semilla, misma respuesta:", a == b)
print("otra semilla, otra respuesta:", a != c)
