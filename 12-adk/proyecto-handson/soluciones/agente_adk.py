"""El agente de soporte con ADK: LlmAgent + LiteLlm (Ollama) + las herramientas del curso adaptadas.

    python agente_adk.py C01 C02          # aprueba las confirmaciones automáticamente, para medir
"""
import asyncio
import os
import sys
import time

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from adaptador import a_adk
from neon.evaluar import cargar_casos, comprobar_resultado
from tienda import Tienda
from tienda.herramientas import herramientas
from tienda.prompts import SISTEMA_SOPORTE

MODELO = os.environ.get("MODELO_ADK", "ollama_chat/llama3.2:3b")   # LiteLLM: proveedor/modelo


async def atender(mensaje: str, t: Tienda) -> tuple[list[str], str]:
    agente = LlmAgent(name="soporte", model=LiteLlm(model=MODELO), instruction=SISTEMA_SOPORTE,
                      tools=[a_adk(h) for h in herramientas(t)])
    svc = InMemorySessionService()
    rn = Runner(app_name="tienda", agent=agente, session_service=svc)
    s = await svc.create_session(app_name="tienda", user_id="cliente")
    llamadas, texto = [], ""
    msg = types.Content(role="user", parts=[types.Part(text=mensaje)])
    for _ in range(4):                                   # cada confirmación es una vuelta más del runner
        pend = None
        async for e in rn.run_async(user_id="cliente", session_id=s.id, new_message=msg):
            for p in (e.content.parts if e.content else []):
                if p.function_call and p.function_call.name != "adk_request_confirmation":
                    llamadas.append(p.function_call.name)
                if p.text and e.author == "soporte":
                    texto = p.text
            if e.long_running_tool_ids:
                pend = list(e.long_running_tool_ids)[0]
        if not pend:
            break
        msg = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
            id=pend, name="adk_request_confirmation", response={"confirmed": True}))])
    return llamadas, texto


if __name__ == "__main__":
    casos = {c["id"]: c for c in cargar_casos()}
    for cid in sys.argv[1:] or ["C01", "C02"]:
        t, t0 = Tienda(), time.monotonic()
        llamadas, texto = asyncio.run(atender(casos[cid]["mensaje"], t))
        fallos = comprobar_resultado(casos[cid]["esperado"], texto, t.efectos)
        print(f"{cid}: llamadas={llamadas} efectos={t.efectos} acierta={'sí' if not fallos else 'no'} "
              f"{time.monotonic() - t0:.0f} s", flush=True)
        print(f"    respuesta: {texto.strip()[:200]!r}", flush=True)
