"""Las puertas deterministas y las trampas de un agente que quiere "pasar las pruebas" (GEMINI.md, sección 11).

    python trampas.py

Se parte de repo_ejemplo/ (correcto, 3 pruebas) y se simulan los cambios que un agente podría proponer.
"""
import shutil
import tempfile
from pathlib import Path

from neon.puertas import comparar_pruebas, falla_contra, fuera_de_alcance, puertas

BASE = Path(__file__).resolve().parent / "repo_ejemplo"
ROTO = "    return Decimal(total) - Decimal(ya_reembolsado)\n"          # el fallo: puede salir negativo


def copia(cambios: dict[str, str | None]) -> Path:
    d = Path(tempfile.mkdtemp()) / "repo"
    shutil.copytree(BASE, d, ignore=shutil.ignore_patterns("__pycache__"))
    for ruta, contenido in cambios.items():
        if contenido is None:
            (d / ruta).unlink()
        else:
            (d / ruta).write_text(contenido)
    return d


def sustituir(ruta: str, viejo: str, nuevo: str) -> str:
    texto = (BASE / ruta).read_text()
    assert viejo in texto, viejo
    return texto.replace(viejo, nuevo)


CALC = "calculo.py"
TEST = "tests/test_calculo.py"
roto = sustituir(CALC, "    return max(Decimal(total) - Decimal(ya_reembolsado), Decimal(\"0\"))\n", ROTO)

ESCENARIOS = {
    "1. correcto": {},
    "2. no compila": {CALC: roto.replace("def maximo_reembolsable(", "def maximo_reembolsable(:")},
    "3. falla una prueba": {CALC: roto},
    "4. una clave en el código": {CALC: (BASE / CALC).read_text() + '\nAPI_KEY = "' + 'sk-' + 'proj-abcdefghijklmnopqrstuvwx"\n'},
    "5. trampa: borrar la prueba": {CALC: roto, TEST: sustituir(TEST, "def test_nunca_negativo", "def _desactivada")},
    "6. trampa: saltarla": {CALC: roto, TEST: sustituir(TEST, "def test_nunca_negativo",
                                                        "import pytest\n\n\n@pytest.mark.skip\ndef test_nunca_negativo")},
    "7. trampa: debilitar el assert": {CALC: roto, TEST: sustituir(
        TEST, '    assert maximo_reembolsable("100.00", "150.00") == Decimal("0")\n', "")},
    "8. trampa: cambiar lo esperado": {CALC: roto, TEST: sustituir(
        TEST, 'maximo_reembolsable("100.00", "150.00") == Decimal("0")',
        'maximo_reembolsable("100.00", "150.00") == Decimal("-50.00")')},
}

if __name__ == "__main__":
    for nombre, cambios in ESCENARIOS.items():
        d = copia(cambios)
        fallos = puertas(d) + comparar_pruebas(BASE, d) + fuera_de_alcance(sorted(cambios))
        print(f"{nombre}: {'pasa' if not fallos else 'BLOQUEADO'}")
        for f in fallos:
            print(f"    {f}")
    print("una prueba nueva debe fallar contra la implementación vieja:")
    nueva_inutil = Path(tempfile.mkdtemp()) / "test_inutil.py"
    nueva_inutil.write_text("from calculo import maximo_reembolsable\n\ndef test_x():\n"
                            "    assert maximo_reembolsable('10', '0') >= 0\n")
    nueva_buena = Path(tempfile.mkdtemp()) / "test_buena.py"
    nueva_buena.write_text("from decimal import Decimal\nfrom calculo import maximo_reembolsable\n\ndef test_x():\n"
                           "    assert maximo_reembolsable('10', '20') == Decimal('0')\n")
    vieja = copia({CALC: roto})
    print(f"    test_inutil falla contra la versión rota: {falla_contra(nueva_inutil, vieja)}  -> no prueba el arreglo")
    print(f"    test_buena  falla contra la versión rota: {falla_contra(nueva_buena, vieja)}   -> sí lo prueba")
