import shutil

import pytest

from contexto import SKILLS, estimar, manual
from neon.agente import ejecutar_agente
from neon.simulador import Guion, dice, pide
from neon.skills import Skills


def test_el_catalogo_es_mucho_mas_corto_que_el_manual():
    sk = Skills(SKILLS)
    assert set(sk.todas) == {"envios", "reembolsos", "respuesta-al-cliente"}
    assert estimar(sk.catalogo()) * 3 < estimar(manual(sk))
    assert "Úsala cuando el cliente pide que le devuelvan dinero" in sk.catalogo()
    assert "comprobar_elegibilidad" not in sk.catalogo()          # el proceso NO está en el catálogo


def test_tres_etapas():
    sk = Skills(SKILLS)
    g = Guion([pide("activar_skill", nombre="reembolsos"),
               pide("leer_recurso", skill="reembolsos", ruta="references/politica.md"), dice("Listo.")])
    r = ejecutar_agente(g, "Quiero un reembolso", sk.herramientas())
    assert sk.activadas == ["reembolsos"] and sk.leidos == ["reembolsos/references/politica.md"]
    assert "comprobar_elegibilidad" in r.pasos[0].resultado["resultado"]["instrucciones"]   # 2. activación
    assert "references/politica.md" in r.pasos[0].resultado["resultado"]["recursos"]


def test_no_se_lee_nada_fuera_de_la_skill():
    sk = Skills(SKILLS)
    for ruta in ("../../tienda/datos.json", "/etc/passwd", "../envios/SKILL.md"):
        with pytest.raises(Exception, match="no es un recurso"):
            sk.leer("reembolsos", ruta)
    r = sk.herramientas()[1].ejecutar({"skill": "reembolsos", "ruta": "../../tienda/datos.json"})
    assert r["error"]["tipo"] == "permiso"


def test_el_nombre_debe_coincidir_con_la_carpeta(tmp_path):
    shutil.copytree(SKILLS / "envios", tmp_path / "envio")
    with pytest.raises(ValueError, match="no coincide"):
        Skills(tmp_path)
