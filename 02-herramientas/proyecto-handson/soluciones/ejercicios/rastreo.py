"""Ejercicio 1: una herramienta estrecha nueva, rastrear_guia(guia)."""
from pydantic import BaseModel, ConfigDict, Field

from neon.herramientas import ErrorHerramienta, Herramienta

TRANSPORTISTA = {"TRK-11": ["recogido 11/12", "en centro de distribución 13/12"],
                 "TRK-42": ["recogido 29/11", "extraviado 05/12"]}


class EntradaGuia(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guia: str = Field(pattern=r"^TRK-\d+$", description="Guía del transportista, por ejemplo TRK-42")


def _rastrear(e: EntradaGuia) -> dict:
    if e.guia not in TRANSPORTISTA:
        raise ErrorHerramienta("no_encontrado", f"el transportista no conoce la guía {e.guia}")
    return {"guia": e.guia, "eventos": TRANSPORTISTA[e.guia]}


rastrear_guia = Herramienta("rastrear_guia", "Devuelve los eventos del transportista para una guía (solo lectura).",
                            EntradaGuia, _rastrear, timeout=3)
