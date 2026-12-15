"""Trabajo determinista -> función. Se le pide al modelo una suma exacta de importes y se compara con Decimal.

"No le pidas a un modelo que sea exacto donde el código puede garantizar la exactitud" (GEMINI.md, sección 1).
"""
import os
import re
from decimal import Decimal

from neon.llm import crear

IMPORTES = ["899.00", "3352.40", "1499.00", "650.00", "780.00", "1200.00", "567.54"]
exacto = sum(Decimal(x) for x in IMPORTES)
m = crear(os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b"))
r = m.responder([{"role": "user", "content": "Suma estos importes en pesos y responde solo con el total, con dos "
                                              f"decimales: {', '.join(IMPORTES)}"}], max_tokens=60)
numeros = re.findall(r"\d[\d,]*\.\d{2}", r.texto)
dicho = Decimal(numeros[-1].replace(",", "")) if numeros else None
print(f"el modelo dice: {r.texto.strip()!r}")
print(f"el código dice: {exacto}")
print("¿coinciden?:", dicho == exacto)
