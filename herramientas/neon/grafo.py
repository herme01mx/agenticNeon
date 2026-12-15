"""Un motor de grafos mínimo (GEMINI.md, sección 5), para entender lo que hace ADK antes de usarlo (módulo 12).

    g = Grafo(EstadoCaso)
    g.nodo("cargar", cargar)                     # fn(estado) -> dict de cambios
    g.nodo("riesgo", riesgo)                     # ... o (cambios, ruta)
    g.unir("juntar", juntar, espera=["pago", "envio"])
    g.arista(INICIO, "cargar"); g.arista("cargar", "pago"); g.arista("cargar", "envio")   # fan-out
    g.arista("riesgo", "aprobar", ruta="alto"); g.arista("riesgo", "ejecutar", ruta="bajo")
    r = await g.ejecutar(EstadoCaso(...), almacen=Almacen("runs.db"))
    r.estado, r.camino, r.situacion          # situacion: "fin" | "esperando"
    r = await g.reanudar(r.run_id, {"aprobado": True}, almacen)

- Nodo: función, llamada al modelo, agente o espera humana. Arista: condición de paso (ruta). Estado: un modelo
  de Pydantic, validado en cada cambio.
- Las ramas sin dependencias entre sí se ejecutan a la vez (asyncio); un nodo `unir` espera a todas.
- Una ruta que no está entre las aristas del nodo es un error: la ruta elegida se valida contra la lista.
- Esperar a un humano NO es una instrucción en el prompt: el nodo lanza Pausa, el motor guarda el estado en
  SQLite y termina. reanudar() lo carga, mete el evento en el estado y vuelve a ejecutar el nodo que se pausó
  (que ahora ve la decisión), aunque sea otro proceso, horas después.
"""
from __future__ import annotations

import asyncio
import inspect
import json
import sqlite3
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

from pydantic import BaseModel

from neon.traza import Traza

INICIO, FIN = "START", "END"


class Pausa(Exception):
    """La lanza un nodo para detener el flujo hasta que llegue un evento externo (una aprobación, un dato)."""

    def __init__(self, motivo: str, **datos: Any):
        super().__init__(motivo)
        self.motivo, self.datos = motivo, datos


class RutaInvalida(RuntimeError):
    pass


@dataclass
class Ejecucion:
    run_id: str
    estado: BaseModel
    camino: list[str]
    situacion: str                 # fin | esperando
    pausa: dict | None = None


@dataclass
class _Nodo:
    nombre: str
    fn: Callable
    espera: set[str] = field(default_factory=set)   # para los nodos que unen ramas


