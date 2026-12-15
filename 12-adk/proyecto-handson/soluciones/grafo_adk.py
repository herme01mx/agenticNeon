"""El grafo de reembolsos del módulo 5, con google.adk.workflow (ADK 2.16).

START → extraer ─┬─ pedir_datos
                 └─ cargar ─┬─ ver_pedido ─┐
                            ├─ ver_pago ───┼─ unir (JoinNode) → politica ─┬─ rechazar
                            └─ envio ──────┘                              ├─ alto → esperar (RequestInput) → ejecutar → responder
                                                                          └─ bajo ────────────────────────→ ejecutar

    python grafo_adk.py iniciar C04            # se detiene; imprime la sesión y el id de la petición
    python grafo_adk.py decidir '<json>' si    # otro proceso: reanuda desde SQLite (DatabaseSessionService)
"""
import asyncio
import json
import os
import sys
import uuid
from decimal import Decimal
from pathlib import Path

from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.runners import Runner
from google.adk.workflow import JoinNode, Workflow
from google.genai import types

from flujo import extraer_hibrido
from tienda import Tienda


def construir(modelo, tienda: Tienda) -> Workflow:
    def extraer(ctx, node_input: str):
        p = extraer_hibrido(modelo, node_input)
        datos = p.model_dump() if p else {}
        ctx.state["caso"] = datos                       # el estado de la sesión: sobrevive a la pausa
        return Event(output=datos, route="cargar" if datos.get("pedido_id") else "pedir_datos")

    def pedir_datos(node_input):
        return {"decision": "pedir_datos",
                "respuesta": "Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?"}

    def cargar(node_input):
        return node_input

    def leer(nombre, f):
        def n(node_input):
            try:
                return f(node_input["pedido_id"])
            except Exception as e:
                return {"error": str(e)}
        n.__name__ = nombre
        return n

    ver_pedido = leer("ver_pedido", tienda.ver_pedido)
    ver_pago = leer("ver_pago", tienda.ver_pago)
    envio = leer("envio", tienda.estado_envio)
    unir = JoinNode(name="unir")

    def politica(ctx, node_input: dict):
        c = ctx.state["caso"]
        if "error" in node_input["ver_pedido"]:
            ctx.state["respuesta"] = f"No encuentro el pedido {c['pedido_id']}. ¿Puedes confirmarme el número?"
            return Event(output={}, route="rechazar")
        el = tienda.comprobar_elegibilidad(c["pedido_id"], c["motivo"])
        if not el["elegible"]:
            ctx.state["respuesta"] = f"Revisé tu pedido {c['pedido_id']} y no es posible reembolsarlo ({el['razon']})."
            return Event(output={}, route="rechazar")
        maximo = Decimal(el["maximo"])
        importe = min(Decimal(c["importe_pedido"]), maximo) if c.get("importe_pedido") else maximo
        ctx.state["importe"] = f"{importe:.2f}"
        return Event(output={"importe": f"{importe:.2f}"}, route="alto" if importe > 2000 else "bajo")

    def rechazar(ctx, node_input):
        return {"decision": "rechazar", "respuesta": ctx.state["respuesta"]}

    async def esperar(ctx, node_input):
        # Por defecto ADK no vuelve a ejecutar este nodo al reanudar: la respuesta humana pasa a ser su salida
        yield RequestInput(interrupt_id="aprobacion", message=f"¿Apruebas el reembolso de {ctx.state['importe']} "
                                                               f"del pedido {ctx.state['caso']['pedido_id']}?")

    def ejecutar(ctx, node_input):
        c, importe = ctx.state["caso"], ctx.state["importe"]
        if node_input is False:                         # viene de esperar: la persona dijo que no
            return {"decision": "rechazado_por_humano"}
        if node_input is True:
            tienda.aprobar(c["pedido_id"], importe, ctx.state.get("aprobador", "desconocido"))
        el = tienda.comprobar_elegibilidad(c["pedido_id"], c["motivo"])          # token nuevo
        r = tienda.crear_reembolso(c["pedido_id"], importe, el["token"], f"reemb-{c['pedido_id']}-{uuid.uuid4().hex[:6]}")
        return {"decision": "reembolsar", "reembolso": r}

    def responder(ctx, node_input):
        if node_input["decision"] == "rechazado_por_humano":
            return {**node_input, "respuesta": "Una persona revisó tu pedido y no aprobó el reembolso."}
        r = node_input["reembolso"]
        return {**node_input, "respuesta": f"Listo: reembolso {r['reembolso_id']} de {r['importe']} MXN para tu "
                                           f"pedido {r['pedido_id']}. Lo verás en 5 a 10 días hábiles."}

    return Workflow(name="reembolso", edges=[
        ("START", extraer, {"pedir_datos": pedir_datos, "cargar": cargar}),
        (cargar, (ver_pedido, ver_pago, envio), unir, politica,
         {"rechazar": rechazar, "alto": esperar, "bajo": ejecutar}),
        (esperar, ejecutar, responder),
    ])


