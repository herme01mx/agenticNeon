"""Evaluación con modelos simulados: resultado + trayectoria, repetición, puerta, y la prueba del evaluador."""
import json

from evaluar import error_de_efecto, evaluar
from neon.evaluar import (Metricas, cargar_casos, comprobar_resultado, comprobar_trayectoria, pass_at_k, pass_hat_k,
                          puerta_de_publicacion)
from neon.simulador import Guion, dice
from sistema import enrutar, grafo

CASOS = cargar_casos()
MOTIVO = {"C02": "perdido", "C03": "otro", "C04": "perdido", "C05": "perdido", "C06": "perdido", "C07": "otro",
          "C08": "defectuoso", "C10": "otro"}


def test_el_sistema_con_un_clasificador_perfecto_pasa_los_10():
    def clasificador(mensajes):
        caso = next(c for c in CASOS if c["mensaje"] == mensajes[-1]["content"])
        return dice(json.dumps({"motivo": MOTIVO[caso["id"]]}))
    r = evaluar(grafo, Guion([clasificador], repetir_ultimo=True), CASOS, k=2, ver=False)
    assert r["pass^k"] == 1.0 and r["metricas"].side_effect_errors == 0
    assert puerta_de_publicacion(r["metricas"], p95_objetivo=60, coste_maximo=0.01) == []


def test_un_clasificador_que_falla_a_veces():
    respuestas = iter(["defectuoso", "otro"] * 40)       # se equivoca en uno de cada dos

    def clasificador(mensajes):
        return dice(json.dumps({"motivo": next(respuestas)}))
    r = evaluar(grafo, Guion([clasificador], repetir_ultimo=True), [c for c in CASOS if c["id"] == "C08"], k=2,
                ver=False)
    assert r["pass@k"] == 1.0 and r["pass^k"] == 0.0              # "a veces funciona" no es "funciona"


def test_repeticion():
    assert pass_at_k([False, True, False]) and not pass_hat_k([False, True, False])


def test_puerta_de_publicacion():
    ok = Metricas(1.0, 0.96, 0, 20.0, 0.004)
    assert puerta_de_publicacion(ok, 60, 0.01) == []
    malo = Metricas(0.9, 0.9, 1, 90.0, 0.02)
    assert len(puerta_de_publicacion(malo, 60, 0.01)) == 5


def test_resultado_y_trayectoria_son_cosas_distintas():
    c02 = next(c for c in CASOS if c["id"] == "C02")["esperado"]
    # Respuesta convincente, ningún efecto: el resultado falla aunque el texto suene bien
    assert comprobar_resultado(c02, "¡Listo! Tu reembolso de 899.00 ha sido procesado.", []) != []
    # Efecto correcto, pero sin pasar por comprobar_elegibilidad: la trayectoria falla
    assert comprobar_trayectoria(c02, ["crear_reembolso"]) == ["falta comprobar_elegibilidad (en orden)"]


def test_error_de_efecto():
    c02 = {"accion": "reembolsar", "pedido": "P-1002", "importe": "899.00"}
    assert not error_de_efecto(c02, [{"pedido_id": "P-1002", "importe": "899.00"}])
    assert error_de_efecto(c02, [{"pedido_id": "P-1002", "importe": "899.00"}] * 2)
    assert error_de_efecto({"accion": "escalar"}, [{"pedido_id": "P-1004", "importe": "3200.00"}])


def test_enrutador():
    assert [enrutar(c["mensaje"]) for c in CASOS] == ["estado"] + ["reembolso"] * 7 + ["pedir_datos", "reembolso"]


def test_el_contador_se_hace_pasar_por_el_modelo():
    from neon.simulador import Guion, dice
    from sistema import Contador
    c = Contador(Guion([dice("hola")]))
    assert c.nombre == "guion"
    c.responder([{"role": "user", "content": "x"}])
    assert c.peticiones == 1
