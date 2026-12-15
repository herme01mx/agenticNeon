"""El contrato de las herramientas y el protocolo, sin modelo."""
import json
import time

from pydantic import BaseModel, ConfigDict

from amplia import gestionar_pedido
from neon.agente import ejecutar_agente
from neon.herramientas import Herramienta
from neon.simulador import Guion, dice, pide
from tienda import Tienda
from tienda.herramientas import herramientas


def test_el_protocolo_mensaje_a_mensaje():
    g = Guion([pide("estado_envio", pedido_id="P-1001"), dice("Va en camino.")])
    r = ejecutar_agente(g, "¿P-1001?", herramientas(Tienda()), sistema="s")
    assert [m["role"] for m in r.mensajes] == ["system", "user", "assistant", "tool", "assistant"]
    llamada = r.mensajes[2]["tool_calls"][0]
    assert r.mensajes[3]["tool_call_id"] == llamada["id"]
    assert json.loads(r.mensajes[3]["content"])["resultado"]["estado"] == "en_transito"
    # Lo que vio el modelo en la segunda vuelta: todo el historial, incluido el resultado
    assert [m["role"] for m in g.recibidos[1]] == ["system", "user", "assistant", "tool"]
    # Y las declaraciones de las 7 herramientas, en cada vuelta
    assert len(g.herramientas_recibidas[0]) == 7


def test_errores_tipados_que_el_modelo_puede_leer():
    g = Guion([pide("ver_pedido", pedido_id="P-9999"), pide("ver_pedido", pedido_id="P-1001"), dice("ok")])
    r = ejecutar_agente(g, "x", herramientas(Tienda()))
    error = json.loads(g.recibidos[1][-1]["content"])
    assert error == {"ok": False, "error": {"tipo": "no_encontrado", "mensaje": "no existe el pedido P-9999"},
                     "traza_id": error["traza_id"]}
    assert r.motivo == "fin" and r.pasos[1].ok


def test_sin_confirmacion_no_hay_efecto():
    t = Tienda()
    tok = t.comprobar_elegibilidad("P-1002", "perdido")["token"]
    g = Guion([pide("crear_reembolso", pedido_id="P-1002", importe="899.00", token=tok, clave_idempotencia="k-1002"),
               dice("No se pudo.")])
    r = ejecutar_agente(g, "x", herramientas(t), confirmar=lambda h, e: False)
    assert r.pasos[0].resultado["error"]["tipo"] == "sin_confirmacion" and t.efectos == [] and r.efectos() == []


def test_idempotencia_ante_un_reintento_del_modelo():
    t = Tienda()
    tok = t.comprobar_elegibilidad("P-1002", "perdido")["token"]
    misma = dict(pedido_id="P-1002", importe="899.00", token=tok, clave_idempotencia="k-1002")
    g = Guion([pide("crear_reembolso", **misma), pide("crear_reembolso", **misma), dice("Hecho.")])
    r = ejecutar_agente(g, "x", herramientas(t), confirmar=lambda h, e: True)
    assert [p.resultado["resultado"]["estado"] for p in r.pasos] == ["creado", "ya_existia"]
    assert len(t.efectos) == 1


def test_timeout():
    class E(BaseModel):
        model_config = ConfigDict(extra="forbid")
    lenta = Herramienta("lenta", "tarda", E, lambda e: time.sleep(2), timeout=0.2)
    t0 = time.monotonic()
    assert lenta.ejecutar({})["error"]["tipo"] == "tiempo" and time.monotonic() - t0 < 1


def test_la_herramienta_amplia_pide_confirmacion_hasta_para_leer():
    pedidas = []
    h = gestionar_pedido(Tienda())
    assert h.ejecutar({"pedido_id": "P-1001", "accion": "ver"})["error"]["tipo"] == "sin_confirmacion"
    h.ejecutar({"pedido_id": "P-1001", "accion": "ver"}, confirmar=lambda h, e: pedidas.append(e.accion) or True)
    assert pedidas == ["ver"]
    # Y su esquema no dice qué opciones necesita cada acción
    assert h.esquema()["parameters"]["properties"]["opciones"]["type"] == "object"
