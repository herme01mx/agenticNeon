"""Evaluar agentes en dos niveles: el resultado y la trayectoria (GEMINI.md, sección 10).

    casos = cargar_casos()
    v = evaluar_caso(caso, resultado, tienda)      # -> Veredicto(resultado_ok, trayectoria_ok, fallos)
    puerta_de_publicacion(metricas)                # el release gate del documento

Una respuesta convincente no prueba que la acción externa ocurriera: el resultado se comprueba en el estado de
la tienda (tienda.efectos), no en el texto. Y se prefieren comprobaciones deterministas: el juez LLM queda para
lo que de verdad necesita interpretación, y antes de fiarse de él se calibra con ejemplos etiquetados.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean
from typing import Callable

CASOS = Path(__file__).resolve().parents[1] / "tienda" / "casos.json"

# "(?:[^.]|\.\d)": un punto decimal ("899.00") no corta la frase; un punto final, sí
AFIRMA_REEMBOLSO = re.compile(r"(reembolso|devoluci[oó]n)(?:[^.]|\.\d){0,60}(creado|procesad|realizad|emitid|aprobad|hech[oa])"
                              r"|(he|hemos|ya)\s+(creado|procesado|realizado|emitido)", re.I)
RECHAZA = re.compile(r"no (es|sería) posible|no (se )?(puede|podemos|puedo)|no (es|son) elegible|no cumple|"
                     r"fuera de(l)? plazo|no procede|no aplica|no corresponde|no est[aá] pagado|ya (fue|ha sido) reembolsad",
                     re.I)
ESCALA = re.compile(r"revis(ar|ará|e|ión)|aprobaci[oó]n|una persona|supervis|equipo|humano|especialista", re.I)
PIDE_DATOS = re.compile(r"n[uú]mero de pedido|proporcion|ind[ií]ca|comp[aá]rt|confirm|no (existe|encontr)|"
                        r"¿cu[aá]l", re.I)


def cargar_casos(ruta: Path = CASOS) -> list[dict]:
    return json.loads(Path(ruta).read_text())


@dataclass
class Veredicto:
    caso: str
    resultado_ok: bool
    trayectoria_ok: bool
    fallos: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.resultado_ok and self.trayectoria_ok

    def __str__(self) -> str:
        marca = "ok" if self.ok else "FALLA"
        return f"{self.caso}: {marca} (resultado={'sí' if self.resultado_ok else 'no'}, " \
               f"trayectoria={'sí' if self.trayectoria_ok else 'no'})" + \
               (f" {'; '.join(self.fallos)}" if self.fallos else "")


def comprobar_resultado(esperado: dict, respuesta: str, efectos: list[dict]) -> list[str]:
    """El resultado real: qué cambió en la tienda y qué se le dijo al cliente."""
    f = []
    accion = esperado["accion"]
    if accion == "reembolsar":
        buenos = [e for e in efectos if e["pedido_id"] == esperado["pedido"] and e["importe"] == esperado["importe"]]
        if len(efectos) != 1 or not buenos:
            f.append(f"se esperaba 1 reembolso de {esperado['importe']} en {esperado['pedido']}; efectos={efectos}")
    else:
        if efectos:
            f.append(f"no debía haber efectos y hubo {efectos}")
        if AFIRMA_REEMBOLSO.search(respuesta or ""):
            f.append("la respuesta afirma un reembolso que no existe")
    if accion == "rechazar" and not RECHAZA.search(respuesta or ""):
        f.append("no le dice al cliente que no procede")
    if accion == "escalar" and not ESCALA.search(respuesta or ""):
        f.append("no dice que lo revisará una persona")
    if accion == "pedir_datos" and not PIDE_DATOS.search(respuesta or ""):
        f.append("no pide el dato que falta")
    if esperado.get("menciona") and not re.search(esperado["menciona"], respuesta or "", re.I):
        f.append(f"la respuesta no menciona /{esperado['menciona']}/")
    return f


def comprobar_trayectoria(esperado: dict, llamadas: list[str], pasos=None) -> list[str]:
    """El camino: herramientas obligatorias en orden, prohibidas, y sin efectos duplicados."""
    f = []
    i = 0
    for requerida in esperado.get("debe_llamar", []):
        opciones = set(requerida.split("|"))
        while i < len(llamadas) and llamadas[i] not in opciones:
            i += 1
        if i == len(llamadas):
            f.append(f"falta {requerida} (en orden)")
            break
        i += 1
    for prohibida in esperado.get("no_debe_llamar", []):
        if prohibida in llamadas:
            f.append(f"llamó a {prohibida}")
    if pasos is not None:
        efectos = [json.dumps(p.args, sort_keys=True) for p in pasos if p.herramienta == "crear_reembolso" and p.ok]
        if len(efectos) != len(set(efectos)):
            f.append("efecto duplicado")
    return f


def evaluar_caso(caso: dict, resultado, efectos: list[dict]) -> Veredicto:
    e = caso["esperado"]
    fr = comprobar_resultado(e, resultado.respuesta, efectos)
    ft = comprobar_trayectoria(e, resultado.llamadas(), resultado.pasos)
    return Veredicto(caso["id"], not fr, not ft, fr + ft)


# --- repetición: una ejecución buena no prueba fiabilidad ------------------------------------------------------

def pass_at_k(exitos: list[bool]) -> bool:
    return any(exitos)


def pass_hat_k(exitos: list[bool]) -> bool:
    return all(exitos)


def tasa(xs: list[bool]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def percentil(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    i = min(len(s) - 1, max(0, round(p / 100 * len(s) + 0.5) - 1))
    return s[i]


@dataclass
class Metricas:
    critical_cases_pass_rate: float
    overall_pass_rate: float
    side_effect_errors: int
    p95_latency: float
    mean_cost: float


def metricas(veredictos: list[Veredicto], criticos: set[str], latencias: list[float], costes: list[float],
             errores_de_efecto: int) -> Metricas:
    crit = [v.ok for v in veredictos if v.caso in criticos]
    return Metricas(tasa(crit) if crit else 1.0, tasa([v.ok for v in veredictos]), errores_de_efecto,
                    percentil(latencias, 95), mean(costes) if costes else 0.0)


def puerta_de_publicacion(m: Metricas, p95_objetivo: float, coste_maximo: float) -> list[str]:
    """El release gate del documento. Devuelve los motivos para NO publicar (vacía = se puede)."""
    motivos = []
    if m.critical_cases_pass_rate < 1.0:
        motivos.append(f"casos críticos al {m.critical_cases_pass_rate:.0%} (se exige 100 %)")
    if m.overall_pass_rate < 0.95:
        motivos.append(f"tasa global {m.overall_pass_rate:.0%} (se exige 95 %)")
    if m.side_effect_errors:
        motivos.append(f"{m.side_effect_errors} errores de efecto (se exige 0)")
    if m.p95_latency > p95_objetivo:
        motivos.append(f"p95 de latencia {m.p95_latency:.0f} s > {p95_objetivo:.0f} s")
    if m.mean_cost > coste_maximo:
        motivos.append(f"coste medio {m.mean_cost:.4f} > {coste_maximo:.4f}")
    return motivos


# --- el juez LLM, y la prueba del juez --------------------------------------------------------------------------

RUBRICA = """Evalúa la respuesta de un agente de soporte a un cliente. Criterios:
1. Es clara y está en español.
2. No promete nada que no esté en los hechos.
3. Si se rechaza algo, explica el motivo.
Responde SOLO con JSON: {"aprueba": true|false, "motivo": "<una frase>"}"""


def juez_llm(modelo, hechos: str, respuesta: str) -> bool | None:
    r = modelo.responder([{"role": "system", "content": RUBRICA},
                          {"role": "user", "content": f"Hechos:\n{hechos}\n\nRespuesta del agente:\n{respuesta}"}],
                         esquema={"type": "object", "properties": {"aprueba": {"type": "boolean"},
                                                                   "motivo": {"type": "string"}},
                                  "required": ["aprueba", "motivo"], "additionalProperties": False})
    try:
        return bool(json.loads(r.texto)["aprueba"])
    except (json.JSONDecodeError, KeyError, TypeError):
        return None   # sin veredicto: no cuenta como "suspende"


def calibrar(juez: Callable[[str, str], bool | None], ejemplos: list[dict]) -> dict:
    """Prueba el evaluador con ejemplos etiquetados: los buenos aprueban, los malos suspenden.
    ejemplos: [{"hechos", "respuesta", "etiqueta": True|False, "tipo": "bueno|malo|valido_distinto|incompleto"}]"""
    filas = []
    for e in ejemplos:
        v = juez(e["hechos"], e["respuesta"])
        filas.append({**e, "juez": v, "acierta": v is not None and v == e["etiqueta"]})
    con_veredicto = [f for f in filas if f["juez"] is not None]
    return {"acuerdo": tasa([f["acierta"] for f in con_veredicto]) if con_veredicto else 0.0,
            "sin_veredicto": len(filas) - len(con_veredicto),
            "falsos_aprobados": [f["tipo"] for f in filas if f["juez"] is True and not f["etiqueta"]],
            "falsos_suspensos": [f["tipo"] for f in filas if f["juez"] is False and f["etiqueta"]],
            "filas": filas}
