import asyncio
import json

import pytest

from enrutador import ruta_determinista, validar
from grafo_reembolso import Caso, construir
from neon.grafo import Almacen
from neon.simulador import Guion, dice
from tienda import Tienda


def extraccion(pedido_id, motivo, importe=None):
    """Un modelo falso que clasifica el motivo y el mensaje del que el código saca pedido e importe."""
    mensaje = f"Pedido {pedido_id or 'sin número'}" + (f", solo pido {importe} pesos" if importe else "")
    return Guion([dice(json.dumps({"motivo": motivo}))]), Caso(mensaje=mensaje)


def correr(pedido_id, motivo, tienda, importe=None, almacen=None):
    g, caso = extraccion(pedido_id, motivo, importe)
    return asyncio.run(construir(g, tienda).ejecutar(caso, almacen))


def test_camino_bajo_riesgo():
    t = Tienda()
    r = correr("P-1007", "defectuoso", t, importe="300")
    assert r.situacion == "fin" and r.estado.decision == "reembolsar" and t.efectos[0]["importe"] == "300.00"
    assert set(r.camino[3:6]) == {"ver_pedido", "ver_pago", "envio"}       # el fan-out, en el mismo paso
    assert r.camino[6:] == ["unir", "politica", "ejecutar", "responder"]


def test_alto_riesgo_pausa_y_reanuda_en_otro_grafo(tmp_path):
    db, tdb = str(tmp_path / "e.db"), str(tmp_path / "t.db")
    r = correr("P-1004", "perdido", Tienda(tdb), almacen=Almacen(db))
    assert r.situacion == "esperando" and r.pausa["importe"] == "3200.00"
    assert Tienda(tdb).efectos == []
    # "Otro proceso": tienda, almacén y grafo nuevos, y un modelo que ya no se necesita
    t2 = Tienda(tdb)
    r2 = asyncio.run(construir(Guion([]), t2).reanudar(r.run_id, {"aprobado": True, "aprobador": "ana"}, Almacen(db)))
    assert r2.situacion == "fin" and r2.estado.reembolso["importe"] == "3200.00"
    with pytest.raises(KeyError):   # una ejecución no se puede reanudar dos veces
        asyncio.run(construir(Guion([]), t2).reanudar(r.run_id, {"aprobado": True}, Almacen(db)))


def test_el_humano_dice_que_no(tmp_path):
    db = str(tmp_path / "e.db")
    t = Tienda()
    r = correr("P-1004", "perdido", t, almacen=Almacen(db))
    r2 = asyncio.run(construir(Guion([]), t).reanudar(r.run_id, {"aprobado": False, "aprobador": "ana"}, Almacen(db)))
    assert r2.estado.decision == "rechazado_por_humano" and t.efectos == []


def test_rechazo_y_pedir_datos():
    assert correr("P-1003", "otro", Tienda()).camino[-1] \
        == "rechazar"
    r = correr(None, "otro", Tienda())
    assert r.camino == ["extraer", "enrutar", "pedir_datos"]
    r = correr("P-9999", "perdido", Tienda())
    assert r.estado.decision == "pedir_datos" and "P-9999" in r.estado.respuesta


def test_enrutado():
    assert ruta_determinista({"mensaje": "Quiero un reembolso."}) == "pedir_datos"
    assert ruta_determinista({"mensaje": "¿Y P-1001?"}) is None
    assert validar(" Reembolso.") == "reembolso" and validar("devolución") is None
