"""Ejercicio 2: una confirmación que deja rastro. Quién aprobó qué, cuándo, y qué se le enseñó."""
from neon.traza import Traza


class Aprobador:
    def __init__(self, traza: Traza, quien: str, decide):
        self.traza, self.quien, self.decide = traza, quien, decide
        self.registro: list[dict] = []

    def __call__(self, herramienta, entrada) -> bool:
        args = entrada.model_dump()
        self.traza.evento("approval_requested", herramienta=herramienta.nombre, args=args)
        ok = bool(self.decide(herramienta.nombre, args))
        self.traza.evento("approval_received", herramienta=herramienta.nombre, aprobado=ok, quien=self.quien)
        self.registro.append({"herramienta": herramienta.nombre, "args": args, "aprobado": ok, "quien": self.quien})
        return ok
