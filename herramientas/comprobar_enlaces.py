"""Comprueba que los enlaces relativos de todos los .md del curso apuntan a ficheros o carpetas que existen."""
import re
import sys
from pathlib import Path

CURSO = Path(__file__).resolve().parent.parent
rotos, total = [], 0
for md in CURSO.rglob("*.md"):
    if ".lab" in md.parts or "node_modules" in md.parts or "skills" in md.parts and "references" in md.parts:
        continue
    for destino in re.findall(r"\]\(([^)\s]+)\)", md.read_text()):
        if destino.startswith(("http://", "https://", "#", "mailto:")):
            continue
        total += 1
        if not (md.parent / destino.split("#")[0]).exists():
            rotos.append(f"{md.relative_to(CURSO)} -> {destino}")
print(f"{total} enlaces relativos, {len(rotos)} rotos")
print("\n".join(rotos))
sys.exit(1 if rotos else 0)
