from ejercicios.descripcion import evaluar_descripcion
from ejercicios.por_partes import por_partes
from neon.bucle import Presupuesto, Propuesta, Puntuacion

TAZA = {"nombre": "Taza artesanal", "material": "barro"}


def test_1_criterios_medibles():
    assert evaluar_descripcion(TAZA, "Taza artesanal de barro hecha a mano en Oaxaca, para 350 ml.").passed
    s = evaluar_descripcion(TAZA, "La mejor taza: su cerámica previene el resfriado")
    assert s.fallos == ["no menciona el material: barro", "afirmación de salud: 'previene'",
                        "superlativo sin respaldo: 'La mejor'", "no termina en punto"]
    assert not evaluar_descripcion(TAZA, "Taza de barro. " + "muy " * 60 + "bonita.").passed


def test_2_un_bucle_por_parte():
    def evaluar_no_vacia(tarea, obs):
        return Puntuacion(passed=bool(obs), score=float(bool(obs)), fallos=[] if obs else ["vacía"])

    textos = {"saludo": ["Hola, Ana."], "cuerpo": ["", "Tu reembolso R-0002 está creado."], "cierre": [""] * 9}

    def actuar_parte(nombre):
        def actuar(estado):
            return Propuesta("proponer", textos[nombre][len(estado.intentos)])
        return actuar

    partes = {n: {"tarea": n, "evaluar": evaluar_no_vacia} for n in textos}
    r = por_partes(partes, actuar_parte, Presupuesto(max_iteraciones=3))
    assert r["partes"] == {"saludo": "Hola, Ana.", "cuerpo": "Tu reembolso R-0002 está creado."}
    assert r["escaladas"] == [("cierre", "fallo_repetido")]     # solo se escala la parte que falla
    assert r["iteraciones"] == 1 + 2 + 2
