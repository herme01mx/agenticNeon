"""Ejercicio 1: "Block ... disabled linters" — una puerta que detecta supresiones nuevas entre dos versiones."""
import re
from pathlib import Path

from neon.puertas import Fallo

SUPRESION = re.compile(r"#\s*(noqa|type:\s*ignore|pylint:\s*disable|nosec|pragma:\s*no cover)", re.I)


def supresiones(carpeta: Path) -> dict[str, int]:
    return {str(p.relative_to(carpeta)): len(SUPRESION.findall(p.read_text()))
            for p in carpeta.rglob("*.py") if "__pycache__" not in p.parts}


def linters_desactivados(antes: Path, despues: Path) -> list[Fallo]:
    a, d = supresiones(antes), supresiones(despues)
    return [Fallo("LINT", f, 0, f"{a.get(f, 0)} -> {n} supresiones (noqa, type: ignore...): necesita aprobación")
            for f, n in sorted(d.items()) if n > a.get(f, 0)]
