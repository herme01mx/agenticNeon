# Proyecto práctico — Módulo 6: un bucle acotado con evaluador externo

Objetivo: escribir un bucle que mejora con retroalimentación concreta, se detiene por presupuesto o por fallo repetido, y escala a una persona; y ver los cuatro fallos de bucle en acción.

## Pasos

1. Lee [`neon/bucle.py`](../../herramientas/neon/bucle.py) al lado del pseudocódigo de la sección 6 del [GEMINI.md](../../GEMINI.md).
2. `pytest test_06.py ejercicios/`: el bucle con un modelo simulado. Éxito con retroalimentación, desbocado, fallo repetido, acción no permitida y objetivo sin criterio.
3. `python complejidad.py`: el fallo 4, con números. Cambia `p` a 0,5 y a 0,9.
4. `python redactor.py` (hasta 4 peticiones al modelo local): mira qué criterio falla en cada intento y si la retroalimentación lo arregla.
5. `python autoevaluacion.py` (2 peticiones): ¿coincide el modelo con el evaluador de código?
6. Prueba `MODELO=$MODELO_GRATIS python redactor.py` (gasta como mucho 4 peticiones de OpenRouter).

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_06.py ejercicios/` | 8 passed |
| `complejidad.py` | Bucle único: aprueba el 72 %; grafo: el 92 %, con 4,2 redacciones de media |
| `redactor.py` | Termina con `situacion=exito motivo=aprobado`, o con `escalado` y un motivo: nunca sin límite |
| `autoevaluacion.py` | Imprime lo que dice el modelo y lo que dice el código; anota si coinciden |

Todo junto: `./verificar.sh`. Usa el modelo local hasta 4 veces.

## Checklist

- [ ] Mis bucles tienen tope de vueltas, de tiempo y de coste, y cada salida tiene un motivo.
- [ ] La condición de éxito es medible y la calcula algo distinto del agente.
- [ ] La retroalimentación dice qué criterio falló.
- [ ] El mismo fallo dos veces seguidas corta el bucle.
- [ ] Al agotar el presupuesto, el caso pasa a una persona con el motivo.
- [ ] Divido el trabajo grande en partes con bucles pequeños.
- [ ] Pruebo el evaluador con textos buenos, no solo con malos.
