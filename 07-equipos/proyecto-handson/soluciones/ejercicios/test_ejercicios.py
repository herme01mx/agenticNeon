from ejercicios.actualizaciones import actualizaciones_perdidas
from ejercicios.delegacion import evaluar_delegacion, primer_especialista_v2
from neon.evaluar import cargar_casos


def test_1_delegacion():
    r = evaluar_delegacion(cargar_casos())
    assert (r["aciertos"], r["total"]) == (7, 10)
    assert r["fallos"] == {"C01": ("facturacion", "envios"),    # "¿Dónde está…?" no estaba en la regla
                           "C07": ("envios", "facturacion"),    # "llegó perfecto": la regla ve "llegó"
                           "C08": ("envios", "facturacion")}    # "llegó defectuoso": ídem
    assert evaluar_delegacion(cargar_casos(), primer_especialista_v2)["aciertos"] == 10
    # Y con mensajes que NO están en los casos (para no ajustar la regla solo a ellos):
    assert primer_especialista_v2("La caja vino rota y le falta una pieza") == "facturacion"
    assert primer_especialista_v2("¿Me dan el número de rastreo?") == "envios"


def test_2_actualizaciones_del_usuario():
    conversacion = ["Mi pedido P-1007 llegó roto, quiero 1200 pesos.", "Pensándolo mejor, solo 300 pesos."]
    assert actualizaciones_perdidas({"importe_pedido": "1200"}, conversacion) == \
        ["el traspaso lleva 1200.00 y lo último que pidió el cliente es 300.00"]
    assert actualizaciones_perdidas({}, conversacion) == ["el cliente pidió 300.00 y el traspaso no lo lleva"]
    assert actualizaciones_perdidas({"importe_pedido": "300.00"}, conversacion) == []
