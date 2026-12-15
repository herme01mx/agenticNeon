import re
from pathlib import Path

from contexto import SKILLS
from ejercicios.revisar_skill import revisar_skill
from neon.skills import Skill, Skills

CURSO = Path(__file__).resolve().parents[4]


def test_1_las_skills_del_curso_pasan_el_revisor():
    assert {s.nombre: revisar_skill(s) for s in Skills(SKILLS).todas.values()} == \
        {"envios": [], "reembolsos": [], "respuesta-al-cliente": []}


def test_1_el_revisor_detecta_los_huecos(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "SKILL.md").write_text("---\nname: x\ndescription: Ayuda con cosas.\n---\n# X\n"
                                             "## Proceso\nLee `references/no-existe.md`.\n")
    s = Skill("x", "Ayuda con cosas.", tmp_path / "x")
    assert revisar_skill(s) == ["la descripción no dice cuándo se aplica ('Úsala cuando…')",
                                "falta la sección 'límites'", "falta la sección 'validación'",
                                "falta la sección 'cuándo parar'", "menciona references/no-existe.md, que no existe"]


def test_2_el_mapa_no_miente():
    mapa = (CURSO / "MAPA.md").read_text()
    rutas = [r for r in re.findall(r"`([^`\s]+)`", mapa) if "/" in r or r.endswith(".md")]
    rutas = [r for r in rutas if "NN" not in r and not r.startswith("from ")]
    assert len(rutas) >= 8
    assert [r for r in rutas if not (CURSO / r).exists()] == []
