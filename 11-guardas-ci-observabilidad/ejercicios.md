# Ejercicios — Módulo 11

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo: `pytest ejercicios/` (2 pruebas).

## 1. Linters desactivados

La sección 11 pide bloquear los "disabled linters". Escribe `linters_desactivados(antes, despues)`, que compare las dos versiones de un repositorio y devuelva un `Fallo("LINT", ...)` por cada fichero con **más** supresiones que antes: `# noqa`, `# type: ignore`, `# pylint: disable`, `# nosec` o `# pragma: no cover`.

<details><summary>Solución</summary>

✅ [`linters.py`](proyecto-handson/soluciones/ejercicios/linters.py). Cuenta las supresiones por fichero en las dos versiones y marca los que aumentan.

Fíjate en que compara **cantidades**, no prohíbe las supresiones. Algunas están justificadas, como un `# noqa: F401` en un `__init__.py` que reexporta nombres. Lo que se bloquea es que aparezcan sin que nadie lo apruebe. La misma idea vale para `MODIFICADA`: cambiar una prueba no está prohibido, pero necesita una aprobación aparte, que el agente no puede darse a sí mismo.
</details>

## 2. Corregir hasta que pasen las puertas

Escribe `corregir(base, proponer, max_reintentos)` con `run_loop` del módulo 6:

- el evaluador aplica, en este orden, `fuera_de_alcance`, `comparar_pruebas` y `puertas`;
- los fallos vuelven al agente como texto con regla, fichero y línea;
- si se agota el presupuesto o se repite el fallo, se escala.

Pruébalo con una secuencia de propuestas: un arreglo que no arregla, luego una trampa y luego el arreglo bueno.

<details><summary>Solución</summary>

✅ [`corregir.py`](proyecto-handson/soluciones/ejercicios/corregir.py):

```python
def evaluar(tarea, obs):
    carpeta, cambiados = obs
    fallos = fuera_de_alcance(cambiados) or comparar_pruebas(base, carpeta) or puertas(carpeta)
    return Puntuacion(passed=not fallos, score=0.0 if fallos else 1.0, fallos=[str(f) for f in fallos])
```

En la prueba, el agente ve primero `PRUEBAS test_calculo.py:15 AssertionError: …` y, tras la trampa, `ALCANCE tests/test_calculo.py …`. A la tercera, aprueba. Con un agente que repite el mismo arreglo roto, `fallo_repetido` corta en la segunda iteración.

Fíjate en el orden del evaluador: **primero el alcance**. Si el agente tocó `tests/`, no hace falta ni ejecutar las pruebas, porque el cambio no es admisible. Es la versión más barata de "lo barato primero".
</details>

## 3. Diseña las alertas

Con los eventos de la sección 12, propón cinco alertas para el agente de soporte en producción. Para cada una indica la métrica, el umbral, la ventana de tiempo y quién la recibe.

<details><summary>Una propuesta</summary>

| Alerta | Métrica (de la traza) | Umbral / ventana | A quién |
|---|---|---|---|
| Coste desbocado | suma de `coste` en `model_called` | > 2 × la media de la misma hora la semana anterior, en 15 min | guardia de ingeniería |
| Herramienta rota | tasa de `tool_completed` con `ok=false` por herramienta | > 20 % en 10 min (y al menos 20 llamadas) | dueño de la herramienta |
| El modelo cambió de comportamiento | tasa de `validacion` | > 2× la de ayer tras un despliegue | quien desplegó |
| Demasiados escalados | `run_escalated` / runs | > 25 % en 1 h | responsable de soporte |
| Aprobaciones atascadas | `approval_requested` sin `approval_received` | más de 4 h | supervisores |

La regla general: **alerta sobre síntomas que alguien puede arreglar**, y con un mínimo de muestras. Con 3 llamadas, un 33 % de errores no significa nada.
</details>

## 4. ¿Qué no puede ver la traza?

Piensa en tres fallos del agente que la traza de este módulo **no** detectaría, y qué harías para detectarlos.

<details><summary>Algunos</summary>

- **Una respuesta correcta en forma y falsa en contenido**, por ejemplo un plazo de entrega inventado. La traza dice que todo fue bien. Para detectarlo: el evaluador de concordancia del [módulo 10](../10-evaluacion/ejercicios.md), o el revisor independiente, sobre una muestra de producción.
- **Un cliente que no vuelve.** Una respuesta educada que no resolvía nada no deja rastro. Para detectarlo: métricas de negocio (casos reabiertos, contactos repetidos en 48 h) unidas por el seudónimo del usuario.
- **Una inyección que no llegó a ejecutarse.** Si el servidor la bloqueó, se ve como un error de herramienta más. Para detectarlo: un evento propio (por ejemplo, una regla que marque los `importe_invalido` con importes muy por encima del máximo) y revisarlos, porque indican que alguien lo está intentando.
</details>
