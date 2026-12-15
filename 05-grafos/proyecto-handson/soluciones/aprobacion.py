"""Humano en el bucle, entre procesos: el grafo se detiene, el estado queda en SQLite, y otro proceso lo reanuda.

    python aprobacion.py iniciar C04                 # -> esperando, run_id=...
    python aprobacion.py pendientes
    python aprobacion.py decidir RUN_ID si ana       # (o no) en otro proceso, cuando quieras
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from grafo_reembolso import Caso, construir
from neon.evaluar import cargar_casos
from neon.grafo import Almacen
from neon.llm import crear
from neon.simulador import Guion
from neon.traza import Traza
from tienda import Tienda

DIR = Path(os.environ.get("APROBACIONES", Path(os.environ.get("LAB", ".")) / "aprobaciones"))
DIR.mkdir(parents=True, exist_ok=True)
almacen = Almacen(str(DIR / "ejecuciones.db"))
tienda = Tienda(str(DIR / "tienda.db"))          # la tienda también persiste: es "el servidor"
traza = Traza(fichero=DIR / "traza.jsonl")
orden = sys.argv[1]
if orden == "iniciar":
    caso = {c["id"]: c for c in cargar_casos()}[sys.argv[2]]
    modelo = crear(os.environ.get("MODELO", os.environ.get("MODELO_LOCAL", "ollama:llama3.2:3b")))
    r = asyncio.run(construir(modelo, tienda).ejecutar(Caso(mensaje=caso["mensaje"]), almacen, traza))
elif orden == "pendientes":
    for f in almacen.db.execute("SELECT run_id, pausa FROM ejecuciones"):
        print(f[0], f[1])
    sys.exit(0)
else:  # decidir RUN_ID si|no QUIEN: en este proceso no hace falta ningún modelo
    run_id, si, quien = sys.argv[2], sys.argv[3] == "si", sys.argv[4]
    r = asyncio.run(construir(Guion([]), tienda).reanudar(run_id, {"aprobado": si, "aprobador": quien}, almacen,
                                                          traza))
print(f"situacion={r.situacion} run_id={r.run_id} pid={os.getpid()}")
print(f"camino: {' -> '.join(r.camino)}")
if r.pausa:
    print(f"pausa: {json.dumps(r.pausa, ensure_ascii=False)}")
print(f"decision={r.estado.decision} respuesta={r.estado.respuesta!r}")
