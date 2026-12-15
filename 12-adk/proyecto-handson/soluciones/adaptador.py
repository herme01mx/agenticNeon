"""Las herramientas del curso (neon.herramientas.Herramienta) como herramientas de ADK.

ADK construye el esquema a partir de la firma y el docstring de una función de Python. Aquí se genera esa función
a partir del modelo de Pydantic, y por dentro se llama a Herramienta.ejecutar(): se conservan la validación
estricta, los errores tipados y el timeout. La confirmación humana la pone ADK (require_confirmation).
"""
import inspect

from google.adk.tools import FunctionTool

from neon.herramientas import Herramienta


def a_adk(h: Herramienta) -> FunctionTool:
    campos = h.entrada.model_fields

    def f(**kwargs):
        return h.ejecutar(kwargs, confirmar=lambda herramienta, entrada: True)   # ya confirmó ADK, si hacía falta

    f.__name__ = h.nombre
    f.__doc__ = h.descripcion + "\n\nArgs:\n" + "\n".join(
        f"    {n}: {c.description or n}" for n, c in campos.items())
    f.__signature__ = inspect.Signature([inspect.Parameter(n, inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=str)
                                         for n in campos], return_annotation=dict)
    f.__annotations__ = {**{n: str for n in campos}, "return": dict}
    return FunctionTool(f, require_confirmation=h.requiere_confirmacion)
