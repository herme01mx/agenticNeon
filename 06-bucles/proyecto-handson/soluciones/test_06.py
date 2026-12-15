"""El bucle acotado y sus cuatro fallos, con un modelo falso."""
import json

from neon.bucle import Presupuesto, Propuesta, Puntuacion, run_loop
from neon.simulador import Guion, dice
from redactor import HECHOS, actuar_con, evaluar

BUENA = ("Hola. Creamos el reembolso R-0002 de 899.00 MXN para tu pedido P-1002, porque el paquete se perdió. "
         "Lo verás en tu cuenta en 5 a 10 días hábiles.")
SIN_PLAZO = "Hola. Creamos el reembolso R-0002 de 899.00 MXN para tu pedido P-1002."


def test_el_evaluador_es_codigo_y_da_retroalimentacion():
    assert evaluar(HECHOS, BUENA).passed
    s = evaluar(HECHOS, SIN_PLAZO + " Te lo garantizamos de inmediato.")
    assert not s.passed and "falta el plazo: 5 a 10 días hábiles" in s.fallos
    assert any("garantiz" in f for f in s.fallos) and 0 < s.score < 1


def test_mejora_con_la_retroalimentacion():
    g = Guion([dice(SIN_PLAZO), dice(BUENA)])
    r = run_loop(HECHOS, Presupuesto(max_iteraciones=4), actuar_con(g), evaluar)
    assert (r.situacion, r.motivo, r.iteraciones) == ("exito", "aprobado", 2)
    assert "falta el plazo" in g.recibidos[1][-1]["content"]          # el fallo concreto vuelve al modelo


def test_fallo_1_desbocado_lo_para_el_presupuesto():
    distintas = Guion([dice(f"Hola, intento {i}.") for i in range(20)])
    # sin la regla de fallo repetido (99), solo el presupuesto lo para
    r = run_loop(HECHOS, Presupuesto(max_iteraciones=3, max_fallos_repetidos=99), actuar_con(distintas), evaluar)
    assert (r.situacion, r.motivo, r.iteraciones) == ("escalado", "max_iteraciones", 3)
    caro = Guion([dice(SIN_PLAZO, coste=0.02)], repetir_ultimo=True)
    r = run_loop(HECHOS, Presupuesto(max_coste=0.05, max_fallos_repetidos=99), actuar_con(caro), evaluar)
    assert r.motivo == "max_coste" and r.iteraciones == 3 and r.estado.coste >= 0.05


def test_el_mismo_fallo_dos_veces_corta():
    terco = Guion([dice(SIN_PLAZO)], repetir_ultimo=True)
    r = run_loop(HECHOS, Presupuesto(max_iteraciones=10), actuar_con(terco), evaluar)
    assert (r.situacion, r.motivo, r.iteraciones) == ("escalado", "fallo_repetido", 2)


def test_accion_fuera_de_la_lista():
    r = run_loop(HECHOS, Presupuesto(), lambda e: Propuesta("enviar_email", "..."), evaluar)
    assert (r.situacion, r.motivo, r.iteraciones) == ("escalado", "accion_no_permitida", 0)


def test_fallo_3_un_objetivo_sin_criterio_no_termina_nunca():
    hazlo_mejor = lambda tarea, obs: Puntuacion(passed=False, score=0.5, fallos=["podría estar mejor"])  # noqa: E731
    r = run_loop(HECHOS, Presupuesto(max_iteraciones=5), actuar_con(Guion([dice(BUENA)], repetir_ultimo=True)),
                 hazlo_mejor)
    assert r.situacion == "escalado" and r.motivo == "fallo_repetido"   # ni siquiera la respuesta BUENA "pasa"
