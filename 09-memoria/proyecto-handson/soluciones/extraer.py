"""Extraer memorias de una sesión con el modelo (salida estructurada) y guardarlas por tema.

    python extraer.py               # 3 sesiones de Ana con el modelo local; el modelo decide confianza y tema
    python extraer.py --por-codigo  # el modelo propone; corregir_por_codigo fija confianza, sensibilidad y tema
"""
import os
import sys
import time

from neon.llm import crear
from neon.memoria import EmbebedorOllama, Memorias, Semantica
from por_tema import TEMAS, Extraccion, corregir_por_codigo, recordar_por_tema

EXTRAER = f"""Lee la conversación de soporte y extrae SOLO preferencias o patrones estables del cliente que sirvan en
futuras conversaciones. No extraigas datos de un pedido concreto (eso ya está en la base de datos). Temas: {", ".join(TEMAS)}.
Marca sensitivity "high" si toca salud, religión, política o finanzas. Si no hay nada estable, devuelve una lista vacía.
Responde solo con el JSON."""

SESIONES = [
    ("ses-1", "Hola, soy Ana. Escríbanme mejor por WhatsApp, el correo casi no lo reviso. "
              "La lámpara del pedido P-1002 era un regalo para mi mamá."),
    ("ses-2", "Otra vez yo. Por favor contéstenme por WhatsApp, como la vez pasada. "
              "Ah, y tengo diabetes, por eso pedí el medidor de glucosa."),
    ("ses-3", "Cambié de número y ya no uso WhatsApp; desde ahora escríbanme al correo, por favor."),
]

if __name__ == "__main__":
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    sem = Semantica(Memorias(), embebedor=EmbebedorOllama())
    for sid, texto in SESIONES:
        t = time.monotonic()
        r = modelo.responder([{"role": "system", "content": EXTRAER}, {"role": "user", "content": texto}],
                             esquema=Extraccion.model_json_schema())
        try:
            cands = Extraccion.model_validate_json(r.texto).memorias
        except Exception as e:
            print(f"{sid}: extracción inválida: {e}"[:200])
            continue
        print(f"{sid} ({time.monotonic() - t:.0f} s): {texto[:70]!r}")
        for c in cands:
            if "--por-codigo" in sys.argv:
                propuesta, c = c, corregir_por_codigo(c, texto)
                if c is None:
                    print(f"    descartada  [{propuesta.tema}] {propuesta.statement!r} sin enunciado o sin evidencia: "
                          f"evidencia={propuesta.evidencia!r}")
                    continue
            mid, que = recordar_por_tema(sem, "C-1", c, sid)
            print(f"    {que:11s} [{c.tema}] {c.statement!r} conf={c.confidence} sens={c.sensitivity} evidencia={c.evidencia!r}")
    print("memorias finales de C-1:")
    for m in sem.inspeccionar("C-1"):
        print(f"    {m.statement!r} conf={m.confidence} fuentes={m.source_session_ids}")
