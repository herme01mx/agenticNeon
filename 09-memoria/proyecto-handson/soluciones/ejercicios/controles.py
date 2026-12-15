"""Ejercicio 2: "Let users inspect, correct, and delete their memories" — también los hechos, en una sola llamada."""
import json

from neon.memoria import Hechos, Semantica


def exportar(user_id: str, hechos: Hechos, sem: Semantica) -> str:
    """Todo lo que el sistema sabe del cliente, con procedencia. Lo que se le enseñaría en "Mis datos"."""
    filas = hechos.db.execute("SELECT clave, valor, fuente, escrito FROM hechos WHERE user_id = ?", (user_id,))
    return json.dumps({
        "user_id": user_id,
        "hechos": [{"clave": c, "valor": json.loads(v), "fuente": f, "escrito": e} for c, v, f, e in filas],
        "memorias": [{"memory_id": m.memory_id, "statement": m.statement, "confidence": m.confidence,
                      "source_session_ids": m.source_session_ids, "expires_at": m.expires_at}
                     for m in sem.inspeccionar(user_id)],
    }, ensure_ascii=False, indent=1)


def borrar_todo(user_id: str, hechos: Hechos, sem: Semantica) -> dict:
    with hechos.db:
        n_hechos = hechos.db.execute("DELETE FROM hechos WHERE user_id = ?", (user_id,)).rowcount
    return {"hechos": n_hechos, "memorias": sem.olvidar_usuario(user_id)}
