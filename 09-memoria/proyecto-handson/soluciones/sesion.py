"""El ciclo de vida de una sesión (GEMINI.md, sección 9): la respuesta no espera a la extracción de memorias.

    Inicio   -> contexto_inicial (hechos exactos + memorias relevantes, acotado)
    Durante  -> los hechos confirmados se escriben al momento; la extracción semántica va a una cola
    Fin      -> se vacía la cola (extraer, deduplicar, guardar procedencia)
"""
import asyncio


class Asistente:
    def __init__(self, responder, extraer):
        self.responder = responder          # fn(texto) -> respuesta (el camino crítico)
        self.extraer = extraer              # async fn(user_id, texto, session_id) (fuera del camino crítico)
        self.pendientes: set[asyncio.Task] = set()

    async def turno(self, user_id: str, texto: str, session_id: str) -> str:
        respuesta = await asyncio.to_thread(self.responder, texto)
        tarea = asyncio.create_task(self.extraer(user_id, texto, session_id))   # se encola, no se espera
        self.pendientes.add(tarea)
        tarea.add_done_callback(self.pendientes.discard)
        return respuesta

    async def cerrar(self) -> None:
        if self.pendientes:
            await asyncio.gather(*self.pendientes)
