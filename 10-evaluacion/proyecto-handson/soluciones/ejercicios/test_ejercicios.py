import json

from ejercicios.concordancia import discrepancias
from neon.agente import Paso
from neon.evaluar import cargar_casos
from neon.simulador import Guion, dice
from sistema import grafo
from tienda import Tienda

C02 = next(c for c in cargar_casos() if c["id"] == "C02")


def test_1_la_respuesta_concuerda_con_las_herramientas():
    pasos = [Paso(1, "crear_reembolso", {"pedido_id": "P-1002"},
                  {"ok": True, "resultado": {"reembolso_id": "R-0002", "importe": "899.00"}})]
    assert discrepancias(pasos, "Creamos el reembolso R-0002 de $899.00 para P-1002.") == []
    assert discrepancias(pasos, "Creamos el reembolso R-0003 de 1,200.00 para P-1002.") == \
        ["identificador R-0003 no sale de ninguna herramienta", "importe 1200.00 no sale de ninguna herramienta"]


def test_2_la_misma_peticion_dos_veces_no_reembolsa_dos_veces():
    t = Tienda()
    g = Guion([dice(json.dumps({"motivo": "perdido"}))], repetir_ultimo=True)
    primera = grafo(g, C02["mensaje"], t, confirmar=lambda h, e: True)
    segunda = grafo(g, C02["mensaje"], t, confirmar=lambda h, e: True)          # el cliente insiste
    assert len(t.efectos) == 1 and "R-" in primera.respuesta
    assert "no es posible" in segunda.respuesta and "ya_reembolsado" in segunda.respuesta
