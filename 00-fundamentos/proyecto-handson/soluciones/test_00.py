import subprocess
import sys
from pathlib import Path

import pytest

from neon import llm
from neon.simulador import Guion, dice
from regla_practica import TIENDA, Trabajo, quien_lo_hace


def test_regla_practica():
    assert [quien_lo_hace(t) for t in TIENDA] == [
        "función", "modelo", "flujo de trabajo", "bucle acotado",
        "validación + confirmación + auditoría", "función", "modelo"]
    # Lo irreversible manda aunque también sea exacto o ambiguo
    assert quien_lo_hace(Trabajo("x", exacto=True, irreversible=True)).startswith("validación")


def test_guion_da_lo_fijado_y_anota_lo_recibido():
    g = Guion([dice("uno"), dice("dos")])
    assert g.responder([{"role": "user", "content": "a"}]).texto == "uno"
    assert g.responder([{"role": "user", "content": "b"}]).texto == "dos"
    assert g.recibidos[1][0]["content"] == "b"
    with pytest.raises(AssertionError):
        g.responder([])


def test_el_modelo_de_pago_no_arranca_sin_permiso(monkeypatch):
    monkeypatch.delenv("NEON_PERMITIR_PAGO", raising=False)
    with pytest.raises(llm.PagoNoAutorizado, match="NEON_PERMITIR_PAGO"):
        llm.crear("openrouter:google/gemini-4-neon")
