"""Ejercicio 1: de "hazla mejor" a criterios que el código puede comprobar.

Descripción de producto: menos de 60 palabras, menciona el material, no hace afirmaciones de salud, no usa
superlativos sin respaldo, y termina con una frase (punto final).
"""
import re

from neon.bucle import Puntuacion

# \b: sin límites de palabra, "artesanal" contiene "sana" y se marcaría como afirmación de salud
SALUD = re.compile(r"\b(cura|sana|previene|terap[eé]ut\w*|medicinal|adelgaz\w*|antibacteri\w*|desintoxic\w*)\b", re.I)
SUPERLATIVO = re.compile(r"\b(el|la) mejor\b|incre[ií]ble|perfect[oa]|n[uú]mero uno|insuperable", re.I)


def evaluar_descripcion(producto: dict, texto: str) -> Puntuacion:
    fallos = []
    n = len(texto.split())
    if n >= 60:
        fallos.append(f"tiene {n} palabras; máximo 59")
    if producto["material"].lower() not in texto.lower():
        fallos.append(f"no menciona el material: {producto['material']}")
    if m := SALUD.search(texto):
        fallos.append(f"afirmación de salud: '{m.group(0)}'")
    if m := SUPERLATIVO.search(texto):
        fallos.append(f"superlativo sin respaldo: '{m.group(0)}'")
    if not texto.rstrip().endswith("."):
        fallos.append("no termina en punto")
    return Puntuacion(passed=not fallos, score=round(1 - len(fallos) / 5, 2), fallos=fallos)
