"""Cuánto costaría un agente con Gemini 4 Neon, a partir de los tokens que se midieron con un modelo gratuito.

    python coste.py 1606 98 3     # tokens de entrada, de salida, y número de ejecuciones
"""
import sys

PRECIOS = {  # dólares por millón de tokens (catálogo de OpenRouter, 15/12/2026)
    "google/gemini-4-neon": (3.00, 15.00),
    "google/gemini-3.5-flash-lite": (0.30, 2.50),
    "google/gemma-4-31b-it:free": (0.0, 0.0),
}


def coste(modelo: str, entrada: int, salida: int) -> float:
    pe, ps = PRECIOS[modelo]
    return entrada * pe / 1e6 + salida * ps / 1e6


if __name__ == "__main__":
    entrada, salida, n = (int(x) for x in (sys.argv[1:4] if len(sys.argv) > 3 else (1606, 98, 1)))
    for m in PRECIOS:
        print(f"{m:32s} ${coste(m, entrada, salida) * n:9.5f}  ({n} × {entrada} de entrada y {salida} de salida)")
