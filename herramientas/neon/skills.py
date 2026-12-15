"""Skills con divulgación progresiva (GEMINI.md, sección 8).

    sk = Skills("herramientas/skills")
    sk.catalogo()          # 1. descubrimiento: solo nombre y descripción, para el prompt de sistema
    sk.herramientas()      # 2. activar_skill(nombre) carga SKILL.md   3. leer_recurso(skill, ruta) carga lo demás

skills/
  reembolsos/
    SKILL.md               <- frontmatter (name, description) + instrucciones
    references/politica.md
    scripts/validar_reembolso.py

Un manual entero en el prompt de sistema se queda viejo y desplaza el contexto útil. Aquí el modelo ve unas
pocas líneas por skill, y carga el resto solo cuando la tarea lo pide.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from neon.herramientas import ErrorHerramienta, Herramienta


@dataclass
class Skill:
    nombre: str
    descripcion: str
    carpeta: Path

    @property
    def cuerpo(self) -> str:
        return _partir(self.carpeta.joinpath("SKILL.md").read_text())[1]

    def recursos(self) -> list[str]:
        return sorted(str(p.relative_to(self.carpeta)) for p in self.carpeta.rglob("*")
                      if p.is_file() and p.name != "SKILL.md" and "__pycache__" not in p.parts)


def _partir(texto: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", texto, re.S)
    if not m:
        raise ValueError("SKILL.md sin frontmatter (--- name/description ---)")
    meta = {}
    for linea in m.group(1).splitlines():
        if ":" in linea:
            k, v = linea.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    return meta, m.group(2).strip()


class Skills:
    def __init__(self, carpeta: str | Path):
        self.carpeta = Path(carpeta)
        self.todas: dict[str, Skill] = {}
        self.activadas: list[str] = []
        self.leidos: list[str] = []
        for f in sorted(self.carpeta.glob("*/SKILL.md")):
            meta, _ = _partir(f.read_text())
            if meta.get("name") != f.parent.name:
                raise ValueError(f"{f}: name={meta.get('name')!r} no coincide con la carpeta {f.parent.name!r}")
            if not meta.get("description"):
                raise ValueError(f"{f}: falta description")
            self.todas[meta["name"]] = Skill(meta["name"], meta["description"], f.parent)

    def catalogo(self) -> str:
        return "Skills disponibles (actívalas con activar_skill antes de hacer la tarea que describen):\n" + \
            "\n".join(f"- {s.nombre}: {s.descripcion}" for s in self.todas.values())

    def activar(self, nombre: str) -> dict:
        s = self.todas.get(nombre)
        if not s:
            raise ErrorHerramienta("no_encontrado", f"no hay ninguna skill {nombre!r}; hay: {', '.join(self.todas)}")
        self.activadas.append(nombre)
        return {"skill": nombre, "instrucciones": s.cuerpo, "recursos": s.recursos()}

    def leer(self, nombre: str, ruta: str) -> dict:
        s = self.todas.get(nombre)
        if not s:
            raise ErrorHerramienta("no_encontrado", f"no hay ninguna skill {nombre!r}")
        destino = (s.carpeta / ruta).resolve()
        if s.carpeta.resolve() not in destino.parents or not destino.is_file():   # nada fuera de la skill
            raise ErrorHerramienta("permiso", f"{ruta!r} no es un recurso de {nombre}; recursos: {s.recursos()}")
        self.leidos.append(f"{nombre}/{ruta}")
        return {"skill": nombre, "ruta": ruta, "contenido": destino.read_text()[:8000]}

    def herramientas(self) -> list[Herramienta]:
        class EntradaActivar(BaseModel):
            model_config = ConfigDict(extra="forbid")
            nombre: str = Field(description="Nombre de la skill del catálogo")

        class EntradaLeer(BaseModel):
            model_config = ConfigDict(extra="forbid")
            skill: str = Field(description="Nombre de una skill activada")
            ruta: str = Field(description="Ruta del recurso dentro de la skill, p. ej. references/politica.md")

        return [Herramienta("activar_skill", "Carga las instrucciones completas de una skill del catálogo.",
                            EntradaActivar, lambda e: self.activar(e.nombre)),
                Herramienta("leer_recurso", "Lee un recurso (referencia o script) de una skill ya activada.",
                            EntradaLeer, lambda e: self.leer(e.skill, e.ruta))]