class Almacen:
    """Persiste las ejecuciones en pausa. Con ruta=":memory:" vive lo que el proceso."""

    def __init__(self, ruta: str = ":memory:"):
        self.db = sqlite3.connect(ruta)
        self.db.execute("CREATE TABLE IF NOT EXISTS ejecuciones (run_id TEXT PRIMARY KEY, estado TEXT, "
                        "pendientes TEXT, camino TEXT, pausa TEXT)")

    def guardar(self, run_id: str, estado: BaseModel, pendientes: list[str], camino: list[str], pausa: dict):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO ejecuciones VALUES (?, ?, ?, ?, ?)",
                            (run_id, estado.model_dump_json(), json.dumps(pendientes), json.dumps(camino),
                             json.dumps(pausa, ensure_ascii=False, default=str)))

    def cargar(self, run_id: str) -> tuple[str, list[str], list[str], dict]:
        f = self.db.execute("SELECT estado, pendientes, camino, pausa FROM ejecuciones WHERE run_id = ?",
                            (run_id,)).fetchone()
        if not f:
            raise KeyError(f"no hay ninguna ejecución en pausa con run_id={run_id}")
        return f[0], json.loads(f[1]), json.loads(f[2]), json.loads(f[3])

    def borrar(self, run_id: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM ejecuciones WHERE run_id = ?", (run_id,))


class Grafo:
    def __init__(self, tipo_estado: type[BaseModel], max_pasos: int = 50):
        self.tipo = tipo_estado
        self.nodos: dict[str, _Nodo] = {}
        self.aristas: list[tuple[str, str, str | None]] = []
        self.max_pasos = max_pasos

    def nodo(self, nombre: str, fn: Callable) -> "Grafo":
        self.nodos[nombre] = _Nodo(nombre, fn)
        return self

    def unir(self, nombre: str, fn: Callable, espera: list[str]) -> "Grafo":
        self.nodos[nombre] = _Nodo(nombre, fn, set(espera))
        return self

    def arista(self, desde: str, hacia: str, ruta: str | None = None) -> "Grafo":
        for n in (desde, hacia):
            if n not in (INICIO, FIN) and n not in self.nodos:
                raise ValueError(f"nodo desconocido: {n}")
        self.aristas.append((desde, hacia, ruta))
        return self

    def rutas(self, nodo: str) -> set[str]:
        return {r for d, _, r in self.aristas if d == nodo and r is not None}

    def _siguientes(self, nodo: str, ruta: str | None) -> list[str]:
        salidas = [(h, r) for d, h, r in self.aristas if d == nodo]
        if ruta is not None and ruta not in {r for _, r in salidas}:
            raise RutaInvalida(f"{nodo} eligió la ruta {ruta!r}, que no está entre {sorted(self.rutas(nodo))}")
        return [h for h, r in salidas if r is None or r == ruta]

    async def _llamar(self, n: _Nodo, estado: BaseModel):
        if inspect.iscoroutinefunction(n.fn):
            salida = await n.fn(estado)
        else:
            salida = await asyncio.to_thread(n.fn, estado)
        cambios, ruta = (salida if isinstance(salida, tuple) else (salida, None))
        return cambios or {}, ruta

    async def ejecutar(self, estado: BaseModel, almacen: Almacen | None = None, traza: Traza | None = None,
                       run_id: str | None = None, _pendientes: list[str] | None = None,
                       _camino: list[str] | None = None) -> Ejecucion:
        traza = traza or Traza()
        run_id = run_id or uuid.uuid4().hex[:12]
        camino = list(_camino or [])
        hechos = set(camino)
        frente = list(_pendientes) if _pendientes is not None else self._siguientes(INICIO, None)
        for _ in range(self.max_pasos):
            frente = [n for n in dict.fromkeys(frente) if n != FIN]
            if not frente:
                return Ejecucion(run_id, estado, camino, "fin")
            # Un nodo que une ramas solo se ejecuta cuando han terminado todas las que espera
            listos = [n for n in frente if self.nodos[n].espera <= hechos]
            if not listos:
                raise RuntimeError(f"bloqueo: {frente} esperan ramas que no llegarán")
            aplazados = [n for n in frente if n not in listos]
            resultados = await asyncio.gather(*(self._llamar(self.nodos[n], estado) for n in listos),
                                              return_exceptions=True)
            siguiente = list(aplazados)
            for nombre, res in zip(listos, resultados):
                if isinstance(res, Pausa):
                    # Al reanudar se vuelve a ejecutar ESTE nodo, ya con la decisión humana en el estado
                    pendientes = [nombre] + aplazados
                    pausa = {"nodo": nombre, "motivo": res.motivo, **res.datos}
                    if almacen is None:
                        raise RuntimeError("un nodo pidió una pausa y no hay almacén donde guardar el estado")
                    almacen.guardar(run_id, estado, pendientes, camino, pausa)
                    traza.evento("approval_requested", run_id=run_id, **pausa)
                    return Ejecucion(run_id, estado, camino, "esperando", pausa)
                if isinstance(res, BaseException):
                    raise res
                cambios, ruta = res
                estado = self.tipo.model_validate({**estado.model_dump(), **cambios})
                camino.append(nombre)
                hechos.add(nombre)
                if ruta is not None:
                    traza.evento("route_selected", run_id=run_id, nodo=nombre, ruta=ruta)
                siguiente += self._siguientes(nombre, ruta)
            frente = siguiente
        raise RuntimeError(f"más de {self.max_pasos} pasos: ¿un ciclo sin condición de salida?")

    async def reanudar(self, run_id: str, evento: dict, almacen: Almacen, traza: Traza | None = None) -> Ejecucion:
        """Sigue una ejecución en pausa. El evento (p. ej. {"aprobado": True, "aprobador": "ana"}) entra en el estado."""
        traza = traza or Traza()
        estado_json, pendientes, camino, pausa = almacen.cargar(run_id)
        estado = self.tipo.model_validate({**json.loads(estado_json), **evento})
        traza.evento("approval_received", run_id=run_id, nodo=pausa["nodo"], evento=evento)
        almacen.borrar(run_id)
        return await self.ejecutar(estado, almacen, traza, run_id, pendientes, camino)
