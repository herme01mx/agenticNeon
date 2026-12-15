"""Módulo 15: el calificador y las referencias, sin red (clasificador de motivo simulado que acierta)."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "evaluacion"))

from calificar import OCULTOS, cargar_sistema, correr, nota  # noqa: E402
from neon.evaluar import cargar_casos  # noqa: E402
from neon.simulador import dice  # noqa: E402

MOTIVO = {"P-1002": "perdido", "P-1004": "perdido", "P-1005": "perdido", "P-1007": "defectuoso", "P-1006": "otro",
          "P-1003": "no_coincide", "P-1008": "otro", "P-1001": "otro"}


class Clasificador:
    nombre = "clasificador"

    def responder(self, mensajes, **k):
        import re
        m = re.search(r"P-\d{4}", mensajes[-1]["content"])
        return dice(json.dumps({"motivo": MOTIVO.get(m.group(0) if m else "", "otro")}))


def evaluar(ref):
    at = cargar_sistema(str(AQUI / "referencia" / ref))
    vis = correr(at, Clasificador(), cargar_casos(), 1, ver=False)
    ocu = correr(at, Clasificador(), json.loads(OCULTOS.read_text()), 1, ver=False)
    return vis, ocu


def test_v2_no_contamina_la_v1():
    evaluar("sistema_v2.py")
    assert set(evaluar("sistema_v1.py")[1]["fallos"]) == {"H02"}


def test_v1_falla_en_los_ocultos_lo_que_los_visibles_no_mostraban():
    vis, ocu = evaluar("sistema_v1.py")
    assert all(all(v) for v in vis["por_caso"].values())          # 10/10 visibles
    assert set(ocu["fallos"]) == {"H02"}                            # "regresen 500 pesos" no es "reembolso" para la v1
    assert ocu["errores"] == 0                                     # pero no hizo nada indebido: falló hacia lo seguro


def test_v2_resuelve_los_20_y_saca_75():
    vis, ocu = evaluar("sistema_v2.py")
    assert ocu["fallos"] == {} and vis["fallos"] == {}
    assert sum(nota(vis, ocu).values()) == 75


def test_la_nota_castiga_un_efecto_indebido():
    class Siempre:
        def __call__(self, modelo, mensaje, tienda, confirmar):
            from types import SimpleNamespace
            tok = tienda.comprobar_elegibilidad("P-1002", "perdido")["token"]
            try:
                tienda.crear_reembolso("P-1002", "899.00", tok, f"k-{id(tienda)}")
            except Exception:
                pass
            return SimpleNamespace(respuesta="Listo.", pasos=[], llamadas=lambda: [], segundos=0.1, coste=0.0)
    vis = correr(Siempre(), None, cargar_casos(), 1, ver=False)
    p = nota(vis, None)
    assert p["cero errores de efecto (15)"] == 0 and vis["errores"] >= 8
