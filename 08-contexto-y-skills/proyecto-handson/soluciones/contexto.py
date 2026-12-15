"""Cuánto contexto ocupa cada estrategia: el manual entero en el prompt de sistema, o el catálogo de skills.

    python contexto.py            # cuenta exacta con el tokenizador del modelo local (2 peticiones con max_tokens=1)
    python contexto.py --estimar  # sin modelo: ~4 caracteres por token
"""
import os
import sys
from pathlib import Path

from neon.skills import Skills

SKILLS = Path(__file__).resolve().parents[3] / "herramientas" / "skills"


def manual(sk: Skills) -> str:
    """Todo junto, como se haría sin divulgación progresiva: cada SKILL.md y cada referencia."""
    partes = []
    for s in sk.todas.values():
        partes.append(f"# {s.nombre}\n{s.cuerpo}")
        for r in s.recursos():
            if r.startswith("references/"):
                partes.append((s.carpeta / r).read_text())
    return "\n\n".join(partes)


def estimar(texto: str) -> int:
    return round(len(texto) / 4)


def contar(modelo, sistema: str) -> int:
    r = modelo.responder([{"role": "system", "content": sistema}, {"role": "user", "content": "Hola"}], max_tokens=1)
    return r.entrada


if __name__ == "__main__":
    sk = Skills(SKILLS)
    variantes = {"manual entero": manual(sk), "catálogo": sk.catalogo()}
    if "--estimar" in sys.argv:
        tokens = {k: estimar(v) for k, v in variantes.items()}
    else:
        from neon.llm import crear
        m = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
        tokens = {k: contar(m, v) for k, v in variantes.items()}
    for k, v in variantes.items():
        print(f"{k:14s}: {len(v):5d} caracteres, {tokens[k]:5d} tokens de entrada")
    print(f"el catálogo ocupa el {tokens['catálogo'] / tokens['manual entero']:.0%} del manual; "
          f"con 10 vueltas por caso y 1000 casos al día, la diferencia es "
          f"{(tokens['manual entero'] - tokens['catálogo']) * 10 * 1000 / 1e6:.1f} M tokens/día "
          f"({(tokens['manual entero'] - tokens['catálogo']) * 10 * 1000 * 3 / 1e6:.2f} $/día con Gemini 4 Neon)")
