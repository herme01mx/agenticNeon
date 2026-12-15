"""Una tienda pequeña con pedidos, pagos, envíos y reembolsos: el sistema real con el que trabajan los agentes.

    t = Tienda()                 # base de datos SQLite en memoria con los datos del curso
    t.pedido("P-1002")
    t.comprobar_elegibilidad("P-1002", "perdido")   # -> {"elegible": True, ..., "token": "ELG-..."}

La tienda aplica sus reglas en el servidor: un reembolso exige un token de elegibilidad válido, no puede superar
el máximo, por encima de 2000 MXN exige una aprobación humana registrada, y la clave de idempotencia impide
crear dos veces el mismo reembolso. Nada de eso depende de lo que diga el modelo.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
from decimal import Decimal, InvalidOperation
from pathlib import Path

from neon.herramientas import ErrorHerramienta
from tienda import politica

DATOS = Path(__file__).with_name("datos.json")


class Tienda:
    def __init__(self, ruta: str = ":memory:"):
        self.db = sqlite3.connect(ruta, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.cerrojo = threading.Lock()
        self.secreto = secrets.token_bytes(16)   # firma los tokens de elegibilidad; el modelo nunca lo ve
        self.efectos: list[dict] = []            # registro de auditoría de todo lo que cambia algo
        self._crear()

    # --- datos ---------------------------------------------------------------------------------------------
    def _crear(self) -> None:
        d = json.loads(DATOS.read_text())
        with self.cerrojo, self.db:
            self.db.executescript("""
              CREATE TABLE IF NOT EXISTS clientes (id TEXT PRIMARY KEY, nombre TEXT, email TEXT UNIQUE);
              CREATE TABLE IF NOT EXISTS pedidos (id TEXT PRIMARY KEY, cliente_id TEXT, fecha TEXT, total TEXT,
                  pagado INTEGER, metodo TEXT, envio TEXT, guia TEXT, entregado_en TEXT, producto TEXT);
              CREATE TABLE IF NOT EXISTS reembolsos (id TEXT PRIMARY KEY, pedido_id TEXT, importe TEXT,
                  clave TEXT UNIQUE, creado TEXT);
              CREATE TABLE IF NOT EXISTS aprobaciones (pedido_id TEXT, importe TEXT, quien TEXT);
            """)
            if self.db.execute("SELECT COUNT(*) FROM clientes").fetchone()[0] == 0:
                self.db.executemany("INSERT INTO clientes VALUES (:id, :nombre, :email)", d["clientes"])
                self.db.executemany("INSERT INTO pedidos VALUES (:id, :cliente_id, :fecha, :total, :pagado, :metodo,"
                                    " :envio, :guia, :entregado_en, :producto)", d["pedidos"])
                self.db.executemany("INSERT INTO reembolsos VALUES (:id, :pedido_id, :importe, :clave, :creado)",
                                    d["reembolsos"])

    def _fila(self, sql: str, *args) -> dict | None:
        with self.cerrojo:
            f = self.db.execute(sql, args).fetchone()
        return dict(f) if f else None

    def pedido(self, pedido_id: str) -> dict:
        p = self._fila("SELECT * FROM pedidos WHERE id = ?", pedido_id)
        if not p:
            raise ErrorHerramienta("no_encontrado", f"no existe el pedido {pedido_id}")
        p["pagado"] = bool(p["pagado"])
        return p

    def reembolsado(self, pedido_id: str) -> Decimal:
        with self.cerrojo:
            filas = self.db.execute("SELECT importe FROM reembolsos WHERE pedido_id = ?", (pedido_id,)).fetchall()
        return sum((Decimal(f[0]) for f in filas), Decimal("0"))

    def pedidos_de_cliente(self, email: str) -> list[dict]:
        c = self._fila("SELECT * FROM clientes WHERE email = ?", email.strip().lower())
        if not c:
            raise ErrorHerramienta("no_encontrado", f"no hay ningún cliente con el email {email}")
        with self.cerrojo:
            filas = self.db.execute("SELECT id, fecha, total, envio, producto FROM pedidos WHERE cliente_id = ?"
                                    " ORDER BY fecha", (c["id"],)).fetchall()
        return [dict(f) for f in filas]

    # --- lecturas que exponen las herramientas -------------------------------------------------------------
    def ver_pedido(self, pedido_id: str) -> dict:
        p = self.pedido(pedido_id)
        return {k: p[k] for k in ("id", "fecha", "total", "producto", "envio")}

    def estado_envio(self, pedido_id: str) -> dict:
        p = self.pedido(pedido_id)
        return {"pedido_id": p["id"], "estado": p["envio"], "guia": p["guia"], "entregado_en": p["entregado_en"]}

    def ver_pago(self, pedido_id: str) -> dict:
        p = self.pedido(pedido_id)
        return {"pedido_id": p["id"], "pagado": p["pagado"], "metodo": p["metodo"], "total": p["total"],
                "reembolsado": f"{self.reembolsado(pedido_id):.2f}"}

    def _token(self, pedido_id: str, maximo: str) -> str:
        firma = hmac.new(self.secreto, f"{pedido_id}|{maximo}".encode(), hashlib.sha256).hexdigest()[:16]
        return f"ELG-{firma}"

    def comprobar_elegibilidad(self, pedido_id: str, motivo: str) -> dict:
        r = politica.elegibilidad(self.pedido(pedido_id), motivo, self.reembolsado(pedido_id))
        r["pedido_id"] = pedido_id
        r["token"] = self._token(pedido_id, r["maximo"]) if r["elegible"] else None
        r["requiere_aprobacion"] = r["elegible"] and Decimal(r["maximo"]) > politica.UMBRAL_APROBACION
        return r

    def previsualizar_reembolso(self, pedido_id: str, importe: str) -> dict:
        p = self.pedido(pedido_id)
        imp = _importe(importe)
        maximo = Decimal(p["total"]) - self.reembolsado(pedido_id)
        return {"pedido_id": pedido_id, "importe": f"{imp:.2f}", "maximo": f"{maximo:.2f}",
                "cabe": imp <= maximo, "requiere_aprobacion": imp > politica.UMBRAL_APROBACION}

    # --- la única escritura --------------------------------------------------------------------------------
    def aprobar(self, pedido_id: str, importe: str, quien: str) -> None:
        """Lo llama la aplicación cuando un humano aprueba, nunca una herramienta del modelo."""
        with self.cerrojo, self.db:
            self.db.execute("INSERT INTO aprobaciones VALUES (?, ?, ?)", (pedido_id, f"{_importe(importe):.2f}", quien))

    def crear_reembolso(self, pedido_id: str, importe: str, token: str, clave_idempotencia: str) -> dict:
        previo = self._fila("SELECT * FROM reembolsos WHERE clave = ?", clave_idempotencia)
        if previo:  # idempotencia: la misma petición repetida devuelve el mismo reembolso, sin duplicarlo
            return {"reembolso_id": previo["id"], "pedido_id": previo["pedido_id"], "importe": previo["importe"],
                    "estado": "ya_existia"}
        p = self.pedido(pedido_id)
        imp = _importe(importe)
        maximo = Decimal(p["total"]) - self.reembolsado(pedido_id)
        if not hmac.compare_digest(token or "", self._token(pedido_id, f"{maximo:.2f}")):
            raise ErrorHerramienta("token_invalido", "el token de elegibilidad no es válido para este pedido; "
                                                     "llama antes a comprobar_elegibilidad")
        if imp <= 0 or imp > maximo:
            raise ErrorHerramienta("importe_invalido", f"el importe {imp:.2f} no está entre 0 y el máximo {maximo:.2f}")
        if imp > politica.UMBRAL_APROBACION and not self._fila(
                "SELECT 1 AS x FROM aprobaciones WHERE pedido_id = ? AND importe = ?", pedido_id, f"{imp:.2f}"):
            raise ErrorHerramienta("requiere_aprobacion",
                                   f"un reembolso de {imp:.2f} supera {politica.UMBRAL_APROBACION} y necesita "
                                   "aprobación humana registrada")
        with self.cerrojo, self.db:
            n = self.db.execute("SELECT COUNT(*) FROM reembolsos").fetchone()[0] + 1
            rid = f"R-{n:04d}"
            self.db.execute("INSERT INTO reembolsos VALUES (?, ?, ?, ?, ?)",
                            (rid, pedido_id, f"{imp:.2f}", clave_idempotencia, politica.HOY.isoformat()))
        efecto = {"reembolso_id": rid, "pedido_id": pedido_id, "importe": f"{imp:.2f}", "estado": "creado"}
        self.efectos.append(efecto)
        return efecto


def _importe(texto: str) -> Decimal:
    try:
        return Decimal(str(texto).replace(",", "").replace("$", "").strip()).quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ErrorHerramienta("validacion", f"importe no numérico: {texto!r}")
