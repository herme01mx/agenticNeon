# Ejercicios — Módulo 12

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin red, con un modelo de guion para `LlmAgent`: `pytest ejercicios/` (3 pruebas).

## 1. Una guardia con los callbacks de ADK

El cliente escribe sobre P-1002, y el modelo, confundido o manipulado, pide `crear_reembolso` para P-1004. La tienda no lo pararía, porque el token de P-1004 es válido. Escribe una guardia con los callbacks de `LlmAgent` que **no ejecute** `crear_reembolso` para un pedido que el cliente no mencionó. En su lugar, el modelo debe recibir un error tipado `pedido_no_mencionado`.

Pistas:

- `before_tool_callback(tool, args, tool_context)`: si devuelve un `dict`, la herramienta no se ejecuta y el modelo ve ese `dict` como resultado.
- `before_agent_callback(callback_context)` se ejecuta al empezar cada turno del agente.
- Prueba el caso bueno **pasando por la confirmación**. Es ahí donde aparece la sorpresa.

<details><summary>Solución</summary>

✅ [`guardia.py`](proyecto-handson/soluciones/ejercicios/guardia.py):

```python
def recordar_pedidos(callback_context):
    c = callback_context.user_content
    texto = " ".join(p.text for p in (c.parts if c else []) if getattr(p, "text", None))
    if texto and "pedidos_mencionados" not in callback_context.state:
        callback_context.state["pedidos_mencionados"] = sorted(set(PEDIDO.findall(texto)))

def guardia_reembolso(tool, args, tool_context):
    if tool.name != "crear_reembolso":
        return None
    mencionados = tool_context.state.get("pedidos_mencionados", [])
    if args.get("pedido_id") not in mencionados:
        return {"ok": False, "error": {"tipo": "pedido_no_mencionado", "mensaje": ...}}
```

**Por qué en el estado y no leyendo el mensaje en la guardia.** Cuando ADK reanuda tras `adk_request_confirmation`, el mensaje que llega es la *respuesta de la confirmación*, no el texto del cliente. Si la guardia leyera el mensaje en ese momento, no encontraría ningún pedido y bloquearía también el caso bueno. Guardar los pedidos al principio, en el estado de la sesión, lo resuelve, y además sobrevive a la pausa.

**Lo que encontró la prueba.** La primera versión del caso bueno fallaba, y no por la guardia. La clave de idempotencia de la prueba (`"k-g-2"`) tenía 5 caracteres, y la herramienta exige al menos 6. El adaptador conservó la validación y la tienda devolvió `validacion`. Antes de culpar a la guardia, mira qué devolvió cada herramienta (ejercicio 2).

La guardia se ejecuta **antes** de la confirmación humana: la persona ni siquiera ve una petición para un pedido que el cliente no mencionó.
</details>

## 2. Leer una ejecución de ADK

Los eventos de ADK traen mucho: autor, ruta del nodo, partes con llamadas, respuestas y texto, acciones de estado. Escribe `resumir(eventos) -> list[str]` que deje solo lo que importa para una prueba o una traza:

```
["llamada:ver_pedido", "resultado:ver_pedido:error=validacion", "texto:soporte"]
```

Y `llamadas(eventos)`: solo las herramientas de negocio, sin las internas de ADK (`adk_request_confirmation`, `adk_request_input`).

<details><summary>Solución</summary>

✅ [`eventos.py`](proyecto-handson/soluciones/ejercicios/eventos.py). Hay tres tipos de resultado que distinguir:

| Lo que llega | Se resume como |
|---|---|
| `{"ok": false, "error": {"tipo": "validacion", ...}}` (el curso) | `error=validacion` |
| `{"error": "This tool call requires confirmation, please approve or reject."}` (ADK) | `pendiente_confirmacion` |
| Cualquier otro resultado | `ok` |

La primera versión marcaba la respuesta de ADK como `ok`, porque su `error` es un texto y no un diccionario. Así una traza diría que se creó un reembolso que en realidad estaba esperando confirmación. La prueba fija ahora la secuencia completa del caso bueno:

```
llamada:crear_reembolso → llamada:adk_request_confirmation →
resultado:crear_reembolso:pendiente_confirmacion → resultado:crear_reembolso:ok
```

Con `llamadas(eventos)`, la evaluación del módulo 10 (`comprobar_trayectoria`) funciona igual sobre un agente de ADK. La evaluación no depende del framework.
</details>

## 3. (Abierto) Gemini directo

Con una clave de la API de Gemini y la decisión tomada de pagar, cambia `LiteLlm(...)` por `model="gemini-4-neon"` en `agente_adk.py`. ADK usa `google-genai` directamente. Ejecuta `C02 C04 C07` y compara con el modelo local, sin cambiar nada más. El curso no lo ejecuta por ti: necesita `NEON_PERMITIR_PAGO=1` y una clave que no tiene.
