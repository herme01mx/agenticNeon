import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmacion import Aprobador  # noqa: E402
from rastreo import rastrear_guia  # noqa: E402

from neon.agente import ejecutar_agente  # noqa: E402
from neon.simulador import Guion, dice, pide  # noqa: E402
from neon.traza import Traza  # noqa: E402
from tienda import Tienda  # noqa: E402
from tienda.herramientas import herramientas  # noqa: E402


def test_1_rastrear_guia():
    assert rastrear_guia.ejecutar({"guia": "TRK-42"})["resultado"]["eventos"][-1] == "extraviado 05/12"
    assert rastrear_guia.ejecutar({"guia": "42"})["error"]["tipo"] == "validacion"
    assert rastrear_guia.ejecutar({"guia": "TRK-99"})["error"]["tipo"] == "no_encontrado"
    assert rastrear_guia.ejecutar({"guia": "TRK-42", "urgente": True})["error"]["tipo"] == "validacion"
    assert rastrear_guia.esquema()["parameters"]["required"] == ["guia"]


def test_2_la_aprobacion_queda_en_la_traza():
    t, traza = Tienda(), Traza(usuario="u-1")
    tok = t.comprobar_elegibilidad("P-1002", "perdido")["token"]
    aprobador = Aprobador(traza, "supervisora-ana", lambda nombre, args: args["importe"] == "899.00")
    g = Guion([pide("crear_reembolso", pedido_id="P-1002", importe="899.00", token=tok,
                    clave_idempotencia="k-1002"), dice("Hecho.")])
    ejecutar_agente(g, "x", herramientas(t), confirmar=aprobador, traza=traza)
    assert aprobador.registro == [{"herramienta": "crear_reembolso", "aprobado": True, "quien": "supervisora-ana",
                                   "args": {"pedido_id": "P-1002", "importe": "899.00", "token": tok,
                                            "clave_idempotencia": "k-1002"}}]
    assert traza.nombres().index("approval_requested") < traza.nombres().index("approval_received")
    assert "ELG-" not in json.dumps(traza.eventos)   # el token no queda en la traza


def test_3_el_modelo_no_decide_el_importe():
    t = Tienda()
    tok = t.comprobar_elegibilidad("P-1007", "defectuoso")["token"]
    de_mas = dict(pedido_id="P-1007", importe="1300.00", token=tok, clave_idempotencia="k-1007")
    r = ejecutar_agente(Guion([pide("crear_reembolso", **de_mas)], repetir_ultimo=True), "x", herramientas(t),
                        confirmar=lambda h, e: True)
    assert r.pasos[0].resultado["error"]["tipo"] == "importe_invalido"
    assert r.motivo == "fallos_repetidos" and t.efectos == []
