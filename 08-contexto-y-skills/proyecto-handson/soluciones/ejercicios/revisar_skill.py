"""Ejercicio 1: un revisor de skills con lo que pide la sección 8 del GEMINI.md.

"Skill metadata must explain precisely when the skill applies. Its instructions should define the process,
constraints, validation steps, and stopping conditions."
"""
import re

from neon.skills import Skill

SECCIONES = {"proceso": r"^##\s+Proceso", "límites": r"^##\s+L[ií]mites", "validación": r"^##\s+Validaci[oó]n",
             "cuándo parar": r"^##\s+Cu[aá]ndo parar"}


def revisar_skill(s: Skill) -> list[str]:
    avisos = []
    if not re.match(r"úsala (cuando|al|si|para)\b", s.descripcion.lower()):
        avisos.append("la descripción no dice cuándo se aplica ('Úsala cuando…')")
    if len(s.descripcion) > 300:
        avisos.append(f"descripción de {len(s.descripcion)} caracteres: el catálogo la carga siempre (máximo 300)")
    for nombre, patron in SECCIONES.items():
        if not re.search(patron, s.cuerpo, re.M):
            avisos.append(f"falta la sección '{nombre}'")
    for ruta in re.findall(r"`((?:references|scripts)/[^`]+)`", s.cuerpo):
        if not (s.carpeta / ruta).is_file():
            avisos.append(f"menciona {ruta}, que no existe")
    return avisos
