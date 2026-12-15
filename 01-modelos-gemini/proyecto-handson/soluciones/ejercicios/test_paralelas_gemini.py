"""Ejercicio 3: dos llamadas paralelas y sus dos resultados. Gemini espera las dos respuestas de función en UN
solo turno de usuario, en el orden de las llamadas."""
import json

from neon import llm
from neon.simulador import pide_varias


def test_dos_resultados_en_un_turno():
    r = pide_varias(("ver_pago", {"pedido_id": "P-1002"}), ("estado_envio", {"pedido_id": "P-1002"}))
    mensajes = [{"role": "user", "content": "¿P-1002?"}, r.como_mensaje()] + [
        {"role": "tool", "tool_call_id": c.id, "content": json.dumps({"ok": True, "n": i})}
        for i, c in enumerate(r.llamadas)]
    contents, _ = llm.a_gemini(mensajes)
    assert [c.role for c in contents] == ["user", "model", "user"]
    respuestas = [p.function_response for p in contents[2].parts]
    assert [x.name for x in respuestas] == ["ver_pago", "estado_envio"]
    assert [x.response["result"]["n"] for x in respuestas] == [0, 1]
    assert [p.function_call.name for p in contents[1].parts] == ["ver_pago", "estado_envio"]
