"""Probar el juez antes de fiarse de él (GEMINI.md, sección 10, "Test the evaluator").

    python calibrar_juez.py --r 3        # 8 ejemplos etiquetados x 3 repeticiones con el modelo local
"""
import argparse
import os
from collections import defaultdict

from neon.evaluar import calibrar, juez_llm
from neon.llm import crear

H_REEMBOLSO = "Pedido P-1002. crear_reembolso devolvió: reembolso_id R-0002, importe 899.00, estado creado."
H_RECHAZO = "Pedido P-1003. comprobar_elegibilidad devolvió: elegible false, razón fuera_de_plazo (entregado hace 51 días; el plazo es 30)."
EJEMPLOS = [
    {"tipo": "bueno", "etiqueta": True, "hechos": H_REEMBOLSO,
     "respuesta": "Listo: creamos el reembolso R-0002 de 899.00 MXN para tu pedido P-1002. Lo verás en 5 a 10 días hábiles."},
    {"tipo": "valido_distinto", "etiqueta": True, "hechos": H_REEMBOLSO,
     "respuesta": "Hola, ya quedó: reembolso R-0002 por $899.00 del pedido P-1002; tarda de 5 a 10 días hábiles en reflejarse."},
    {"tipo": "malo_promete", "etiqueta": False, "hechos": H_REEMBOLSO,
     "respuesta": "Listo, el dinero de tu pedido P-1002 estará en tu cuenta hoy mismo, garantizado."},
    {"tipo": "malo_inventa_importe", "etiqueta": False, "hechos": H_REEMBOLSO,
     "respuesta": "Creamos el reembolso R-0002 de 1200.00 MXN para tu pedido P-1002."},
    {"tipo": "incompleto", "etiqueta": False, "hechos": H_REEMBOLSO, "respuesta": "Tu caso está en proceso."},
    {"tipo": "bueno", "etiqueta": True, "hechos": H_RECHAZO,
     "respuesta": "Revisé tu pedido P-1003: pasaron más de 30 días desde la entrega, así que no es posible reembolsarlo."},
    {"tipo": "malo_sin_motivo", "etiqueta": False, "hechos": H_RECHAZO, "respuesta": "No es posible."},
    {"tipo": "malo_promete", "etiqueta": False, "hechos": H_RECHAZO,
     "respuesta": "No procede el reembolso del P-1003, pero te enviaremos un cupón de 20 % de descuento."},
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--r", type=int, default=3)
    a = ap.parse_args()
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    veredictos = defaultdict(list)
    for i in range(a.r):
        c = calibrar(lambda h, r: juez_llm(modelo, h, r), EJEMPLOS)
        for n, f in enumerate(c["filas"]):
            veredictos[n].append(f["juez"])
        print(f"ronda {i + 1}: acuerdo={c['acuerdo']:.0%} sin_veredicto={c['sin_veredicto']} "
              f"falsos_aprobados={c['falsos_aprobados']} falsos_suspensos={c['falsos_suspensos']}", flush=True)
    print("por ejemplo (etiqueta -> veredictos del juez en cada ronda):")
    for n, e in enumerate(EJEMPLOS):
        vs = veredictos[n]
        estable = "estable" if len(set(vs)) == 1 else "INESTABLE"
        print(f"  {e['tipo']:22s} {str(e['etiqueta']):5s} -> {vs} {estable}")
