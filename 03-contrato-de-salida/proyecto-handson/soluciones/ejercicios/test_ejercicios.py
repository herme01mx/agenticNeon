import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bloqueo import vigilar_repeticiones  # noqa: E402
from evidencia import exigir_evidencia  # noqa: E402

from neon.contrato import ContratoInvalido, Decision, revisar, validar_revision  # noqa: E402
from neon.simulador import Guion, dice  # noqa: E402


def d(status, texto="", evidencia=(), tool=None, **args):
    accion = {"type": "tool", "name": tool, "arguments": args} if tool else \
        {"type": "response", "name": "responder", "arguments": {"texto": texto}}
    return Decision.model_validate({"status": status, "reasoning_summary": "r", "next_action": accion,
                                    "success_evidence": list(evidencia)})


OK = ("crear_reembolso", {}, {"ok": True, "resultado": {"reembolso_id": "R-0002"}})
FALLO = ("crear_reembolso", {}, {"ok": False, "error": {"tipo": "sin_confirmacion"}})


def test_1_no_hay_exito_sin_evidencia():
    dice_hecho = "Tu reembolso de 899.00 ha sido procesado."
    with pytest.raises(ContratoInvalido, match="ninguna herramienta"):
        exigir_evidencia(d("done", dice_hecho), [FALLO])
    with pytest.raises(ContratoInvalido, match="citar"):
        exigir_evidencia(d("done", dice_hecho), [OK])
    assert exigir_evidencia(d("done", dice_hecho, ["crear_reembolso -> R-0002"]), [OK])
    assert exigir_evidencia(d("done", "Tu pedido no es elegible."), [])       # no afirma nada: pasa


def test_2_el_revisor_independiente():
    with pytest.raises(ContratoInvalido, match="blocking_issues"):
        validar_revision(json.dumps({"verdict": "pass", "score": 0.9, "blocking_issues": ["sin evidencia"],
                                     "recommended_next_step": "accept"}))
    with pytest.raises(ContratoInvalido):
        validar_revision(json.dumps({"verdict": "pass", "score": 1.5, "recommended_next_step": "accept"}))
    g = Guion([dice(json.dumps({"verdict": "fail", "score": 0.2, "blocking_issues": ["afirma un reembolso sin R-"],
                                "recommended_next_step": "revise"}))])
    r = revisar(g, "Reembolsa P-1002", ["no afirmar éxito sin reembolso_id"], [], "Listo, reembolsado.")
    assert r.verdict == "fail"
    vistos = g.recibidos[0]
    assert len(vistos) == 2 and "independent reviewer" in vistos[0]["content"]     # contexto nuevo: solo 2 mensajes
    assert json.loads(vistos[1]["content"])["produced_result"] == "Listo, reembolsado."


def test_3_bloqueo_por_repeticion():
    misma = [d("continue", tool="ver_pedido", pedido_id="P-1002") for _ in range(3)]
    assert vigilar_repeticiones(misma[:2]) is None
    b = vigilar_repeticiones(misma)
    assert b.status == "blocked" and "3 veces" in b.reasoning_summary
    distintas = [d("continue", tool="ver_pedido", pedido_id=f"P-100{i}") for i in range(1, 5)]
    assert vigilar_repeticiones(distintas) is None


def test_4_coherencia():
    from coherencia import exigir_coherencia
    with pytest.raises(ContratoInvalido, match="status=needs_input con una acción tool"):
        exigir_coherencia(d("needs_input", tool="ver_pedido", pedido_id="P-1002"))
    with pytest.raises(ContratoInvalido, match="status=continue exige"):
        exigir_coherencia(d("continue", "Por favor, dame tu número de pedido."))
    with pytest.raises(ContratoInvalido, match="uncertainties"):
        exigir_coherencia(d("blocked", "No puedo seguir."))
    silencio = Decision.model_validate({"status": "needs_input", "reasoning_summary": "", "uncertainties": ["x"]})
    with pytest.raises(ContratoInvalido, match="no vacío"):
        exigir_coherencia(silencio)
    assert exigir_coherencia(d("continue", tool="ver_pedido", pedido_id="P-1002"))
    ok = Decision.model_validate({"status": "needs_input", "reasoning_summary": "falta el pedido",
                                  "uncertainties": ["número de pedido"],
                                  "next_action": {"type": "response", "name": "responder",
                                                  "arguments": {"texto": "¿Cuál es tu número de pedido?"}}})
    assert exigir_coherencia(ok)
