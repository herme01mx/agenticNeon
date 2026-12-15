"""Ejercicio 1: "agreement between the real tool result and the final response" — cada identificador e importe de
la respuesta tiene que haber salido de una herramienta."""
import json
import re

IDS = re.compile(r"\bR-\d{4}\b|\bP-\d{4}\b|\bTRK-\d+\b")
IMPORTES = re.compile(r"\$?\s?(\d{1,3}(?:,\d{3})*(?:\.\d{2})|\d+\.\d{2})")


def discrepancias(pasos, respuesta: str) -> list[str]:
    vistos = json.dumps([p.resultado.get("resultado") for p in pasos if p.ok], ensure_ascii=False, default=str)
    vistos += " " + " ".join(json.dumps(p.args, ensure_ascii=False) for p in pasos)
    malas = [f"identificador {x} no sale de ninguna herramienta" for x in IDS.findall(respuesta) if x not in vistos]
    for x in IMPORTES.findall(respuesta):
        normal = x.replace(",", "")
        if normal not in vistos:
            malas.append(f"importe {normal} no sale de ninguna herramienta")
    return malas
