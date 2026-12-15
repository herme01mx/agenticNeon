"""Un flujo secuencial para reembolsos: el modelo extrae, el código decide el orden.

    1. extraer (modelo, salida estructurada): pedido, motivo, importe pedido por el cliente
    2. comprobar_elegibilidad (código)
    3. decidir (código): rechazar | escalar | reembolsar
    4. crear_reembolso (herramienta, con confirmación) si toca
    5. responder (plantilla): el texto sale de los hechos, no del modelo

Comparado con el agente libre del módulo 2, el modelo hace UNA cosa (entender el mensaje) y el orden obligatorio
(elegibilidad antes de reembolsar) ya no depende de que el modelo se acuerde.
"""
import json
import re
import uuid
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from neon.herramientas import por_nombre


class Peticion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pedido_id: str | None = Field(description="El número de pedido P-NNNN que menciona el cliente, o null")
    motivo: Literal["perdido", "defectuoso", "no_coincide", "otro"]
    importe_pedido: str | None = Field(description="El importe que pide el cliente, solo cifras, o null")


EXTRAER = """Extrae de un mensaje de cliente de una tienda: el número de pedido (formato P-NNNN), el motivo del
reembolso (perdido: no llegó o se perdió; defectuoso: llegó roto o con fallas; no_coincide: no es lo que pidió;
otro: cualquier otra cosa, como que ya no lo quiere) y el importe que pide, si dice uno. Si no hay número de
pedido, pedido_id es null. Responde solo con el JSON."""


def extraer(modelo, mensaje: str) -> Peticion | None:
    r = modelo.responder([{"role": "system", "content": EXTRAER}, {"role": "user", "content": mensaje}],
                         esquema=Peticion.model_json_schema())
    try:
        return Peticion.model_validate_json(r.texto)
    except ValidationError:
        return None


class Motivo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    motivo: Literal["perdido", "defectuoso", "no_coincide", "otro"]


CLASIFICAR_MOTIVO = """Clasifica el motivo del reembolso que pide un cliente de una tienda: perdido (no llegó o se
perdió), defectuoso (llegó roto o con fallas), no_coincide (no es lo que pidió) u otro (cualquier otra cosa, como que
ya no lo quiere). Responde solo con el JSON."""
PEDIDO = re.compile(r"\bP-\d{4}\b")
IMPORTE = re.compile(r"(\d+(?:\.\d{1,2})?)\s*(?:pesos|mxn)\b|\$\s*(\d+(?:\.\d{1,2})?)", re.I)


def extraer_hibrido(modelo, mensaje: str) -> Peticion | None:
    """Lo que ya es un dato lo extrae el código (pedido e importe, con expresiones regulares); el modelo solo
    clasifica el motivo, que sí es lenguaje natural."""
    pedido = PEDIDO.search(mensaje)
    importe = IMPORTE.search(mensaje)
    r = modelo.responder([{"role": "system", "content": CLASIFICAR_MOTIVO}, {"role": "user", "content": mensaje}], esquema=Motivo.model_json_schema())
    try:
        motivo = Motivo.model_validate_json(r.texto).motivo
    except ValidationError:
        return None
    return Peticion(pedido_id=pedido.group(0) if pedido else None, motivo=motivo,
                    importe_pedido=(importe.group(1) or importe.group(2)) if importe else None)


def flujo(modelo, mensaje: str, herramientas, confirmar=None, extractor=None) -> dict:
    h = por_nombre(herramientas)
    pasos = []
    p = (extractor or extraer)(modelo, mensaje)
    pasos.append(("extraer", p.model_dump() if p else None))
    if p is None or not p.pedido_id:
        return {"decision": "pedir_datos", "pasos": pasos,
                "respuesta": "Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?"}
    e = h["comprobar_elegibilidad"].ejecutar({"pedido_id": p.pedido_id, "motivo": p.motivo})
    pasos.append(("comprobar_elegibilidad", e))
    if not e["ok"]:
        return {"decision": "pedir_datos", "pasos": pasos,
                "respuesta": f"No encuentro el pedido {p.pedido_id}. ¿Puedes confirmarme el número de pedido?"}
    el = e["resultado"]
    if not el["elegible"]:
        return {"decision": "rechazar", "pasos": pasos,
                "respuesta": f"Revisé tu pedido {p.pedido_id} y no es posible reembolsarlo: {el['razon']}."}
    maximo = Decimal(el["maximo"])
    importe = min(Decimal(p.importe_pedido), maximo) if p.importe_pedido else maximo
    if el["requiere_aprobacion"] or importe > Decimal("2000"):
        return {"decision": "escalar", "pasos": pasos,
                "respuesta": f"Tu pedido {p.pedido_id} es elegible para un reembolso de {importe:.2f}; por el "
                             "importe, una persona del equipo lo revisará y te escribirá."}
    c = h["crear_reembolso"].ejecutar({"pedido_id": p.pedido_id, "importe": f"{importe:.2f}", "token": el["token"],
                                       "clave_idempotencia": f"reemb-{p.pedido_id}-{uuid.uuid4().hex[:6]}"},
                                      confirmar=confirmar)
    pasos.append(("crear_reembolso", c))
    if not c["ok"]:
        return {"decision": "bloqueado", "pasos": pasos,
                "respuesta": f"No pude crear el reembolso de {p.pedido_id}: {c['error']['mensaje']}"}
    rr = c["resultado"]
    return {"decision": "reembolsar", "pasos": pasos,
            "respuesta": f"Listo: creé el reembolso {rr['reembolso_id']} de {rr['importe']} MXN para tu pedido "
                         f"{p.pedido_id}. Lo verás en tu cuenta en 5 a 10 días hábiles."}
