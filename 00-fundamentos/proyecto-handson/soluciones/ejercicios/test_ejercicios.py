"""Ejercicio 3: clasifica cinco trabajos nuevos con la regla práctica."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from regla_practica import Trabajo, quien_lo_hace  # noqa: E402


def test_cinco_trabajos_nuevos():
    casos = {
        "Validar que un email tiene formato correcto": (Trabajo("", exacto=True), "función"),
        "Resumir la queja de un cliente para un supervisor": (Trabajo("", ambiguo=True), "modelo"),
        "Enviar el correo de confirmación al cliente": (Trabajo("", irreversible=True),
                                                         "validación + confirmación + auditoría"),
        "Mejorar una respuesta hasta que el revisor la apruebe": (Trabajo("", iterativo=True), "bucle acotado"),
        "Cobrar, empaquetar y enviar, en ese orden": (Trabajo("", orden_obligatorio=True, irreversible=True),
                                                       "validación + confirmación + auditoría"),
    }
    for descripcion, (t, esperado) in casos.items():
        assert quien_lo_hace(t) == esperado, descripcion
