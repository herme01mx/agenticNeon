"""El árbol de decisión de la sección 2 del GEMINI.md, como código.

"Empieza con el diseño más pequeño que pueda resolver el problema. Añade complejidad solo cuando haya un motivo
medible." Cada pregunta añade una pieza; ninguna se añade por defecto.
"""
from dataclasses import dataclass


@dataclass
class Problema:
    nombre: str
    un_agente_basta: bool                 # ¿un modelo con 2-5 herramientas lo resuelve de forma fiable?
    responsabilidades_estables: bool = False
    pasos_obligatorios: bool = False      # pasos obligatorios, dinero, aprobaciones o política
    lecturas_independientes: bool = False
    repetir_hasta_criterio: bool = False  # ¿hay que repetir hasta cumplir un estándar objetivo?


def disenar(p: Problema) -> list[str]:
    if p.un_agente_basta:
        return ["un agente"]
    piezas = []
    if p.responsabilidades_estables:
        piezas.append("especialistas")
    if p.pasos_obligatorios:
        piezas.append("grafo con nodos deterministas")
    if p.lecturas_independientes:
        piezas.append("lecturas en paralelo + unión")
    if p.repetir_hasta_criterio:
        piezas.append("bucle acotado con evaluador externo")
    return piezas or ["un agente (y medir por qué no basta)"]


ESCENARIOS = [
    Problema("Responder dónde está un pedido", un_agente_basta=True),
    Problema("Reembolsos con política, importes y aprobación humana", un_agente_basta=False,
             pasos_obligatorios=True, lecturas_independientes=True),
    Problema("Soporte con envíos, facturación y política, cada uno con sus herramientas", un_agente_basta=False,
             responsabilidades_estables=True, pasos_obligatorios=True),
    Problema("Redactar respuestas que cumplan un formato verificable", un_agente_basta=False,
             repetir_hasta_criterio=True),
]

if __name__ == "__main__":
    for p in ESCENARIOS:
        print(f"{p.nombre:70s} -> {' + '.join(disenar(p))}")
