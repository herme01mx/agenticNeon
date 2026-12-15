"""La API de Gemini directa, con el SDK oficial google-genai, y una herramienta de la tienda.

    NEON_PERMITIR_PAGO=1 python gemini_directo.py gemini-4-neon

Necesita GEMINI_API_KEY (~/.config/gemini.env). La guardia de neon.llm trata la API directa como de pago: la
capa gratuita de AI Studio existe, pero si la cuenta tiene facturación activa se cobra. Decide tú.
"""
import sys

from neon.agente import ejecutar_agente
from neon.llm import crear
from tienda import Tienda
from tienda.herramientas import herramientas
from tienda.prompts import SISTEMA_SOPORTE

modelo = crear(f"gemini:{sys.argv[1] if len(sys.argv) > 1 else 'gemini-4-neon'}")
r = ejecutar_agente(modelo, "¿Dónde está mi pedido P-1001?", herramientas(Tienda(), solo_lectura=True),
                    sistema=SISTEMA_SOPORTE, ver=True)
print("respuesta:", r.respuesta)
print(r.resumen())
