"""ADK con modelos de guion: sin red ni Ollama."""
import asyncio
import json
from typing import AsyncGenerator

from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService, InMemorySessionService
from google.genai import types

from adaptador import a_adk
from grafo_adk import construir, correr, reanudar
from neon.simulador import Guion, dice
from tienda import Tienda
from tienda.herramientas import herramientas


def motivo(m):
    return Guion([dice(json.dumps({"motivo": m}))], repetir_ultimo=True)


def runner(wf, svc):
    return Runner(app_name="tienda", node=wf, session_service=svc)


def test_bajo_riesgo_fan_out_y_reembolso():
    t, svc = Tienda(), InMemorySessionService()
    r = asyncio.run(correr(runner(construir(motivo("defectuoso"), t), svc), svc,
                           "El juego del pedido P-1007 llegó roto. Solo pido que me devuelvan 300 pesos."))
    assert r["final"]["decision"] == "reembolsar" and t.efectos[0]["importe"] == "300.00"
    assert {"ver_pedido", "ver_pago", "envio", "unir", "politica"} <= set(r["camino"])


def test_alto_riesgo_pausa_y_reanuda_en_otro_runner(tmp_path):
    url = f"sqlite+aiosqlite:///{tmp_path / 's.db'}"
    tdb = str(tmp_path / "t.db")
    svc1 = DatabaseSessionService(db_url=url)
    r = asyncio.run(correr(runner(construir(motivo("perdido"), Tienda(tdb)), svc1), svc1,
                           "La silla del pedido P-1004 se perdió en el envío. Son 3200 pesos."))
    assert r["pausa"] and r["final"] is None and Tienda(tdb).efectos == []
    svc2 = DatabaseSessionService(db_url=url)                         # "otro proceso": servicio y grafo nuevos
    t2 = Tienda(tdb)
    r2 = asyncio.run(reanudar(runner(construir(Guion([]), t2), svc2), r["pausa"], True))
    assert r2["final"]["decision"] == "reembolsar" and r2["final"]["reembolso"]["importe"] == "3200.00"


def test_la_persona_dice_que_no():
    t, svc = Tienda(), InMemorySessionService()
    rn = runner(construir(motivo("perdido"), t), svc)
    r = asyncio.run(correr(rn, svc, "La silla del pedido P-1004 se perdió. Son 3200 pesos."))
    r2 = asyncio.run(reanudar(rn, r["pausa"], False))
    assert r2["final"]["decision"] == "rechazado_por_humano" and t.efectos == []


def test_rechazo_y_pedir_datos():
    t, svc = Tienda(), InMemorySessionService()
    r = asyncio.run(correr(runner(construir(motivo("otro"), t), svc), svc, "Quiero devolver el pedido P-1003."))
    assert r["final"]["decision"] == "rechazar" and "fuera_de_plazo" in r["final"]["respuesta"]
    r = asyncio.run(correr(runner(construir(motivo("otro"), t), svc), svc, "Quiero un reembolso."))
    assert r["final"]["decision"] == "pedir_datos"


class GuionADK(BaseLlm):
    """Un modelo de guion para LlmAgent: devuelve contenidos fijados de antemano."""
    model: str = "guion"
    pasos: list = []
    vistos: list = []

    async def generate_content_async(self, llm_request, stream=False) -> AsyncGenerator[LlmResponse, None]:
        self.vistos.append(llm_request)
        yield LlmResponse(content=self.pasos[min(len(self.vistos) - 1, len(self.pasos) - 1)])


def llamada(nombre, **args):
    return types.Content(role="model", parts=[types.Part(function_call=types.FunctionCall(id=f"c-{nombre}",
                                                                                          name=nombre, args=args))])


def texto(t):
    return types.Content(role="model", parts=[types.Part(text=t)])


async def conversar(agente, mensaje, decision=None):
    svc = InMemorySessionService()
    rn = Runner(app_name="t", agent=agente, session_service=svc)
    s = await svc.create_session(app_name="t", user_id="u")
    eventos, pend = [], None
    async for e in rn.run_async(user_id="u", session_id=s.id,
                                new_message=types.Content(role="user", parts=[types.Part(text=mensaje)])):
        eventos.append(e)
        if e.long_running_tool_ids:
            pend = list(e.long_running_tool_ids)[0]
    if pend and decision is not None:
        msg = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
            id=pend, name="adk_request_confirmation", response={"confirmed": decision}))])
        async for e in rn.run_async(user_id="u", session_id=s.id, new_message=msg):
            eventos.append(e)
    return eventos


def respuestas(eventos, nombre):
    return [p.function_response.response for e in eventos for p in (e.content.parts if e.content else [])
            if p.function_response and p.function_response.name == nombre]


def test_el_adaptador_conserva_validacion_y_errores():
    t = Tienda()
    hs = {h.nombre: a_adk(h) for h in herramientas(t)}
    assert hs["crear_reembolso"]._require_confirmation is True and hs["ver_pedido"]._require_confirmation is False
    g = GuionADK(pasos=[llamada("ver_pedido", pedido_id="1002"), texto("¿Tu número de pedido?")])
    ev = asyncio.run(conversar(LlmAgent(name="soporte", model=g, instruction="x", tools=list(hs.values())), "hola"))
    assert respuestas(ev, "ver_pedido")[0]["error"]["tipo"] == "validacion"       # el patrón ^P-\d{4}$ sigue ahí


def test_confirmacion_de_adk_con_la_tienda():
    for decision, esperados in ((False, 0), (True, 1)):
        t = Tienda()
        tok = t.comprobar_elegibilidad("P-1002", "perdido")["token"]
        g = GuionADK(pasos=[llamada("crear_reembolso", pedido_id="P-1002", importe="899.00", token=tok,
                                    clave_idempotencia="k-adk-1"), texto("Hecho.")])
        agente = LlmAgent(name="soporte", model=g, instruction="x", tools=[a_adk(h) for h in herramientas(t)])
        asyncio.run(conversar(agente, "reembolsa", decision))
        assert len(t.efectos) == esperados
