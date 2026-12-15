"""El cupo gratuito tiene letra pequeña: 429 compartidos, respaldos y razonamiento que se come max_tokens.
Hace 2 peticiones a OpenRouter."""
import os

from neon.llm import crear

m = crear(os.environ.get("MODELO_GRATIS", "openrouter:google/gemma-4-31b-it:free"))
pregunta = [{"role": "user", "content": "¿Cuál es la capital de Jalisco? Responde con una palabra."}]
for tope in (60, 2000):
    r = m.responder(pregunta, max_tokens=tope)
    print(f"max_tokens={tope}: pedido={m.modelo} respondió={r.modelo_real} salida={r.salida} fin={r.fin} "
          f"texto={r.texto.strip()[:60]!r}")
