import asyncio

import pytest
from pydantic import BaseModel

from ejercicios.minimo import Estado, construir
from neon.grafo import FIN, INICIO, Grafo, RutaInvalida
from neon.simulador import Guion, dice
from tienda import Tienda


def test_1_grafo_minimo():
    bien = asyncio.run(construir(Guion([dice("Tu pedido P-1001 está en tránsito y llegará pronto.")]), Tienda())
                       .ejecutar(Estado(pedido_id="P-1001")))
    assert bien.camino == ["load_facts", "razonar", "validar"] and bien.estado.valida is True
    inventa = asyncio.run(construir(Guion([dice("Tu pedido ya fue entregado.")]), Tienda())
                          .ejecutar(Estado(pedido_id="P-1001")))
    assert inventa.estado.valida is False and inventa.estado.respuesta == "Tu pedido P-1001 está en transito."


class Caso(BaseModel):
    importe: int
    hecho: list[str] = []


def test_2_una_ruta_que_no_existe_no_se_ejecuta():
    g = Grafo(Caso)
    g.nodo("riesgo", lambda c: ({}, "alto" if c.importe > 2000 else "reembolsar_ya"))   # el router "se inventa" una ruta
    g.nodo("esperar", lambda c: {"hecho": c.hecho + ["esperar"]})
    g.nodo("ejecutar", lambda c: {"hecho": c.hecho + ["ejecutar"]})
    g.arista(INICIO, "riesgo").arista("riesgo", "esperar", "alto").arista("riesgo", "ejecutar", "bajo")
    g.arista("esperar", FIN).arista("ejecutar", FIN)
    assert asyncio.run(g.ejecutar(Caso(importe=3200))).estado.hecho == ["esperar"]
    with pytest.raises(RutaInvalida, match="reembolsar_ya"):
        asyncio.run(g.ejecutar(Caso(importe=300)))


def test_3_solo_aprueba_quien_puede(tmp_path):
    from ejercicios.autorizar import NoAutorizado, reanudar_autorizado
    from neon.grafo import Almacen, Pausa

    class Pedido(BaseModel):
        cliente: str
        aprobado: bool | None = None
        aprobador: str | None = None
        hecho: bool = False

    def esperar(p):
        if p.aprobado is None:
            raise Pausa("aprobacion")
        return {}

    g = Grafo(Pedido)
    g.nodo("esperar", esperar).nodo("ejecutar", lambda p: {"hecho": bool(p.aprobado)})
    g.arista(INICIO, "esperar").arista("esperar", "ejecutar").arista("ejecutar", FIN)
    almacen = Almacen(str(tmp_path / "e.db"))
    r = asyncio.run(g.ejecutar(Pedido(cliente="ana"), almacen))
    jefes = {"ana", "luis"}
    with pytest.raises(NoAutorizado, match="lista"):
        asyncio.run(reanudar_autorizado(g, r.run_id, {"aprobado": True, "aprobador": "mallory"}, almacen, jefes))
    with pytest.raises(NoAutorizado, match="propio"):
        asyncio.run(reanudar_autorizado(g, r.run_id, {"aprobado": True, "aprobador": "ana"}, almacen, jefes))
    fin = asyncio.run(reanudar_autorizado(g, r.run_id, {"aprobado": True, "aprobador": "luis"}, almacen, jefes))
    assert fin.estado.hecho and fin.camino == ["esperar", "ejecutar"]   # los intentos fallidos no consumieron la pausa
