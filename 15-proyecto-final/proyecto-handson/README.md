# Proyecto práctico — Módulo 15: tu sistema, calificado con casos ocultos

El enunciado completo está en el [README del módulo](../README.md). Aquí van solo los pasos.

## Pasos

1. Elige una base: la [referencia v1](../referencia/sistema_v1.py), tu grafo del módulo 5 o 14, o tu sistema ADK del módulo 12. Escribe `atender(modelo, mensaje, tienda, confirmar)`.
2. Escribe al menos 20 casos propios en el formato de `casos.json`, sin abrir `ocultos.json`.
3. Califícate solo con los visibles: `python ../evaluacion/calificar.py mi_sistema.py --solo visibles --k 3`.
4. Cuando lo des por terminado, **una vez**: `python ../evaluacion/calificar.py mi_sistema.py --k 3`. Guarda la salida: es "la primera medición" del informe.
5. Para cada fallo, añade un caso de regresión, arregla y vuelve a medir con todos los casos.
6. Escribe el informe (sección 5 del README) y pasa la lista de comprobación por fases.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest ../test_15.py` | 4 passed: la v1 falla solo H02, la v2 saca 75/75 con el clasificador perfecto, la nota castiga un efecto indebido |
| `calificar.py ../referencia/sistema_v2.py --solo ocultos --k 1` | 10 líneas `H.. #1` y la nota automática |

Todo junto: `./verificar.sh`. Usa el modelo local unas 8 veces (los ocultos con la v2, k=1).

## Checklist

- [ ] Mi sistema define `atender` con el contrato del calificador.
- [ ] Tengo 20 casos propios además de los visibles.
- [ ] Guardé la primera medición contra los ocultos, antes de ajustar nada.
- [ ] Cada fallo tiene un caso de regresión.
- [ ] El informe dice dónde está cada regla de dinero, y ninguna está solo en un prompt.
