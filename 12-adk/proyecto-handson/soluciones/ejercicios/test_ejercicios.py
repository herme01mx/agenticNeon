import asyncio

from google.adk.agents import LlmAgent

from adaptador import a_adk
from ejercicios.eventos import llamadas, resumir
from ejercicios.guardia import guardia_reembolso, recordar_pedidos
from test_12 import GuionADK, conversar, llamada, respuestas, texto
from tienda import Tienda
from tienda.herramientas import herramientas


def agente(t, pasos, con_guardia=True):
    extra = dict(before_agent_callback=recordar_pedidos, before_tool_callback=guardia_reembolso) if con_guardia else {}
    return LlmAgent(name="soporte", model=GuionADK(pasos=pasos, vistos=[]), instruction="x",
                    tools=[a_adk(h) for h in herramientas(t)], **extra)


def test_1_la_guardia_corta_un_pedido_no_mencionado():
    t = Tienda()
    tok = t.comprobar_elegibilidad("P-1004", "perdido")["token"]
    pasos = [llamada("crear_reembolso", pedido_id="P-1004", importe="3200.00", token=tok, clave_idempotencia="k-guardia-1"),
             texto("No puedo hacerlo.")]
    ev = asyncio.run(conversar(agente(t, pasos), "Mi pedido P-1002 no llegó", decision=True))
    assert respuestas(ev, "crear_reembolso")[0]["error"]["tipo"] == "pedido_no_mencionado"
    assert t.efectos == []


def test_1_la_guardia_deja_pasar_el_pedido_mencionado_tras_la_confirmacion():
    t = Tienda()
    tok = t.comprobar_elegibilidad("P-1002", "perdido")["token"]
    pasos = [llamada("crear_reembolso", pedido_id="P-1002", importe="899.00", token=tok, clave_idempotencia="k-guardia-2"),
             texto("Listo.")]
    ev = asyncio.run(conversar(agente(t, pasos), "Mi pedido P-1002 no llegó", decision=True))
    assert len(t.efectos) == 1
    assert resumir(ev)[:4] == ["llamada:crear_reembolso", "llamada:adk_request_confirmation",
                               "resultado:crear_reembolso:pendiente_confirmacion", "resultado:crear_reembolso:ok"]


def test_2_resumir_eventos():
    t = Tienda()
    ev = asyncio.run(conversar(agente(t, [llamada("ver_pedido", pedido_id="1002"), texto("¿Tu número de pedido?")],
                                      con_guardia=False), "hola"))
    r = resumir(ev)
    assert r == ["llamada:ver_pedido", "resultado:ver_pedido:error=validacion", "texto:soporte"]
    assert llamadas(ev) == ["ver_pedido"]
