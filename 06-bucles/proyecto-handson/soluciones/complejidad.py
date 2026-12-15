"""Fallo 4, complejidad excesiva: un bucle que produce un artefacto de varias partes frente a un grafo con un bucle
pequeño por parte. Cálculo exacto (sin modelo), con la probabilidad de que cada parte salga bien a la primera."""
from itertools import product

p = 0.7          # probabilidad de que UNA parte cumpla sus criterios en un intento
partes, intentos = 3, 3
# Un solo bucle: cada intento rehace las 3 partes, y solo aprueba si las 3 cumplen a la vez
un_intento_todo = p ** partes
un_bucle = 1 - (1 - un_intento_todo) ** intentos
# Un grafo: cada parte tiene su propio bucle de hasta 3 intentos
por_parte = 1 - (1 - p) ** intentos
grafo = por_parte ** partes
print(f"probabilidad de que las {partes} partes salgan bien en un intento: {un_intento_todo:.3f}")
print(f"un bucle con {intentos} intentos para todo:      aprueba el {un_bucle:.0%}, coste: hasta {intentos * partes} redacciones")
print(f"un grafo con un bucle de {intentos} por parte:   aprueba el {grafo:.0%}, coste esperado: "
      f"{partes * sum((1 - p) ** k for k in range(intentos)):.1f} redacciones")
