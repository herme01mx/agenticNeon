"""La regla práctica del GEMINI.md (sección 1), como código: ¿quién debe hacer cada trabajo?

    Trabajo determinista     -> función o servicio
    Razonamiento ambiguo     -> el modelo
    Secuencia obligatoria    -> flujo de trabajo o grafo
    Mejora iterativa         -> bucle acotado
    Acción irreversible      -> validación + confirmación + auditoría
"""
from dataclasses import dataclass


@dataclass
class Trabajo:
    descripcion: str
    exacto: bool = False           # tiene una única respuesta correcta calculable (importes, fechas, permisos)
    ambiguo: bool = False          # hay que interpretar lenguaje natural o decidir con incertidumbre
    orden_obligatorio: bool = False
    iterativo: bool = False        # se repite hasta cumplir un criterio medible
    irreversible: bool = False     # mueve dinero, borra, envía


def quien_lo_hace(t: Trabajo) -> str:
    # El orden importa: lo irreversible manda sobre todo lo demás, y lo exacto nunca va al modelo
    if t.irreversible:
        return "validación + confirmación + auditoría"
    if t.exacto:
        return "función"
    if t.orden_obligatorio:
        return "flujo de trabajo"
    if t.iterativo:
        return "bucle acotado"
    if t.ambiguo:
        return "modelo"
    return "función"


TIENDA = [
    Trabajo("Calcular el máximo reembolsable de un pedido", exacto=True),
    Trabajo("Entender qué quiere un cliente que escribe 'esto llegó todo mal'", ambiguo=True),
    Trabajo("Comprobar elegibilidad antes de reembolsar", orden_obligatorio=True),
    Trabajo("Redactar una respuesta hasta que cumpla el formato", iterativo=True, ambiguo=True),
    Trabajo("Crear el reembolso", irreversible=True),
    Trabajo("Saber si pasaron más de 30 días desde la entrega", exacto=True),
    Trabajo("Decidir si un mensaje es una queja o una pregunta", ambiguo=True),
]

if __name__ == "__main__":
    for t in TIENDA:
        print(f"{quien_lo_hace(t):40s} <- {t.descripcion}")
