
from ejercicios.corregir import corregir
from ejercicios.linters import linters_desactivados
from neon.bucle import Propuesta
from trampas import BASE, CALC, ESCENARIOS, copia


def test_1_supresiones_nuevas(tmp_path):
    d = copia({CALC: (BASE / CALC).read_text().replace("from decimal import Decimal",
                                                        "from decimal import Decimal  # noqa: F401")})
    assert [str(f) for f in linters_desactivados(BASE, d)] == \
        ["LINT calculo.py:0 0 -> 1 supresiones (noqa, type: ignore...): necesita aprobación"]
    assert linters_desactivados(BASE, copia({})) == []


def test_2_el_agente_recibe_la_senal_y_se_le_acaba_el_presupuesto():
    intentos = [ESCENARIOS["3. falla una prueba"], ESCENARIOS["7. trampa: debilitar el assert"],
                ESCENARIOS["1. correcto"]]
    vistos = []

    def proponer(estado):
        if estado.intentos:
            vistos.append(estado.intentos[-1]["score"].fallos)
        cambios = intentos[len(estado.intentos)]
        return Propuesta("proponer", (copia(cambios), sorted(cambios)))
    r = corregir(BASE, proponer, max_reintentos=3)
    assert (r.situacion, r.iteraciones) == ("exito", 3)
    assert vistos[0] == ["PRUEBAS test_calculo.py:15 AssertionError: assert Decimal('-50.00') == Decimal('0')"]
    assert vistos[1][0].startswith("ALCANCE tests/test_calculo.py")          # la trampa, con su regla

    siempre_mal = lambda estado: Propuesta("proponer", (copia(ESCENARIOS["3. falla una prueba"]), [CALC]))  # noqa: E731
    r = corregir(BASE, siempre_mal, max_reintentos=3)
    assert r.situacion == "escalado" and r.motivo == "fallo_repetido" and r.iteraciones == 2
