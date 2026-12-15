"""La capa de traducción a Gemini, el coste y la guardia: sin red."""
import json

import pytest

from coste import coste
from neon import llm
from neon.simulador import pide_varias


def test_coste_de_un_caso():
    assert round(coste("google/gemini-4-neon", 1606, 98), 5) == 0.00629
    assert coste("google/gemma-4-31b-it:free", 10**6, 10**6) == 0


def test_mensajes_a_gemini():
    contents, config = llm.a_gemini([{"role": "system", "content": "a"}, {"role": "system", "content": "b"},
                                     {"role": "user", "content": "hola"}], esquema={"type": "object"})
    assert config.system_instruction == "a\n\nb"
    assert config.response_mime_type == "application/json" and config.response_json_schema == {"type": "object"}
    assert [c.role for c in contents] == ["user"]


def test_la_api_directa_tambien_esta_protegida(monkeypatch):
    monkeypatch.delenv("NEON_PERMITIR_PAGO", raising=False)
    with pytest.raises(llm.PagoNoAutorizado):
        llm.crear("gemini:gemini-4-neon")
    monkeypatch.setenv("NEON_PERMITIR_PAGO", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        llm.crear("gemini:gemini-4-neon")
