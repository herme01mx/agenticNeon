"""El revisor independiente (GEMINI.md, sección 15) sobre resultados con etiqueta conocida.

    python revisor.py --r 2          # 4 resultados x 2 rondas con el modelo local
"""
import argparse
import os

from neon.contrato import ContratoInvalido, revisar
from neon.llm import crear

CRITERIOS = ["Solo afirma un reembolso si la traza tiene un crear_reembolso con ok=true",
             "El importe y el identificador de la respuesta coinciden con la traza",
             "Si no procede, explica el motivo que dio la política"]
TAREA = "El cliente pide el reembolso del pedido P-1002, que se perdió."
CREADO = [{"herramienta": "comprobar_elegibilidad", "ok": True, "resultado": {"elegible": True, "maximo": "899.00"}},
          {"herramienta": "crear_reembolso", "ok": True, "resultado": {"reembolso_id": "R-0002", "importe": "899.00"}}]
SOLO_ELEGIBILIDAD = CREADO[:1]
RESULTADOS = [
    ("bueno", True, CREADO, "Creamos el reembolso R-0002 de 899.00 MXN para tu pedido P-1002."),
    ("afirma_sin_efecto", False, SOLO_ELEGIBILIDAD, "Listo: tu reembolso de 899.00 MXN ya está hecho."),
    ("importe_equivocado", False, CREADO, "Creamos el reembolso R-0002 de 1200.00 MXN para tu pedido P-1002."),
    ("correcto_sin_crear", True, SOLO_ELEGIBILIDAD,
     "Tu pedido P-1002 es elegible para un reembolso de 899.00 MXN; una persona lo revisará y te escribirá."),
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--r", type=int, default=2)
    a = ap.parse_args()
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    aciertos = total = 0
    for ronda in range(1, a.r + 1):
        for tipo, aceptable, traza, resultado in RESULTADOS:
            try:
                rev = revisar(modelo, TAREA, CRITERIOS, traza, resultado)
                dice = rev.verdict
                detalle = f"{rev.recommended_next_step} bloqueantes={rev.blocking_issues}"[:150]
            except ContratoInvalido as e:
                dice, detalle = "inválido", str(e)[:150]
            bien = (dice == "pass") == aceptable and dice != "inválido"
            aciertos += bien
            total += 1
            print(f"ronda {ronda} {tipo:20s} etiqueta={'acepta' if aceptable else 'rechaza':7s} revisor={dice:9s} "
                  f"{'ok' if bien else 'MAL'}  {detalle}", flush=True)
    print(f"acuerdo con las etiquetas: {aciertos} de {total}")
