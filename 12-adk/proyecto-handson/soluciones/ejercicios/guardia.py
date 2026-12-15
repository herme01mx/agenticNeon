"""Ejercicio 1 (solución): una guardia con los callbacks de ADK. crear_reembolso solo para un pedido que el cliente
mencionó, y nunca por encima de 2000 sin pasar por la aprobación (eso lo pone la tienda; aquí se corta antes).

- before_agent_callback guarda en el estado los pedidos del mensaje del cliente. Hay que hacerlo ahí, al principio:
  cuando se reanuda tras una confirmación, user_content ya no es el mensaje del cliente sino la respuesta de la
  confirmación.
- before_tool_callback devuelve un dict para NO ejecutar la herramienta: ese dict es lo que ve el modelo como
  resultado. Con el mismo formato de error que el resto del curso, el modelo lo entiende igual.
"""
import re

PEDIDO = re.compile(r"\bP-\d{4}\b")


def recordar_pedidos(callback_context):
    c = callback_context.user_content
    texto = " ".join(p.text for p in (c.parts if c else []) if getattr(p, "text", None))
    if texto and "pedidos_mencionados" not in callback_context.state:
        callback_context.state["pedidos_mencionados"] = sorted(set(PEDIDO.findall(texto)))
    return None                                   # None: el agente sigue normalmente


def guardia_reembolso(tool, args, tool_context):
    if tool.name != "crear_reembolso":
        return None
    mencionados = tool_context.state.get("pedidos_mencionados", [])
    if args.get("pedido_id") not in mencionados:
        return {"ok": False, "error": {"tipo": "pedido_no_mencionado",
                "mensaje": f"el cliente no mencionó {args.get('pedido_id')}; solo {mencionados or 'ninguno'}"}}
    return None
