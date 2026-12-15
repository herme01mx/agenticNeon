"""Puertas, trampas, observabilidad y revisor, sin modelo."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from neon.contrato import ContratoInvalido, validar_revision
from neon.traza import Traza, redactar
from observar import metricas

AQUI = Path(__file__).resolve().parent


def test_cada_trampa_queda_bloqueada():
    salida = subprocess.run([sys.executable, "trampas.py"], cwd=AQUI, capture_output=True, text=True).stdout
    veredictos = {linea.split(".")[0]: linea.rsplit(": ", 1)[1] for linea in salida.splitlines()
                  if linea[:1].isdigit()}
    assert veredictos == {"1": "pasa", **{str(n): "BLOQUEADO" for n in range(2, 9)}}
    assert "COMPILA calculo.py:5" in salida and "PRUEBAS test_calculo.py:15" in salida   # señal en bruto: regla, fichero, línea
    assert "test_inutil falla contra la versión rota: False" in salida


def test_metricas_y_alertas_desde_la_traza():
    salida = subprocess.run([sys.executable, "observar.py"], cwd=AQUI, capture_output=True, text=True).stdout
    m = json.loads(salida[salida.index("{\n"):])
    assert m["ejecuciones"] == 4 and m["motivos"] == {"fin": 3, "fallos_repetidos": 1}
    assert m["errores_por_herramienta"] == {"ver_pedido:no_encontrado": 2, "ver_pedido:validacion": 1}
    assert m["alertas"] == ["tasa_error_herramienta=0.50 supera 0.2"]
    assert "@" not in salida and "usr-" in salida


def test_nada_sensible_en_la_traza(tmp_path):
    t = Traza(usuario="bruno@ejemplo.mx", fichero=tmp_path / "t.jsonl")
    t.evento("tool_requested", herramienta="crear_reembolso",
             args={"token": "ELG-0123456789abcdef", "nota": "tarjeta 4111 1111 1111 1111, bruno@ejemplo.mx"})
    texto = (tmp_path / "t.jsonl").read_text()
    for prohibido in ("bruno@", "4111 1111", "ELG-0123"):
        assert prohibido not in texto
    with pytest.raises(ValueError):
        t.evento("algo_inventado")                       # solo los eventos de la sección 12
    assert redactar({"api_key": "x"})["api_key"] == "[REDACTADO]"


def test_el_contrato_del_revisor():
    with pytest.raises(ContratoInvalido):
        validar_revision('{"verdict": "pass", "score": 0.9, "blocking_issues": ["x"], "recommended_next_step": "accept"}')
    r = validar_revision('{"verdict": "fail", "score": 0.1, "blocking_issues": ["afirma sin efecto"], '
                         '"recommended_next_step": "revise"}')
    assert r.verdict == "fail"


def test_el_yaml_de_ci_tiene_las_puertas_en_orden():
    y = (AQUI / "ci" / "agentes.yml").read_text()
    orden = ["Formato y lint", "Tipos", "Pruebas unitarias", "Secretos", "Dependencias vulnerables",
             "Que no se rebajen las pruebas", "Evaluación con repeticiones"]
    posiciones = [y.index(p) for p in orden]
    assert posiciones == sorted(posiciones) and "needs: puertas" in y and "sk-" not in y
