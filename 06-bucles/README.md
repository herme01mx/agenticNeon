# Módulo 6 — Ingeniería de bucles (3 h)

> "Loops work well for bounded, repetitive, verifiable tasks." — GEMINI.md, sección 6

Un agente que reintenta hasta hacerlo bien es útil, y es la forma más rápida de gastar dinero sin obtener nada. Este módulo trata de los bucles **acotados**: el modelo propone, algo **externo** comprueba con criterios medibles, y el bucle termina cuando se cumplen los criterios o cuando se agota el presupuesto. Si se agota, el caso pasa a una persona.

## 1. Plan → Act → Observe → Check → Improve

```
Plan → Act → Observe → Check → Improve
                 ▲               │
                 └───────────────┘
```

El documento enumera siete cosas que todo bucle necesita. Esta tabla dice dónde está cada una en [`neon/bucle.py`](../herramientas/neon/bucle.py):

| Necesita | En `run_loop` |
|---|---|
| `max_iterations` | `Presupuesto.max_iteraciones` (5) |
| `max_duration` | `Presupuesto.max_segundos` |
| `max_tokens` o `max_cost` | `Presupuesto.max_coste`, sumando `Propuesta.coste` |
| una condición de éxito medible | `Puntuacion.passed`, que la calcula el **evaluador**, no el agente |
| una lista de acciones permitidas | `Presupuesto.acciones_permitidas`; se comprueba antes de ejecutar |
| parar ante el fallo repetido | `Estado.record()` cuenta los fallos idénticos seguidos; con 2, se corta |
| escalar a una persona al agotar el presupuesto | `ResultadoBucle("escalado", motivo)` |

`run_loop` es una traducción casi literal del pseudocódigo del documento:

```python
for _ in range(budget.max_iteraciones):
    proposal = actuar(state)                                  # gemini_neon_4.act(state)
    if proposal.accion not in budget.acciones_permitidas:     # validate_action
        return ResultadoBucle("escalado", "accion_no_permitida", state)
    observation = execute(proposal)
    score = evaluator(tarea, observation)                     # evaluator.evaluate(task, observation)
    state.record(proposal, observation, score)
    if score.passed:                       return ResultadoBucle("exito", "aprobado", state)
    if state.coste >= budget.max_coste:    return ResultadoBucle("escalado", "max_coste", state)
    if time.monotonic() - t0 >= budget.max_segundos: return ResultadoBucle("escalado", "max_segundos", state)
    if state.repeated_failure_count >= budget.max_fallos_repetidos:
                                           return ResultadoBucle("escalado", "fallo_repetido", state)
return ResultadoBucle("escalado", "max_iteraciones", state)   # escalate_to_human(state)
```

Una diferencia con el pseudocódigo: allí, si se agota el coste, el bucle hace `break` y escala sin decir por qué. Aquí cada salida lleva su **motivo**. Cuando un caso llega a una persona, `motivo` le dice si el problema fue el dinero, el tiempo o un modelo que repetía el mismo error. Son tres arreglos distintos.

## 2. El redactor: un bucle de verdad

[`redactor.py`](proyecto-handson/soluciones/redactor.py) escribe el mensaje al cliente tras un reembolso. El evaluador es **código**, con los criterios de la skill `respuesta-al-cliente`:

```python
def evaluar(hechos, texto) -> Puntuacion:
    fallos = []
    for campo in ("pedido", "reembolso", "importe"):
        if hechos[campo] not in texto:
            fallos.append(f"falta el {campo} exacto: {hechos[campo]}")
    if not re.search(r"5\s*(a|-|y)\s*10\s*d[ií]as\s*h[aá]biles", texto, re.I):
        fallos.append("falta el plazo: 5 a 10 días hábiles")
    if len(texto.split()) > 90:
        fallos.append(...)
    for p in ("garantiz", "inmediat", "de inmediato", "seguro que"):
        if p in texto.lower():
            fallos.append(f"promete lo que no está confirmado: '{p}'")
```

La clave del bucle está en `actuar`. Cuando un intento falla, la siguiente petición le dice al modelo **exactamente qué criterio falló**, no "inténtalo de nuevo":

```python
mensajes += [{"role": "assistant", "content": ultimo["observacion"]},
             {"role": "user", "content": "Un revisor automático la rechazó por: "
                                         + "; ".join(ultimo["score"].fallos) + ". Reescríbela completa corrigiendo eso."}]
```

Resultado real con `llama3.2:3b`:

```
$ python redactor.py
intento 1: score=0.9 aprobado=False fallos=['falta el plazo: 5 a 10 días hábiles']
    'Estimado cliente,\n\nLe informamos que ha sido procesado su pedido P-1002 con el número de reembolso R-0002, correspondiente a un monto de $899.00 debido al motivo del paquete perdido. Estamos trabajando para resolver este problema lo antes posible.'
intento 2: score=0.9 aprobado=False fallos=['falta el plazo: 5 a 10 días hábiles']
    'Estimado cliente,\n\nLe informamos que ha sido procesado su pedido P-1002 con el número de reembolso R-0002, correspondiente a un monto de $899.00 debido al motivo del paquete perdido. En este momento, estamos trabajando para resolver este problema lo antes posi'
situacion=escalado motivo=fallo_repetido iteraciones=2
```

El bucle **no** consiguió el texto, y aun así hizo su trabajo. El modelo recibió el fallo concreto ("falta el plazo: 5 a 10 días hábiles"), lo ignoró y devolvió casi el mismo texto. Al segundo fallo idéntico, `fallo_repetido` cortó y escaló, con 2 peticiones en vez de 4. Un bucle sin esa regla habría gastado las 4 vueltas para llegar al mismo sitio.

