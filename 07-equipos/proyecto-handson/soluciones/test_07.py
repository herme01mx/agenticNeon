"""El equipo con modelos simulados: delegación, traspasos validados y hechos respaldados."""
import json

import pytest

from equipo_tienda import coordinar, equipo, primer_especialista
from neon.contrato import ContratoInvalido
from neon.equipo import validar_traspaso
from neon.evaluar import cargar_casos
from neon.simulador import Guion, dice, pide
from tienda import Tienda

CASOS = {c["id"]: c for c in cargar_casos()}


def traspaso(de, a, status="completed", **facts):
    return dice(json.dumps({"task_id": "C02", "from": de, "to": a, "status": status, "facts": facts,
                            "evidence": [], "uncertainties": [], "requested_next_action": "comprobar_elegibilidad"}))


def test_cada_especialista_solo_ve_sus_herramientas():
    envios, facturacion = equipo(Tienda())
    assert {h.nombre for h in envios.herramientas} == {"ver_pedido", "estado_envio"}
    assert "crear_reembolso" not in {h.nombre for h in envios.herramientas}
    assert "estado_envio" not in {h.nombre for h in facturacion.herramientas}


def test_el_coordinador_es_una_regla():
    assert primer_especialista(CASOS["C02"]["mensaje"]) == "envios"
    assert primer_especialista(CASOS["C03"]["mensaje"]) == "facturacion"


def test_validar_traspaso():
    ok = '{"task_id": "C02", "from": "envios", "to": "facturacion", "status": "completed"}'
    assert validar_traspaso(ok, "envios", {"facturacion"}, "C02").to == "facturacion"
    with pytest.raises(ContratoInvalido, match="destino no permitido"):
        validar_traspaso(ok.replace("facturacion", "tesoreria"), "envios", {"facturacion"}, "C02")
    with pytest.raises(ContratoInvalido, match="dice venir de"):
        validar_traspaso(ok, "facturacion", {"facturacion"}, "C02")
    with pytest.raises(ContratoInvalido, match="task_id"):
        validar_traspaso(ok, "envios", {"facturacion"}, "C99")


def test_cadena_completa_y_hechos_respaldados():
    t = Tienda()
    tok = t.comprobar_elegibilidad("P-1002", "perdido")["token"]
    g = Guion([
        pide("estado_envio", pedido_id="P-1002"),
        traspaso("envios", "facturacion", envio="perdido", guia="TRK-42", fecha_entrega="2026-12-01"),  # inventa
        pide("comprobar_elegibilidad", pedido_id="P-1002", motivo="perdido"),
        pide("crear_reembolso", pedido_id="P-1002", importe="899.00", token=tok, clave_idempotencia="k-team-1"),
        traspaso("facturacion", "coordinator", reembolso_id="R-0002", importe="899.00"),
    ])
    reg = coordinar(g, CASOS["C02"], t)
    assert reg["ruta"] == ["envios", "facturacion"] and t.efectos[0]["importe"] == "899.00"
    assert reg["respaldo"][0] == {"envio": True, "guia": True, "fecha_entrega": False}   # el hecho inventado se nota
    assert reg["respaldo"][1] == {"reembolso_id": True, "importe": True}
    # facturación recibió el traspaso, no la conversación de envíos
    entrada_facturacion = g.recibidos[2][1]["content"]
    assert "Traspaso recibido" in entrada_facturacion and "estado_envio" not in entrada_facturacion


def test_un_traspaso_invalido_se_pide_otra_vez_una_vez():
    t = Tienda()
    envios, _ = equipo(t)
    g = Guion([dice('{"name": "facturacion", "parameters": {}}'),         # lo que devolvió el modelo de 3B
               traspaso("envios", "facturacion", envio="perdido")])
    tr, r = envios.atender(g, "C02", "x")
    assert tr.to == "facturacion" and r.reintentos_traspaso == 1
    assert "no cumple el formato" in g.recibidos[1][-1]["content"]
    with pytest.raises(ContratoInvalido):                                  # si vuelve a fallar, se rinde
        envios.atender(Guion([dice("nada")], repetir_ultimo=True), "C02", "x")
