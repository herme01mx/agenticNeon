"""Ejercicio 2 (solución): leer lo que pasó en una ejecución de ADK como una lista corta, para pruebas y trazas.

Cada evento de ADK puede llevar llamadas a función, respuestas de función y texto. resumir() lo convierte en
["llamada:ver_pedido", "resultado:ver_pedido:error=validacion", "texto:soporte"]: lo mismo que el curso anota en
neon.traza, sin depender de la forma interna de los eventos de ADK en el resto del código.
"""


def resumir(eventos) -> list[str]:
    salida = []
    for e in eventos:
        for p in (e.content.parts if e.content else []):
            if p.function_call:
                salida.append(f"llamada:{p.function_call.name}")
            elif p.function_response:
                r = p.function_response.response or {}
                err = r.get("error") if isinstance(r, dict) else None
                if isinstance(err, dict) and "tipo" in err:
                    estado = f"error={err['tipo']}"
                elif isinstance(err, str):           # ADK: "This tool call requires confirmation..."
                    estado = "pendiente_confirmacion" if "confirmation" in err else "error"
                else:
                    estado = "ok"
                salida.append(f"resultado:{p.function_response.name}:{estado}")
            elif p.text and p.text.strip():
                salida.append(f"texto:{e.author}")
    return salida


def llamadas(eventos) -> list[str]:
    """Solo las herramientas de negocio: sin las llamadas internas de ADK (adk_request_confirmation...)."""
    return [x.split(":", 1)[1] for x in resumir(eventos) if x.startswith("llamada:") and ":adk_" not in x
            and not x.split(":", 1)[1].startswith("adk_")]
