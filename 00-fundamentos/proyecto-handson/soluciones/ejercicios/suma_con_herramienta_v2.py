"""Ejercicio 2, segunda versión: una herramienta más fácil de pedir (un solo texto) y sin prompt de sistema."""
import os
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from neon.agente import ejecutar_agente
from neon.herramientas import Herramienta
from neon.llm import crear


class EntradaSuma(BaseModel):
    model_config = ConfigDict(extra="forbid")
    importes: str = Field(description="Importes separados por comas, por ejemplo: 899.00, 12.50")


sumar = Herramienta("sumar", "Suma importes en pesos con exactitud. Úsala siempre que haya que sumar.",
                    EntradaSuma, lambda e: f"{sum(Decimal(x.strip()) for x in e.importes.split(',')):.2f}")
IMPORTES = ["899.00", "3352.40", "1499.00", "650.00", "780.00", "1200.00", "567.54"]
r = ejecutar_agente(crear(os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")),
                    f"Suma estos importes: {', '.join(IMPORTES)}", [sumar], ver=True)
print("respuesta:", r.respuesta.strip())
print(r.resumen())
solo_digitos = "".join(ch for ch in r.respuesta if ch.isdigit())
print("¿la herramienta dio el total exacto?:", any(p.ok and p.resultado["resultado"] == "8947.94" for p in r.pasos))
print("¿la respuesta tiene esas cifras?:", "894794" in solo_digitos)
print("¿y con el formato mexicano 8,947.94 o 8947.94?:", "8947.94" in r.respuesta.replace(",", ""))
