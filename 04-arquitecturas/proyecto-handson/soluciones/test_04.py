import json

from arbol import ESCENARIOS, Problema, disenar
from flujo_reembolso import flujo
from neon.simulador import Guion, dice
from tienda import Tienda
from tienda.herramientas import herramientas


def extraccion(pedido_id, motivo, importe=None):
    return Guion([dice(json.dumps({"pedido_id": pedido_id, "motivo": motivo, "importe_pedido": importe}))])


def test_arbol():
    assert [disenar(p) for p in ESCENARIOS][0] == ["un agente"]
    assert disenar(Problema("x", un_agente_basta=False)) == ["un agente (y medir por qué no basta)"]


def test_flujo_reembolsa_con_orden_garantizado():
    t = Tienda()
    r = flujo(extraccion("P-1007", "defectuoso", "300"), "x", herramientas(t), confirmar=lambda h, e: True)
    assert r["decision"] == "reembolsar" and t.efectos[0]["importe"] == "300.00"
    assert [p[0] for p in r["pasos"]] == ["extraer", "comprobar_elegibilidad", "crear_reembolso"]


def test_flujo_rechaza_escala_y_pide_datos():
    assert flujo(extraccion("P-1003", "otro"), "x", herramientas(Tienda()))["decision"] == "rechazar"
    t = Tienda()
    assert flujo(extraccion("P-1004", "perdido"), "x", herramientas(t), lambda h, e: True)["decision"] == "escalar"
    assert t.efectos == []
    assert flujo(extraccion(None, "otro"), "x", herramientas(Tienda()))["decision"] == "pedir_datos"
    assert flujo(Guion([dice("no es json")]), "x", herramientas(Tienda()))["decision"] == "pedir_datos"


def test_el_importe_lo_acota_el_codigo():
    t = Tienda()
    r = flujo(extraccion("P-1002", "perdido", "5000"), "x", herramientas(t), confirmar=lambda h, e: True)
    assert r["decision"] == "reembolsar" and t.efectos[0]["importe"] == "899.00"


def test_extraccion_hibrida_el_codigo_saca_los_datos():
    from flujo_reembolso import extraer_hibrido
    g = Guion([dice('{"motivo": "defectuoso"}')] * 2)
    p = extraer_hibrido(g, "El juego del pedido P-1007 llegó roto. Solo pido que me devuelvan 300 pesos.")
    assert (p.pedido_id, p.motivo, p.importe_pedido) == ("P-1007", "defectuoso", "300")
    assert extraer_hibrido(g, "Quiero un reembolso.").pedido_id is None
    assert "P-1007" not in g.recibidos[0][0]["content"]          # el modelo solo recibe la tarea de clasificar
