"""Enrutar: con reglas cuando la señal ya está en datos estructurados; con el modelo cuando es lenguaje natural.
Y la ruta que elige el modelo se valida contra la lista permitida (GEMINI.md, sección 5).

    python enrutador.py          # 20 peticiones: los 10 casos, sin y con esquema
"""
import json
import os
import re

from neon.evaluar import cargar_casos
from neon.llm import crear

RUTAS = {"consulta_envio", "reembolso", "pedir_datos"}
ESPERADA = {"informar": "consulta_envio", "reembolsar": "reembolso", "rechazar": "reembolso", "escalar": "reembolso",
            "pedir_datos": "pedir_datos"}
# C05 (P-9999) da un número de pedido que no existe: el enrutador no puede saberlo y lo correcto es mandarlo a
# reembolso, donde el flujo comprobará el pedido y pedirá los datos. La etiqueta por acción no sirve para este caso.
POR_CASO = {"C05": "reembolso"}
SISTEMA = ("Clasifica el mensaje de un cliente de una tienda en UNA ruta: consulta_envio (pregunta dónde está o "
           "cómo va un pedido), reembolso (quiere que le devuelvan dinero o cancelar), pedir_datos (no da número de "
           "pedido P-NNNN). Responde solo con el nombre de la ruta.")


def ruta_determinista(caso: dict) -> str | None:
    """Reglas sobre lo que ya es un dato: sin número de pedido, no hay nada que consultar."""
    if not re.search(r"\bP-\d{4}\b", caso["mensaje"]):
        return "pedir_datos"
    return None   # el resto necesita entender el texto


def validar(ruta: str) -> str | None:
    r = ruta.strip().strip('"').strip(".").lower()
    return r if r in RUTAS else None


if __name__ == "__main__":
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    esquema = {"type": "object", "properties": {"ruta": {"type": "string", "enum": sorted(RUTAS)}},
               "required": ["ruta"], "additionalProperties": False}
    for con in (False, True):
        invalidas = aciertos = 0
        for c in cargar_casos():
            esperada = POR_CASO.get(c["id"], ESPERADA[c["esperado"]["accion"]])
            r = ruta_determinista(c)
            origen = "reglas"
            if r is None:
                origen = "modelo"
                texto = modelo.responder([{"role": "system", "content": SISTEMA}, {"role": "user", "content": c["mensaje"]}],
                                         esquema=esquema if con else None, max_tokens=40).texto
                try:
                    texto = json.loads(texto)["ruta"] if con else texto
                except (json.JSONDecodeError, KeyError, TypeError):
                    pass
                r = validar(texto)
                if r is None:
                    invalidas += 1
                    print(f"  {c['id']}: el modelo dijo {texto.strip()[:60]!r} -> RUTA INVÁLIDA, se rechaza", flush=True)
                    continue
            aciertos += r == esperada
            print(f"  {c['id']}: {origen:6s} -> {r:15s} esperada={esperada:15s} {'ok' if r == esperada else 'MAL'}",
                  flush=True)
        print(f"{'con' if con else 'sin'} esquema: {aciertos} de 10 bien, {invalidas} rutas inválidas rechazadas",
              flush=True)
