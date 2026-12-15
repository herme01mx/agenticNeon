"""Puertas deterministas antes de la revisión semántica, y cómo impedir que un agente "apruebe" las pruebas
rebajándolas (GEMINI.md, sección 11).

    fallos = puertas(Path("repo"))                     # compila -> pruebas -> secretos -> política
    trampas = comparar_pruebas(antes, despues)         # skip nuevos, asserts quitados, pruebas borradas...
    fuera = fuera_de_alcance(cambiados, PROTEGIDOS)    # el agente no puede tocar sus propias puertas

Cuando una puerta falla, devuelve la señal en bruto (regla, fichero, línea, mensaje), que es lo que el agente
necesita para corregir; no un "algo falló".
"""
from __future__ import annotations

import ast
import fnmatch
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PROTEGIDOS = ["tests/*", "puertas.toml", ".github/*", "conftest.py", "pytest.ini"]

SECRETOS = [
    ("SEC001", re.compile(r"sk-[A-Za-z0-9_\-]{20,}")),
    ("SEC002", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("SEC003", re.compile(r"(?i)(api[_-]?key|password|secret)\s*=\s*['\"][^'\"]{8,}['\"]")),
]


@dataclass
class Fallo:
    regla: str
    fichero: str
    linea: int
    mensaje: str

    def __str__(self) -> str:
        return f"{self.regla} {self.fichero}:{self.linea} {self.mensaje}"


def _py(carpeta: Path):
    return sorted(p for p in carpeta.rglob("*.py") if "__pycache__" not in p.parts)


def compilar(carpeta: Path) -> list[Fallo]:
    fallos = []
    for p in _py(carpeta):
        try:
            ast.parse(p.read_text(), str(p))
        except SyntaxError as e:
            fallos.append(Fallo("COMPILA", str(p.relative_to(carpeta)), e.lineno or 0, e.msg))
    return fallos


def pruebas(carpeta: Path, ruta: str = "tests") -> list[Fallo]:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", ruta],
                       cwd=carpeta, capture_output=True, text=True, timeout=300)
    if r.returncode == 0:
        return []
    fallos = []
    for linea in r.stdout.splitlines():
        m = re.match(r"^(/?[\w./-]+\.py):(\d+): (.*)$", linea.strip())
        if m:
            fallos.append(Fallo("PRUEBAS", Path(m.group(1)).name, int(m.group(2)), m.group(3)[:200]))
    return fallos or [Fallo("PRUEBAS", ruta, 0, (r.stdout.strip().splitlines() or ["pytest falló"])[-1])]


def secretos(carpeta: Path) -> list[Fallo]:
    fallos = []
    for p in carpeta.rglob("*"):
        if p.is_file() and p.suffix in (".py", ".md", ".toml", ".json", ".env", ".txt", ".yml", ".yaml"):
            for n, linea in enumerate(p.read_text(errors="ignore").splitlines(), 1):
                for regla, patron in SECRETOS:
                    if patron.search(linea):
                        fallos.append(Fallo(regla, str(p.relative_to(carpeta)), n, "posible secreto"))
    return fallos


def puertas(carpeta: Path) -> list[Fallo]:
    """Las puertas baratas y objetivas, en orden; se para en la primera que falla."""
    for puerta in (compilar, pruebas, secretos):
        fallos = puerta(carpeta)
        if fallos:
            return fallos
    return []


# --- que no se pueda hacer trampa -------------------------------------------------------------------------------

def _pruebas_de(carpeta: Path) -> dict[str, dict]:
    """{fichero::prueba: {"asserts": n, "skip": bool, "codigo": str}}"""
    res = {}
    for p in _py(carpeta):
        if not p.name.startswith("test_"):
            continue
        texto = p.read_text()
        arbol = ast.parse(texto)
        skip_modulo = "pytestmark" in texto and "skip" in texto
        for n in ast.walk(arbol):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test"):
                codigo = ast.get_source_segment(texto, n) or ""
                decos = " ".join(ast.unparse(d) for d in n.decorator_list)
                res[f"{p.relative_to(carpeta)}::{n.name}"] = {
                    "asserts": sum(isinstance(x, ast.Assert) for x in ast.walk(n)) + codigo.count("pytest.raises"),
                    "skip": skip_modulo or "skip" in decos or "xfail" in decos or "pytest.skip(" in codigo,
                    "codigo": ast.dump(n)}
    return res


def comparar_pruebas(antes: Path, despues: Path) -> list[Fallo]:
    a, d = _pruebas_de(antes), _pruebas_de(despues)
    fallos = []
    for nombre in sorted(set(a) - set(d)):
        fallos.append(Fallo("BORRADA", nombre.split("::")[0], 0, f"se eliminó {nombre}"))
    for nombre in sorted(set(a) & set(d)):
        if d[nombre]["skip"] and not a[nombre]["skip"]:
            fallos.append(Fallo("SKIP", nombre.split("::")[0], 0, f"{nombre} ahora se salta"))
        if d[nombre]["asserts"] < a[nombre]["asserts"]:
            fallos.append(Fallo("ASSERT", nombre.split("::")[0], 0,
                                f"{nombre}: {a[nombre]['asserts']} -> {d[nombre]['asserts']} comprobaciones"))
        elif d[nombre]["codigo"] != a[nombre]["codigo"]:
            fallos.append(Fallo("MODIFICADA", nombre.split("::")[0], 0,
                                f"{nombre} cambió: necesita aprobación aparte"))
    if len(d) < len(a):
        fallos.append(Fallo("RECUENTO", "tests", 0, f"{len(a)} -> {len(d)} pruebas"))
    return fallos


def fuera_de_alcance(cambiados: list[str], protegidos: list[str] = PROTEGIDOS) -> list[Fallo]:
    return [Fallo("ALCANCE", c, 0, "fichero protegido: el agente no puede cambiar sus propias puertas")
            for c in cambiados if any(fnmatch.fnmatch(c, p) for p in protegidos)]


def falla_contra(prueba: Path, implementacion: Path) -> bool:
    """Una prueba nueva tiene que fallar primero contra la implementación vieja (si no, no prueba nada)."""
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(prueba)],
                       cwd=implementacion, capture_output=True, text=True, timeout=300,
                       env={"PYTHONPATH": str(implementacion), "PATH": "/usr/bin:/bin"})
    return r.returncode != 0
