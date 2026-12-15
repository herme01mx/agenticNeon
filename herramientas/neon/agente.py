"""El bucle del agente, acotado (GEMINI.md, secciones 1, 6 y 12).

    r = ejecutar_agente(modelo, "¿Dónde está P-1001?", herramientas(Tienda()), sistema=SISTEMA)
    r.respuesta, r.motivo, r.llamadas(), r.efectos(), r.resumen()

Todo bucle necesita límites que no dependan del modelo: vueltas, tokens, coste, tiempo y una regla de parada
ante fallos repetidos. Cuando se agota un límite, el agente no "lo intenta más fuerte": termina con un motivo
distinto de "fin" y la traza lo marca como run_escalated, para que lo vea un humano.
"""
from __future__ import annotations

import json
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable

from neon.herramientas import Herramienta, por_nombre
from neon.llm import Modelo
from neon.traza import Traza


@dataclass
class Presupuesto:
    max_vueltas: int = 8
    max_tokens: int = 40_000          # entrada + salida acumuladas
    max_coste: float = 0.05           # dólares
    max_segundos: float = 900.0
    max_fallos_repetidos: int = 2     # la misma llamada (herramienta y argumentos) fallando


@dataclass
class Paso:
    vuelta: int
    herramienta: str
    args: dict
    resultado: dict

    @property
    def ok(self) -> bool:
        return bool(self.resultado.get("ok"))


@dataclass
class Resultado:
    respuesta: str
    motivo: str                       # fin | max_vueltas | max_tokens | max_coste | max_segundos | fallos_repetidos
    modelo: str = ""
    pasos: list[Paso] = field(default_factory=list)
    vueltas: int = 0
    entrada: int = 0
    salida: int = 0
    coste: float = 0.0
    segundos: float = 0.0
    mensajes: list[dict] = field(default_factory=list)
    efectos_ok: list[Paso] = field(default_factory=list)

    def llamadas(self) -> list[str]:
        return [p.herramienta for p in self.pasos]

    def efectos(self) -> list[Paso]:
        return self.efectos_ok

    def errores(self) -> list[Paso]:
        return [p for p in self.pasos if not p.ok]

    def resumen(self) -> str:
        return (f"modelo={self.modelo} motivo={self.motivo} vueltas={self.vueltas} llamadas={len(self.pasos)} "
                f"errores={len(self.errores())} efectos={len(self.efectos_ok)} entrada={self.entrada} "
                f"salida={self.salida} coste={self.coste:.4f} segundos={self.segundos:.0f}")


def ejecutar_agente(modelo: Modelo, tarea: str, herramientas: list[Herramienta], sistema: str | None = None,
                    presupuesto: Presupuesto | None = None,
                    confirmar: Callable[[Herramienta, object], bool] | None = None,
                    traza: Traza | None = None, previos: list[dict] | None = None,
                    ver: bool = False) -> Resultado:
    p = presupuesto or Presupuesto()
    traza = traza or Traza()
    mapa = por_nombre(herramientas)
    esquemas = [h.esquema() for h in herramientas] or None
    mensajes = ([{"role": "system", "content": sistema}] if sistema else []) + list(previos or []) + \
               [{"role": "user", "content": tarea}]
    r = Resultado(respuesta="", motivo="max_vueltas", modelo=modelo.nombre, mensajes=mensajes)
    fallos: Counter = Counter()
    t0 = time.monotonic()
    traza.evento("run_started", modelo=modelo.nombre, herramientas=list(mapa), tarea=tarea[:200])

    def cerrar(motivo: str, respuesta: str = "") -> Resultado:
        r.motivo, r.respuesta, r.segundos = motivo, respuesta, time.monotonic() - t0
        if motivo == "fin":
            traza.evento("run_completed", vueltas=r.vueltas, motivo=motivo)
        else:
            traza.evento("run_escalated", vueltas=r.vueltas, motivo=motivo)
        return r

    for vuelta in range(1, p.max_vueltas + 1):
        # Los límites se comprueban ANTES de gastar otra petición
        if time.monotonic() - t0 > p.max_segundos:
            return cerrar("max_segundos")
        if r.entrada + r.salida > p.max_tokens:
            return cerrar("max_tokens")
        if r.coste > p.max_coste:
            return cerrar("max_coste")
        r.vueltas = vuelta
        respuesta = modelo.responder(mensajes, herramientas=esquemas)
        r.entrada += respuesta.entrada
        r.salida += respuesta.salida
        r.coste += respuesta.coste
        traza.evento("model_called", vuelta=vuelta, entrada=respuesta.entrada, salida=respuesta.salida,
                     coste=respuesta.coste, segundos=round(respuesta.segundos, 2), fin=respuesta.fin)
        if not respuesta.llamadas:
            mensajes.append({"role": "assistant", "content": respuesta.texto})
            return cerrar("fin", respuesta.texto)
        mensajes.append(respuesta.como_mensaje())
        for c in respuesta.llamadas:
            traza.evento("tool_requested", vuelta=vuelta, herramienta=c.nombre, args=c.args)
            h = mapa.get(c.nombre)
            if h is None:
                res = {"ok": False, "error": {"tipo": "herramienta_desconocida",
                                              "mensaje": f"no existe {c.nombre}; existen: {', '.join(mapa)}"}}
            else:
                res = h.ejecutar(c.args, confirmar=confirmar, traza_id=traza.trace_id)
                traza.evento("tool_validated", herramienta=c.nombre,
                             valido=res.get("ok") or res["error"]["tipo"] not in ("validacion",))
            traza.evento("tool_completed", herramienta=c.nombre, ok=res.get("ok"),
                         error=None if res.get("ok") else res["error"]["tipo"])
            paso = Paso(vuelta, c.nombre, c.args, res)
            r.pasos.append(paso)
            if res.get("ok") and h is not None and h.efecto:
                r.efectos_ok.append(paso)
            if ver:
                print(f"    [{vuelta}] {c.nombre}({json.dumps(c.args, ensure_ascii=False)}) -> "
                      f"{_corto(res)}", flush=True)
            mensajes.append({"role": "tool", "tool_call_id": c.id,
                             "content": json.dumps(res, ensure_ascii=False, default=str)})
            if not res.get("ok"):
                clave = (c.nombre, json.dumps(c.args, sort_keys=True, ensure_ascii=False))
                fallos[clave] += 1
                if fallos[clave] >= p.max_fallos_repetidos:
                    return cerrar("fallos_repetidos")
    r.segundos = time.monotonic() - t0
    return cerrar("max_vueltas")


def _corto(res: dict, n: int = 140) -> str:
    s = json.dumps(res.get("resultado") if res.get("ok") else {"error": res["error"]}, ensure_ascii=False,
                   default=str)
    return s if len(s) <= n else s[:n] + "…"