Fíjate también en lo que el evaluador **no** marcó. "Ha sido procesado su pedido" y "Estamos trabajando para resolver este problema lo antes posible" son frases vagas, pero no incumplen ningún criterio escrito. Si te importan, conviértelas en criterio. Si no puedes, son trabajo de una rúbrica (módulo 10).

Repítelo con `MODELO=$MODELO_GRATIS`. Los modelos más grandes suelen corregir a la primera con este tipo de retroalimentación. Lo que no cambia es que el bucle termina siempre.

## 3. Los cuatro fallos de bucle

El documento nombra cuatro, y cada uno tiene su arreglo:

### Fallo 1. Bucle desbocado: sin regla de parada

> "Runaway loops: no stop rule, so tokens and money keep burning."

Un bucle `while not ok:` con un modelo que no consigue cumplir no termina nunca. Una cuenta rápida: una vuelta cada 10 s, con 6000 tokens de entrada y 300 de salida en Gemini 4 Neon, cuesta 0,0225 $ por vuelta. En 8 horas son **65 $**, y eso suponiendo que el contexto no crece; en un bucle, crece. **Arreglo**: el presupuesto, con tres topes independientes (vueltas, tiempo y coste). Lo comprueba `test_fallo_1_desbocado_lo_para_el_presupuesto` en [`test_06.py`](proyecto-handson/soluciones/test_06.py).

### Fallo 2. Autonomía sin verificar: el agente se pone la nota

> "Unverified autonomy: the agent grades its own work in a polluted context."

[`autoevaluacion.py`](proyecto-handson/soluciones/autoevaluacion.py) le pide al modelo una respuesta con los criterios, y después le pregunta, **en la misma conversación**, si cumple. A la vez, el evaluador de código la comprueba. Resultado real:

```
$ python autoevaluacion.py
respuesta: 'Estimado cliente,\n\nLe informamos que ha sido atendido su pedido P-1002 con el número de reembolso R-0002. El monto a reembolsar es de $899.00.\n\nEl proceso de reembolso se está llevando a cabo y se le notificará una vez finalizado. Este proceso puede tardar entre 5 a 10 días hábiles. Le agradecemos s'
el propio modelo dice que cumple: 'NO'
el evaluador de código: aprobado=True fallos=[]
```

En esta ejecución, el modelo se equivocó **al revés** de lo que suele contarse: dijo que su texto no cumplía, y sí cumplía (tiene P-1002, R-0002, 899.00 y el plazo, y no promete nada). La lección es la misma en las dos direcciones: **la autoevaluación no es una medida**. Si el agente dice "sí" sin motivo, el bucle termina con un resultado malo. Si dice "no" sin motivo, el bucle sigue gastando con un resultado bueno.

El documento habla de un contexto "contaminado": quien acaba de escribir el texto no es buen juez de él, porque se juzga con su propio razonamiento a la vista. **Arreglo**: un evaluador independiente. Si los criterios son comprobables, código. Si no lo son, otro modelo en un contexto nuevo, como el revisor del módulo 3, sin la conversación del agente.

### Fallo 3. Objetivos que no se pueden comprobar

> "Uncheckable goals: 'make it better' has no measurable completion condition."

"Hazlo mejor" no tiene una condición de parada. `test_fallo_3_un_objetivo_sin_criterio_no_termina_nunca` lo muestra: con un evaluador que siempre responde "podría estar mejor", **ni siquiera la respuesta buena** sale aprobada, y el bucle solo termina por el presupuesto. **Arreglo**: convertir el objetivo en criterios que se puedan comprobar uno a uno (ejercicio 1). Si no sabes escribir el evaluador, todavía no sabes qué le estás pidiendo al modelo.

### Fallo 4. Complejidad excesiva: un bucle para un artefacto grande

> "Excessive complexity: one loop tries to produce a large, multi-part artifact."

[`complejidad.py`](proyecto-handson/soluciones/complejidad.py) lo calcula sin modelo. Supón que cada parte sale bien a la primera con probabilidad 0,7 y que el artefacto tiene 3 partes:

```
probabilidad de que las 3 partes salgan bien en un intento: 0.343
un bucle con 3 intentos para todo:      aprueba el 72%, coste: hasta 9 redacciones
un grafo con un bucle de 3 por parte:   aprueba el 92%, coste esperado: 4.2 redacciones
```

Con un solo bucle, cada intento rehace las tres partes, y solo aprueba si **las tres** salen bien a la vez. Con un bucle por parte, una parte aprobada queda hecha. Se aprueba más y se gasta menos. **Arreglo**: "moving complex work into a graph with smaller loops inside individual nodes" (ejercicio 2).

## 4. Cuándo no usar un bucle

- **Cuando no hay un criterio que se pueda comprobar.** Sin él, el bucle es una ruleta.
- **Cuando el fallo es de información, no de redacción.** Si falta un dato, reintentar no lo hace aparecer: hay que pedirlo (`needs_input`).
- **Cuando la acción tiene efectos.** Un bucle propone: borradores, código, consultas. No reembolsa. Por eso `acciones_permitidas` es `{"proponer"}` por defecto.

## Resumen

- Todo bucle lleva presupuesto (vueltas, tiempo y coste), una condición de éxito medible, una lista de acciones permitidas, parada por fallo repetido y escalado a una persona.
- El evaluador es externo: código si se puede, y si no, otro modelo en un contexto nuevo.
- La retroalimentación es el criterio concreto que falló.
- El trabajo grande se divide en un grafo de bucles pequeños.

**Siguiente:** [Módulo 7 — Equipos de agentes y traspasos](../07-equipos/README.md).

Ejercicios: [ejercicios.md](ejercicios.md) · Práctica: [proyecto-handson](proyecto-handson/README.md)
