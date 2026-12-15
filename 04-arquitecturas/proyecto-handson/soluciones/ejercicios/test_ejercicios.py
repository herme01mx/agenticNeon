import json

from arbol import Problema, disenar
from ejercicios.enrutador_fijo import enrutar, respuesta_estado
from ejercicios.importe_acotado import flujo_explicado
from neon.evaluar import cargar_casos
from neon.simulador import Guion, dice
from tienda import Tienda
from tienda.herramientas import herramientas


def test_1_el_arbol_con_problemas_nuevos():
    faq = Problema("Contestar el horario de la tienda", un_agente_basta=True)
    viaje = Problema("Comparar vuelos y hoteles y reservar con pago", un_agente_basta=False,
                     pasos_obligatorios=True, lecturas_independientes=True)
    codigo = Problema("Corregir un fallo hasta que pasen las pruebas", un_agente_basta=False,
                      repetir_hasta_criterio=True)
    assert disenar(faq) == ["un agente"]
    assert disenar(viaje) == ["grafo con nodos deterministas", "lecturas en paralelo + unión"]
    assert disenar(codigo) == ["bucle acotado con evaluador externo"]


def test_2_enrutador_determinista_con_los_10_casos():
    rutas = {c["id"]: enrutar(c["mensaje"]) for c in cargar_casos()}
    assert rutas == {"C01": "estado", "C02": "reembolso", "C03": "reembolso", "C04": "reembolso",
                     "C05": "reembolso", "C06": "reembolso", "C07": "reembolso", "C08": "reembolso",
                     "C09": "pedir_datos", "C10": "reembolso"}
    assert respuesta_estado(Tienda(), "¿Dónde está P-1001?").startswith("Tu pedido P-1001 está en transito")


def test_3_el_cliente_sabe_que_se_acoto_el_importe():
    t = Tienda()
    g = Guion([dice(json.dumps({"pedido_id": "P-1002", "motivo": "perdido", "importe_pedido": "5000"}))])
    r = flujo_explicado(g, "x", herramientas(t), confirmar=lambda h, e: True)
    assert t.efectos[0]["importe"] == "899.00"
    assert "Pediste 5000.00" in r["respuesta"] and "899.00" in r["respuesta"]


def test_5_razones_para_el_cliente():
    from ejercicios.razones import RAZONES, explicar
    # Todas las razones que puede devolver tienda.politica.elegibilidad (además de producto_X)
    assert set(RAZONES) >= {"envio_en_curso", "envio_perdido", "fuera_de_plazo", "motivo_no_valido", "no_pagado",
                            "ya_reembolsado"}
    assert "_" not in explicar("fuera_de_plazo") and "30 días" in explicar("fuera_de_plazo")
    assert explicar("producto_ropa_interior") == "ese producto no admite devolución"
    assert "una persona" in explicar("codigo_nuevo_que_nadie_tradujo")   # lo desconocido no se inventa
