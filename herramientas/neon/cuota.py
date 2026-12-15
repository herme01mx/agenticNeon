"""El cupo gratuito de OpenRouter (50 peticiones al día) y el tope que se pone el propio curso.

    python -m neon.cuota              # cuántas peticiones quedan hoy
    python -m neon.cuota --quedan 6   # termina con error si quedan menos de 6 (para los verificar.sh)

Cada petición a OpenRouter pasa por gastar(), que la anota en .lab/openrouter/AAAA-MM-DD y se niega a superar
OPENROUTER_TOPE_DIA. Así un bucle mal acotado no se come el cupo del día.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path


class SinCupo(RuntimeError):
    pass


def _fichero() -> Path:
    lab = Path(os.environ.get("LAB", Path(__file__).resolve().parents[2] / ".lab"))
    d = lab / "openrouter"
    d.mkdir(parents=True, exist_ok=True)
    return d / dt.date.today().isoformat()


def usadas_hoy() -> int:
    f = _fichero()
    return int(f.read_text()) if f.exists() else 0


def tope() -> int:
    return int(os.environ.get("OPENROUTER_TOPE_DIA", "40"))


def gastar(n: int = 1) -> None:
    usadas = usadas_hoy()
    if usadas + n > tope():
        raise SinCupo(f"tope del curso alcanzado: {usadas} de {tope()} peticiones hoy (OPENROUTER_TOPE_DIA)")
    _fichero().write_text(str(usadas + n))


def remoto() -> dict:
    """Lo que dice OpenRouter de la clave: límite, lo que queda y si es de nivel gratuito."""
    req = urllib.request.Request("https://openrouter.ai/api/v1/key",
                                 headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["data"]


def quedan() -> int:
    local = tope() - usadas_hoy()
    try:
        d = remoto()
        lejos = d.get("limit_remaining")
        return min(local, int(lejos)) if lejos is not None else local
    except Exception:
        return local


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--quedan", type=int, default=None)
    o = a.parse_args()
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("sin clave de OpenRouter"); sys.exit(1)
    q = quedan()
    print(f"usadas hoy por el curso: {usadas_hoy()}; tope: {tope()}; quedan: {q}")
    if o.quedan is not None and q < o.quedan:
        sys.exit(1)


if __name__ == "__main__":
    main()
