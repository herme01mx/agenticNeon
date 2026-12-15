# Proyecto práctico — Módulo 0: el laboratorio y la regla práctica

Objetivo: dejar el laboratorio listo, hacer tus primeras llamadas a un modelo y comprobar, midiendo, por qué lo exacto no se le pide al modelo.

## Pasos

1. `herramientas/preparar_lab.sh` y `source herramientas/entorno.sh`.
2. `python -m pytest herramientas/pruebas`: la biblioteca y la tienda funcionan sin red.
3. En `soluciones/`: `python hola.py`, `python semilla.py` y `python exactitud.py`.
4. Lee [`regla_practica.py`](soluciones/regla_practica.py) y ejecútalo.
5. Haz los [ejercicios](../ejercicios.md).

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_00.py ejercicios/test_ejercicios.py` | 4 passed |
| `hola.py` | Una frase, con los tokens y los segundos |
| `semilla.py` | `misma semilla, misma respuesta: True` |
| `exactitud.py` | El modelo no coincide con el código (8963.94 frente a 8947.94) |
| `ejercicios/tokens_sistema.py` | El *prompt* de sistema cuesta unos 284 tokens por petición |
| `ejercicios/suma_con_herramienta_v2.py` | La herramienta devuelve 8947.94 |

Todo junto: `./verificar.sh` (unos 4 minutos en CPU).

## Checklist

- [ ] El laboratorio está listo y las 19 pruebas de la biblioteca pasan.
- [ ] Sé leer tokens de entrada, de salida y segundos de una llamada.
- [ ] Sé hacer repetible una prueba con un modelo real (semilla).
- [ ] Aplico la regla práctica: lo exacto a una función, lo irreversible con confirmación.
- [ ] Sé que un modelo de pago no se puede usar sin `NEON_PERMITIR_PAGO=1`.
