"""¿Qué similitud da nomic-embed-text a dos frases que dicen lo mismo, y a dos que no? Sirve para calibrar
UMBRAL_DUPLICADO (fusionar) y el mínimo de búsqueda, en vez de copiarlos de un tutorial.

    python similitud.py               # con Ollama (nomic-embed-text)
    python similitud.py --falso       # con el embebedor de pruebas (bolsa de palabras)
"""
import sys

from neon.memoria import EmbebedorFalso, EmbebedorOllama, coseno

PARES = [
    ("misma idea", "Prefiere que le escriban por WhatsApp", "Le gusta que la contacten por WhatsApp"),
    ("misma idea", "Prefiere respuestas breves", "Quiere que le contesten en pocas palabras"),
    ("misma idea", "Compra regalos para su madre", "Suele comprar obsequios para su mamá"),
    ("parecidas, distinta", "Prefiere que le escriban por WhatsApp", "Prefiere que le escriban por correo"),
    ("parecidas, distinta", "Vive en Guadalajara", "Vive en Monterrey"),
    ("distinta", "Prefiere que le escriban por WhatsApp", "Compra regalos para su madre"),
    ("distinta", "Prefiere respuestas breves", "Vive en Guadalajara"),
]
CONSULTAS = [("¿Por dónde contacto a este cliente?", "Prefiere que le escriban por WhatsApp"),
             ("¿Por dónde contacto a este cliente?", "Compra regalos para su madre")]

if __name__ == "__main__":
    emb = EmbebedorFalso() if "--falso" in sys.argv else EmbebedorOllama()
    print(f"embebedor: {emb.nombre}")
    for tipo, a, b in PARES:
        va, vb = emb([a, b])
        print(f"  {coseno(va, vb):.3f}  {tipo:20s} {a!r} / {b!r}")
    print("consulta (search_query) frente a memoria (search_document):")
    for q, d in CONSULTAS:
        print(f"  {coseno(emb([q], tipo='consulta')[0], emb([d])[0]):.3f}  {q!r} -> {d!r}")
