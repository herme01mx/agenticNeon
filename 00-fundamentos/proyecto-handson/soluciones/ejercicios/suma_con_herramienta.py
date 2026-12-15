"""Ejercicio 2: la misma suma, pero el modelo pide una herramienta y el código suma."""
import os
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from neon.agente import ejecutar_agente
from neon.herramientas import Herramienta
from neon.llm import crear


class EntradaSuma(BaseModel):
    model_config = ConfigDict(extra="forbid")
    importes: list[str] = Field(description="Importes como texto, por ejemplo ['899.00', '12.50']")


sumar = Herramienta("sumar", "Suma importes en pesos con exactitud y devuelve el total con dos decimales.",
                    EntradaSuma, lambda e: f"{sum(Decimal(x) for x in e.importes):.2f}")
IMPORTES = ["899.00", "3352.40", "1499.00", "650.00", "780.00", "1200.00", "567.54"]
r = ejecutar_agente(crear(os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")),
                    f"¿Cuánto suman estos importes? {', '.join(IMPORTES)}", [sumar],
                    sistema="Usa la herramienta sumar para cualquier suma. Responde en español.", ver=True)
print("respuesta:", r.respuesta.strip())
print(r.resumen())
solo_digitos = "".join(ch for ch in r.respuesta if ch.isdigit())
print("¿la herramienta dio el total exacto?:", any(p.ok and p.resultado["resultado"] == "8947.94" for p in r.pasos))
print("¿la respuesta tiene esas cifras?:", "894794" in solo_digitos)
print("¿y con el formato mexicano 8,947.94 o 8947.94?:", "8947.94" in r.respuesta.replace(",", ""))
