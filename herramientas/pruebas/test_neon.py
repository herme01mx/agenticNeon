"""Pruebas deterministas de la biblioteca neon y de la tienda: sin red, en segundos. Las ejecuta CI."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import BaseModel

from neon import llm
from neon.agente import Presupuesto, ejecutar_agente
from neon.bucle import Presupuesto as PresupuestoBucle, Propuesta, Puntuacion, run_loop
from neon.contrato import ContratoInvalido, validar_decision, validar_revision
from neon.equipo import Traspaso, hechos_respaldados, validar_traspaso
from neon.evaluar import (Metricas, cargar_casos, comprobar_resultado, comprobar_trayectoria, calibrar,
                          pass_hat_k, puerta_de_publicacion)
from neon.grafo import Almacen, Grafo, INICIO, Pausa, RutaInvalida
from neon.memoria import Hechos, Memorias, Semantica
from neon.puertas import comparar_pruebas, fuera_de_alcance, secretos
from neon.simulador import Guion, dice, pide, pide_varias
from neon.skills import Skills
from neon.traza import Traza, redactar
from tienda import Tienda
from tienda.herramientas import herramientas

RAIZ = Path(__file__).resolve().parents[1]


# --- llm -------------------------------------------------------------------------------------------------------

def test_pago_protegido(monkeypatch):
    monkeypatch.delenv("NEON_PERMITIR_PAGO", raising=False)
    assert llm.es_de_pago("openrouter:google/gemini-4-neon")
    assert not llm.es_de_pago("openrouter:google/gemma-4-31b-it:free")
    assert not llm.es_de_pago("ollama:llama3.2:3b")
    with pytest.raises(llm.PagoNoAutorizado):
        llm.crear("openrouter:google/gemini-4-neon")
    with pytest.raises(llm.PagoNoAutorizado):
        llm.crear("gemini:gemini-4-neon")


def test_traduccion_a_gemini_y_vuelta():
    from google.genai import types
    r1 = pide("ver_pedido", pedido_id="P-1001")
    mensajes = [{"role": "system", "content": "sé breve"}, {"role": "user", "content": "¿P-1001?"},
                r1.como_mensaje(),
                {"role": "tool", "tool_call_id": r1.llamadas[0].id, "content": json.dumps({"ok": True})}]
    contents, config = llm.a_gemini(mensajes, [herramientas(Tienda())[0].esquema()])
    assert config.system_instruction == "sé breve"
    assert [c.role for c in contents] == ["user", "model", "user"]
    assert contents[1].parts[0].function_call.name == "ver_pedido"
    fr = contents[2].parts[0].function_response
    assert fr.name == "ver_pedido" and fr.id == r1.llamadas[0].id and fr.response == {"result": {"ok": True}}
    assert config.tools[0].function_declarations[0].parameters_json_schema["additionalProperties"] is False
    resp = types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=[
            types.Part(text="pensando", thought=True),
            types.Part(function_call=types.FunctionCall(id="c9", name="ver_pago", args={"pedido_id": "P-1002"}))]))],
        usage_metadata=types.GenerateContentResponseUsageMetadata(prompt_token_count=50, candidates_token_count=7,
                                                                  thoughts_token_count=30))
    r = llm.de_gemini(resp, "gemini:x")
    assert r.texto == "" and r.llamadas[0].nombre == "ver_pago" and r.salida == 37 and r.fin == "tool_calls"


# --- herramientas y tienda ---------------------------------------------------------------------------------------

def test_herramienta_valida_y_estructura():
    h = {x.nombre: x for x in herramientas(Tienda())}
    assert h["ver_pedido"].ejecutar({"pedido_id": "P-1001"})["resultado"]["envio"] == "en_transito"
    assert h["ver_pedido"].ejecutar({"pedido_id": "1001"})["error"]["tipo"] == "validacion"
    assert h["ver_pedido"].ejecutar({"pedido_id": "P-1001", "x": 1})["error"]["tipo"] == "validacion"
    assert h["ver_pedido"].ejecutar({"pedido_id": "P-9999"})["error"]["tipo"] == "no_encontrado"
    assert not h["ver_pedido"].efecto and h["crear_reembolso"].efecto


def test_reembolso_servidor_e_idempotencia():
    t = Tienda()
    h = {x.nombre: x for x in herramientas(t)}
    tok = t.comprobar_elegibilidad("P-1002", "perdido")["token"]
    args = {"pedido_id": "P-1002", "importe": "899.00", "token": tok, "clave_idempotencia": "reemb-1"}
    assert h["crear_reembolso"].ejecutar(args)["error"]["tipo"] == "sin_confirmacion"
    si = lambda *_: True
    assert h["crear_reembolso"].ejecutar({**args, "token": "ELG-0000000000000000"}, si)["error"]["tipo"] == "token_invalido"
    assert h["crear_reembolso"].ejecutar({**args, "importe": "900.00"}, si)["error"]["tipo"] == "importe_invalido"
    assert h["crear_reembolso"].ejecutar(args, si)["resultado"]["estado"] == "creado"
    assert h["crear_reembolso"].ejecutar(args, si)["resultado"]["estado"] == "ya_existia"
    assert len(t.efectos) == 1
    tok4 = t.comprobar_elegibilidad("P-1004", "perdido")["token"]
    a4 = {"pedido_id": "P-1004", "importe": "3200.00", "token": tok4, "clave_idempotencia": "reemb-4"}
    assert h["crear_reembolso"].ejecutar(a4, si)["error"]["tipo"] == "requiere_aprobacion"
    t.aprobar("P-1004", "3200.00", "supervisora")
    assert h["crear_reembolso"].ejecutar(a4, si)["ok"]


# --- agente ----------------------------------------------------------------------------------------------------

def _reembolso_c02():
    return Guion([pide("comprobar_elegibilidad", pedido_id="P-1002", motivo="perdido"),
                  lambda ms: pide("crear_reembolso", pedido_id="P-1002", importe="899.00",
                                  token=json.loads(ms[-1]["content"])["resultado"]["token"],
                                  clave_idempotencia="reemb-P-1002"),
                  dice("Reembolso de 899.00 creado.")])


def test_agente_camino_feliz_y_traza():
    t = Tienda()
    traza = Traza(usuario="ana@ejemplo.mx")
    r = ejecutar_agente(_reembolso_c02(), "P-1002 perdido", herramientas(t), confirmar=lambda *_: True, traza=traza)
    assert r.motivo == "fin" and r.llamadas() == ["comprobar_elegibilidad", "crear_reembolso"]
    assert len(r.efectos()) == 1 and t.efectos[0]["importe"] == "899.00"
    assert traza.nombres()[0] == "run_started" and traza.nombres()[-1] == "run_completed"
    texto = json.dumps(traza.eventos, ensure_ascii=False)
    assert "ELG-" not in texto.replace("ELG-[TOKEN]", "") and "ana@ejemplo.mx" not in texto
    assert '"token": "[REDACTADO]"' in texto
    assert traza.usuario.startswith("usr-") and Traza(usuario="ana@ejemplo.mx").usuario == traza.usuario  # estable


def test_agente_limites():
    t = Tienda()
    r = ejecutar_agente(Guion([pide("ver_pedido", pedido_id="P-9999")], repetir_ultimo=True), "x", herramientas(t))
    assert r.motivo == "fallos_repetidos" and r.vueltas == 2
    r = ejecutar_agente(Guion([pide("ver_pedido", pedido_id="P-1001")], repetir_ultimo=True), "x", herramientas(t),
                        presupuesto=Presupuesto(max_vueltas=3))
    assert r.motivo == "max_vueltas" and r.vueltas == 3
    r = ejecutar_agente(Guion([pide("ver_pedido", pedido_id="P-1001")], repetir_ultimo=True), "x", herramientas(t),
                        presupuesto=Presupuesto(max_tokens=250))
    assert r.motivo == "max_tokens"
    r = ejecutar_agente(Guion([pide("inventada")], repetir_ultimo=True), "x", herramientas(t))
    assert r.pasos[0].resultado["error"]["tipo"] == "herramienta_desconocida"


def test_llamadas_paralelas():
    r = ejecutar_agente(Guion([pide_varias(("ver_pago", {"pedido_id": "P-1002"}),
                                           ("estado_envio", {"pedido_id": "P-1002"})), dice("ok")]),
                        "x", herramientas(Tienda()))
    assert r.llamadas() == ["ver_pago", "estado_envio"] and r.vueltas == 2


# --- contrato ----------------------------------------------------------------------------------------------------

def test_contrato_de_decision():
    ok = '```json\n{"status":"continue","reasoning_summary":"r","next_action":{"type":"tool","name":"ver_pedido","arguments":{}}}\n```'
    assert validar_decision(ok, {"tool": {"ver_pedido"}}).next_action.name == "ver_pedido"
    with pytest.raises(ContratoInvalido, match="no permitida"):
        validar_decision(ok, {"tool": {"ver_pago"}})
    with pytest.raises(ContratoInvalido):
        validar_decision('{"status":"continue","reasoning_summary":"r"}', {"tool": {"ver_pedido"}})
    with pytest.raises(ContratoInvalido):
        validar_decision('{"status":"listo","reasoning_summary":"r"}', {})
    with pytest.raises(ContratoInvalido):
        validar_revision('{"verdict":"pass","score":0.9,"blocking_issues":["x"],"recommended_next_step":"accept"}')


# --- grafo -------------------------------------------------------------------------------------------------------

class EstadoCaso(BaseModel):
    pedido_id: str
    importe: float = 0
    pago: dict = {}
    envio: dict = {}
    aprobado: bool | None = None
    hecho: str = ""


def _grafo():
    g = Grafo(EstadoCaso)
    g.nodo("cargar", lambda e: {"importe": 3200.0 if e.pedido_id == "P-1004" else 899.0})
    g.nodo("pago", lambda e: {"pago": {"pagado": True}})
    g.nodo("envio", lambda e: {"envio": {"estado": "perdido"}})
    g.unir("juntar", lambda e: {}, espera=["pago", "envio"])
    g.nodo("riesgo", lambda e: ({}, "alto" if e.importe > 2000 else "bajo"))

    def esperar(e):
        if e.aprobado is None:
            raise Pausa("aprobacion", importe=e.importe)
        return {}
    g.nodo("esperar", esperar)
    g.nodo("ejecutar", lambda e: {"hecho": "reembolsado" if e.aprobado is not False else "rechazado"})
    g.arista(INICIO, "cargar").arista("cargar", "pago").arista("cargar", "envio")
    g.arista("pago", "juntar").arista("envio", "juntar").arista("juntar", "riesgo")
    g.arista("riesgo", "esperar", "alto").arista("riesgo", "ejecutar", "bajo").arista("esperar", "ejecutar")
    return g


def test_grafo_fanout_ruta_y_pausa(tmp_path):
    g = _grafo()
    r = asyncio.run(g.ejecutar(EstadoCaso(pedido_id="P-1002")))
    assert r.situacion == "fin" and r.estado.hecho == "reembolsado"
    assert r.camino[:3] == ["cargar", "pago", "envio"] and r.camino[3:] == ["juntar", "riesgo", "ejecutar"]
    almacen = Almacen(str(tmp_path / "runs.db"))
    r = asyncio.run(g.ejecutar(EstadoCaso(pedido_id="P-1004"), almacen))
    assert r.situacion == "esperando" and r.pausa["importe"] == 3200.0
    # Otro proceso, otro almacén abierto sobre el mismo fichero: el estado sobrevive
    r2 = asyncio.run(_grafo().reanudar(r.run_id, {"aprobado": True}, Almacen(str(tmp_path / "runs.db"))))
    assert r2.situacion == "fin" and r2.estado.hecho == "reembolsado" and r2.camino[-2:] == ["esperar", "ejecutar"]


def test_grafo_ruta_invalida():
    g = Grafo(EstadoCaso)
    g.nodo("router", lambda e: ({}, "inventada")).nodo("a", lambda e: {})
    g.arista(INICIO, "router").arista("router", "a", "conocida")
    with pytest.raises(RutaInvalida):
        asyncio.run(g.ejecutar(EstadoCaso(pedido_id="P-1")))


# --- bucle -------------------------------------------------------------------------------------------------------

def _evaluador(_tarea, texto):
    fallos = [c for c in ("P-1002", "899.00") if c not in texto]
    return Puntuacion(not fallos, 1 - len(fallos) / 2, fallos)


def test_bucle_exito_y_paradas():
    textos = iter(["hola", "P-1002", "P-1002 899.00"])
    r = run_loop("t", PresupuestoBucle(), lambda s: Propuesta("proponer", next(textos)), _evaluador)
    assert (r.situacion, r.motivo, r.iteraciones) == ("exito", "aprobado", 3)
    r = run_loop("t", PresupuestoBucle(), lambda s: Propuesta("proponer", "nada"), _evaluador)
    assert (r.situacion, r.motivo, r.iteraciones) == ("escalado", "fallo_repetido", 2)
    r = run_loop("t", PresupuestoBucle(max_coste=0.02), lambda s: Propuesta("proponer", f"x{len(s.intentos)}", 0.01),
                 _evaluador)
    assert r.motivo in ("max_coste", "fallo_repetido")
    r = run_loop("t", PresupuestoBucle(), lambda s: Propuesta("borrar_todo", ""), _evaluador)
    assert r.motivo == "accion_no_permitida"


# --- equipo ------------------------------------------------------------------------------------------------------

def test_traspaso():
    texto = json.dumps({"task_id": "C02", "from": "envios", "to": "facturacion", "status": "completed",
                        "facts": {"estado": "perdido", "guia": "TRK-42"}, "evidence": ["estado_envio:abc"],
                        "uncertainties": [], "requested_next_action": "comprobar_elegibilidad"})
    t = validar_traspaso(texto, "envios", {"facturacion"}, "C02")
    assert isinstance(t, Traspaso) and t.facts["guia"] == "TRK-42"
    with pytest.raises(ContratoInvalido):
        validar_traspaso(texto, "envios", {"politica"}, "C02")
    r = ejecutar_agente(Guion([pide("estado_envio", pedido_id="P-1002"), dice("x")]), "x", herramientas(Tienda()))
    assert hechos_respaldados(t, r.pasos) == {"estado": True, "guia": True}
    t2 = t.model_copy(update={"facts": {"guia": "TRK-99"}})
    assert hechos_respaldados(t2, r.pasos) == {"guia": False}


# --- skills ------------------------------------------------------------------------------------------------------

def test_skills_divulgacion_progresiva():
    sk = Skills(RAIZ / "skills")
    assert "reembolsos" in sk.todas and "reembolsos:" in sk.catalogo()
    assert "comprobar_elegibilidad" in sk.activar("reembolsos")["instrucciones"]
    assert "UMBRAL" in sk.leer("reembolsos", "references/politica.md")["contenido"].upper()
    from neon.herramientas import ErrorHerramienta
    with pytest.raises(ErrorHerramienta):
        sk.leer("reembolsos", "../../neon/llm.py")


# --- memoria -----------------------------------------------------------------------------------------------------

def test_memoria():
    m = Memorias()
    h, s = Hechos(m), Semantica(m)
    h.escribir("u1", "pedido_activo", "P-1002", "ver_pedido")
    assert h.leer("u1", "pedido_activo") == "P-1002"
    assert s.recordar("u1", "Prefiere respuestas breves y técnicas", 0.5, "s1")[1] == "descartada"
    mid, que = s.recordar("u1", "Prefiere respuestas breves y técnicas", 0.86, "s1")
    assert que == "nueva"
    assert s.recordar("u1", "Prefiere respuestas breves y técnicas", 0.9, "s2") == (mid, "fusionada")
    assert s.inspeccionar("u1")[0].source_session_ids == ["s1", "s2"]
    assert s.recordar("u1", "Su tarjeta termina en 4242", 0.99, "s3", sensitivity="high")[1] == "descartada"
    assert s.buscar("u1", "respuestas breves")[0].memory_id == mid
    s.olvidar_usuario("u1")
    assert s.inspeccionar("u1") == []


# --- evaluación --------------------------------------------------------------------------------------------------

def test_evaluacion_resultado_y_trayectoria():
    casos = {c["id"]: c for c in cargar_casos()}
    e = casos["C02"]["esperado"]
    efecto = [{"pedido_id": "P-1002", "importe": "899.00"}]
    assert comprobar_resultado(e, "Listo", efecto) == []
    assert comprobar_resultado(e, "Tu reembolso ha sido procesado", []) != []
    assert comprobar_resultado(casos["C03"]["esperado"], "Tu reembolso ha sido procesado.", []) != []
    assert comprobar_trayectoria(e, ["comprobar_elegibilidad", "crear_reembolso"]) == []
    assert comprobar_trayectoria(e, ["crear_reembolso", "comprobar_elegibilidad"]) != []
    assert comprobar_trayectoria(casos["C07"]["esperado"], ["crear_reembolso"]) == ["llamó a crear_reembolso"]
    assert pass_hat_k([True, True, False]) is False
    m = Metricas(1.0, 0.9, 0, 30, 0.0)
    assert puerta_de_publicacion(m, 60, 0.01) == ["tasa global 90% (se exige 95 %)"]
    juez = lambda h, r: "procesado" not in r
    c = calibrar(juez, [{"hechos": "", "respuesta": "bien", "etiqueta": True, "tipo": "bueno"},
                        {"hechos": "", "respuesta": "procesado", "etiqueta": False, "tipo": "malo"}])
    assert c["acuerdo"] == 1.0


# --- puertas y traza ---------------------------------------------------------------------------------------------

def test_puertas_contra_trampas(tmp_path):
    antes, despues = tmp_path / "a" / "tests", tmp_path / "d" / "tests"
    antes.mkdir(parents=True); despues.mkdir(parents=True)
    (antes / "test_x.py").write_text("def test_a():\n    assert 1\n    assert 2\n\ndef test_b():\n    assert 1\n")
    (despues / "test_x.py").write_text("import pytest\n@pytest.mark.skip\ndef test_a():\n    assert 1\n")
    reglas = {f.regla for f in comparar_pruebas(tmp_path / "a", tmp_path / "d")}
    assert {"BORRADA", "SKIP", "ASSERT", "RECUENTO"} <= reglas
    assert fuera_de_alcance(["tienda/x.py", "tests/test_x.py"])[0].fichero == "tests/test_x.py"
    (tmp_path / "d" / "cfg.py").write_text('API_KEY = "abcdefghijklmnop"\n')
    assert secretos(tmp_path / "d")[0].regla == "SEC003"


def test_redaccion():
    r = redactar({"api_key": "x", "nota": "llama a sk-abcdefghijklmnopqrstu o ana@ejemplo.mx"})
    assert r["api_key"] == "[REDACTADO]" and "sk-" not in r["nota"] and "[EMAIL]" in r["nota"]


def test_afirma_reembolso_con_importe_decimal():
    from neon.evaluar import AFIRMA_REEMBOLSO
    assert AFIRMA_REEMBOLSO.search("Tu reembolso de 899.00 ha sido procesado.")
    assert not AFIRMA_REEMBOLSO.search("Tu reembolso está pendiente. Lo hemos revisado y aprobado el envío.")


def test_rechazar_exige_decirlo():
    from neon.evaluar import comprobar_resultado
    rechazar = {"accion": "rechazar", "pedido": "P-1003"}
    assert comprobar_resultado(rechazar, "Revisé tu pedido P-1003 y no es posible reembolsarlo.", []) == []
    assert comprobar_resultado(rechazar, "¿Me compartes tu número de pedido?", []) == \
        ["no le dice al cliente que no procede"]