async def correr(runner, svc, texto: str, user_id: str = "cliente") -> dict:
    s = await svc.create_session(app_name="tienda", user_id=user_id)
    salida = {"session": s.id, "camino": [], "final": None, "pausa": None}
    async for e in runner.run_async(user_id=user_id, session_id=s.id,
                                    new_message=types.Content(role="user", parts=[types.Part(text=texto)])):
        recoger(e, salida)
    return salida


async def reanudar(runner, pausa: dict, si: bool, user_id: str = "cliente") -> dict:
    salida = {"session": pausa["session"], "camino": [], "final": None, "pausa": None}
    msg = types.Content(role="user", parts=[types.Part(function_response=types.FunctionResponse(
        id=pausa["id"], name="adk_request_input", response={"result": si}))])
    async for e in runner.run_async(user_id=user_id, session_id=pausa["session"], invocation_id=pausa["inv"],
                                    new_message=msg):
        recoger(e, salida)
    return salida


def recoger(e, salida: dict) -> None:
    nodo = (e.node_info.path.split("/")[-1].split("@")[0] if getattr(e, "node_info", None) and e.node_info.path
            else e.author)
    if getattr(e, "output", None) is not None and nodo not in salida["camino"]:
        salida["camino"].append(nodo)
    if isinstance(getattr(e, "output", None), dict) and "respuesta" in e.output:
        salida["final"] = e.output
    if e.long_running_tool_ids:
        salida["pausa"] = {"session": salida["session"], "inv": e.invocation_id, "id": list(e.long_running_tool_ids)[0]}


if __name__ == "__main__":
    from google.adk.sessions import DatabaseSessionService

    from neon.evaluar import cargar_casos
    from neon.llm import crear
    from neon.simulador import Guion

    carpeta = Path(os.environ.get("APROBACIONES", Path(os.environ.get("LAB", ".")) / "aprobaciones_adk"))
    carpeta.mkdir(parents=True, exist_ok=True)
    svc = DatabaseSessionService(db_url=f"sqlite+aiosqlite:///{carpeta / 'sesiones.db'}")
    tienda = Tienda(str(carpeta / "tienda.db"))
    if sys.argv[1] == "iniciar":
        caso = {c["id"]: c for c in cargar_casos()}[sys.argv[2]]
        modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
        r = asyncio.run(correr(Runner(app_name="tienda", node=construir(modelo, tienda), session_service=svc), svc,
                               caso["mensaje"]))
    else:
        pausa, si = json.loads(sys.argv[2]), sys.argv[3] == "si"
        r = asyncio.run(reanudar(Runner(app_name="tienda", node=construir(Guion([]), tienda), session_service=svc),
                                 pausa, si))
    print(f"pid={os.getpid()} camino: {' -> '.join(r['camino'])}")
    if r["pausa"]:
        print(f"esperando: {json.dumps(r['pausa'])}")
    if r["final"]:
        print(f"final: {json.dumps(r['final'], ensure_ascii=False)}")
