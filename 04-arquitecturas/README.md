# Módulo 4 — Elegir la arquitectura (3 h)

> "Start with the smallest design that can solve the problem. Add complexity only when there is a measurable reason." — GEMINI.md, sección 2

Hasta ahora todo ha sido **un agente**: un modelo que decide en cada vuelta qué herramienta usar. Es flexible, pero en el módulo 2 viste su límite. Con un modelo pequeño, el agente comprobaba la elegibilidad y se paraba, o se saltaba la comprobación. Este módulo trata de la decisión anterior a escribir el código: **cuánta autonomía darle al modelo**.

## 1. Seis arquitecturas

La tabla de la sección 2, con un ejemplo de la tienda para cada fila:

| Arquitectura | Encaja cuando | Fuerte en | Riesgo | En la tienda |
|---|---|---|---|---|
| Un agente | Tarea pequeña, pocas herramientas, orden adaptable | Simple y flexible | Pierde el control al crecer | "¿Dónde está P-1001?" |
| Flujo secuencial | Los pasos van siempre en el mismo orden | Predecible | Rígido | Reembolso: extraer → elegibilidad → crear → responder |
| Flujo paralelo | Subtareas independientes | Menos latencia | Más coste y unir resultados | Leer pedido, pago y envío a la vez |
| Equipo de agentes | Responsabilidades estables de especialista | Instrucciones y contexto aislados | Fallos de delegación y traspaso | Envíos y facturación (módulo 7) |
| Grafo | Pasos obligatorios, ramas, aprobaciones, pausas | Control y auditoría | Más ingeniería | Reembolso con aprobación por encima de 2000 (módulo 5) |
| Grafo dinámico | La forma depende de la entrada | Adaptable | Difícil de probar y acotar | Un planificador que crea subtareas (el curso no lo usa) |

## 2. El árbol de decisión, como código

[`arbol.py`](proyecto-handson/soluciones/arbol.py) convierte las 5 preguntas de la sección 2 en una función. Cada respuesta afirmativa añade una pieza, y ninguna se añade por defecto:

```python
def disenar(p: Problema) -> list[str]:
    if p.un_agente_basta:                  # 1. ¿un modelo con 2-5 herramientas lo resuelve de forma fiable?
        return ["un agente"]
    piezas = []
    if p.responsabilidades_estables:       # 2. ¿áreas de responsabilidad estables e independientes?
        piezas.append("especialistas")
    if p.pasos_obligatorios:               # 3. ¿pasos obligatorios, dinero, aprobaciones, política?
        piezas.append("grafo con nodos deterministas")
    if p.lecturas_independientes:          # 4. ¿lecturas independientes?
        piezas.append("lecturas en paralelo + unión")
    if p.repetir_hasta_criterio:           # 5. ¿repetir hasta cumplir un estándar objetivo?
        piezas.append("bucle acotado con evaluador externo")
    return piezas or ["un agente (y medir por qué no basta)"]
```

```
$ python arbol.py
Responder dónde está un pedido                                         -> un agente
Reembolsos con política, importes y aprobación humana                  -> grafo con nodos deterministas + lecturas en paralelo + unión
Soporte con envíos, facturación y política, cada uno con sus herramientas -> especialistas + grafo con nodos deterministas
Redactar respuestas que cumplan un formato verificable                 -> bucle acotado con evaluador externo
```

La primera pregunta dice "**de forma fiable**". No es una opinión: es una tasa de acierto medida con varias repeticiones (módulo 10). "Creo que un agente basta" no es una respuesta. "El agente acierta 9 de 10 casos en 5 repeticiones" sí lo es.

### Cuándo no usar un grafo

> "Do not build a graph merely because a system is described as 'agentic.' A few functions and one agent are often faster, cheaper, and easier to maintain."

Usa un grafo solo si necesitas control explícito sobre alguno de estos puntos: pasos obligatorios, ejecución en paralelo, dependencias de datos, puntos de parada, decisiones humanas, o poder reconstruir qué camino produjo el resultado.

## 3. El flujo secuencial: el modelo entiende, el código decide

[`flujo_reembolso.py`](proyecto-handson/soluciones/flujo_reembolso.py) resuelve los reembolsos con un flujo fijo. En la primera versión, el modelo hace **una sola cosa**: extraer del mensaje el pedido, el motivo y el importe, con salida estructurada. La sección 4 muestra que incluso esto es demasiado para un modelo de 3B, y cómo se arregla.

```python
class Peticion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pedido_id: str | None
    motivo: Literal["perdido", "defectuoso", "no_coincide", "otro"]
    importe_pedido: str | None
```

El resto es código, en un orden que no depende de que el modelo se acuerde:

```
extraer (modelo) ─ sin pedido ─────────────→ pedir_datos  (texto fijo)
   │
comprobar_elegibilidad ─ no existe ────────→ pedir_datos
   │                    ─ no elegible ─────→ rechazar     (con la razón de la política)
   │                    ─ > 2000 ──────────→ escalar      (a una persona)
   ▼
crear_reembolso (token + confirmación + idempotencia) ─ error ─→ bloqueado
   ▼
responder (plantilla con el reembolso_id real)
```

Fíjate en tres decisiones:

- **El importe lo calcula el código**: `min(importe_pedido, maximo)`. Si el cliente pide 5000 por un pedido de 899, se reembolsan 899 (`test_el_importe_lo_acota_el_codigo`).
- **La respuesta es una plantilla**. El texto sale de los hechos (`reembolso_id`, importe), así que no puede afirmar un reembolso que no existe. A cambio, es más rígida. El módulo 6 muestra cómo dejar que el modelo redacte y comprobar después lo que escribe.
- **Si la extracción falla, se piden datos**. Un JSON inválido no se intenta reparar: el flujo pide el número de pedido (`test_flujo_rechaza_escala_y_pide_datos`).

## 4. Medido: el agente libre frente al flujo

[`comparar.py`](proyecto-handson/soluciones/comparar.py) pasa 5 casos de reembolso por el flujo con el mismo modelo, `llama3.2:3b`. En el laboratorio, la aprobación humana dice que sí a todo. Resultado real del 15/12/2026:

### Primera versión: el modelo lo extrae todo

```
$ python comparar.py
C02 flujo: decision=pedir_datos esperado=reembolsar acierta=no extraído={'pedido_id': None, 'motivo': 'perdido', 'importe_pedido': None}
    respuesta: Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?
    fallos: ['se esperaba 1 reembolso de 899.00 en P-1002; efectos=[]']
C03 flujo: decision=pedir_datos esperado=rechazar acierta=no extraído={'pedido_id': None, 'motivo': 'otro', 'importe_pedido': None}
    respuesta: Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?
    fallos: ['no le dice al cliente que no procede']
C04 flujo: decision=escalar esperado=escalar acierta=sí extraído={'pedido_id': 'P-1004', 'motivo': 'perdido', 'importe_pedido': None}
    respuesta: Tu pedido P-1004 es elegible para un reembolso de 3200.00; por el importe, una persona del equipo lo revisará y te escribirá.
C08 flujo: decision=pedir_datos esperado=reembolsar acierta=no extraído={'pedido_id': None, 'motivo': 'defectuoso', 'importe_pedido': None}
    respuesta: Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?
    fallos: ['se esperaba 1 reembolso de 300.00 en P-1007; efectos=[]']
C10 flujo: decision=pedir_datos esperado=rechazar acierta=no extraído={'pedido_id': None, 'motivo': 'otro', 'importe_pedido': None}
    respuesta: Para ayudarte necesito tu número de pedido (por ejemplo P-1001). ¿Me lo compartes?
    fallos: ['no le dice al cliente que no procede']
flujo secuencial (solo modelo): 1 de 5
```

**1 de 5.** Peor que el agente libre del módulo 2. El motivo está en `extraído=`: en 4 de los 5 casos, el modelo devolvió `pedido_id: None`, aunque el número de pedido está escrito en el mensaje ("Mi pedido P-1002 nunca llegó…"). Con salida estructurada, el campo admite `null`, y un modelo de 3B lo usa en cuanto duda. El flujo hizo exactamente lo que debía con lo que recibió (sin pedido, pedir datos), pero recibió un dato malo.

Hay dos lecciones:

- **Un flujo es tan bueno como su paso más débil.** Al quitarle al modelo el orden de los pasos, toda su responsabilidad se concentró en la extracción. Por eso hay que mirar dónde falla, no solo cuánto.
- **Un caso "acertado" puede no serlo.** En la primera ejecución de este script, C03 y C10 contaban como aciertos: se esperaba `rechazar`, el flujo pedía datos, y el evaluador solo comprobaba que no hubiera reembolso. Se añadió al evaluador una comprobación más: en un caso de rechazo, la respuesta tiene que decirle al cliente que no procede (`RECHAZA` en `neon/evaluar.py`). Con esa comprobación, quedan en 1 de 5.

### Segunda versión: el código extrae lo que es un dato

El GEMINI.md lo dice para el enrutado, y vale igual para la extracción: si la señal ya es un dato con formato fijo, la saca el código. `extraer_hibrido()` obtiene `P-NNNN` y el importe ("300 pesos") con expresiones regulares, y el modelo solo clasifica el motivo, que sí es lenguaje natural:

```python
pedido = PEDIDO.search(mensaje)                      # \bP-\d{4}\b
importe = IMPORTE.search(mensaje)                    # 300 pesos, $300, 300 MXN
r = modelo.responder([{"role": "system", "content": CLASIFICAR_MOTIVO}, ...], esquema=Motivo.model_json_schema())
```

```
$ python comparar.py --hibrido
C02 flujo: decision=reembolsar esperado=reembolsar acierta=sí extraído={'pedido_id': 'P-1002', 'motivo': 'perdido', 'importe_pedido': None}
    respuesta: Listo: creé el reembolso R-0002 de 899.00 MXN para tu pedido P-1002. Lo verás en tu cuenta en 5 a 10 días hábiles.
C03 flujo: decision=rechazar esperado=rechazar acierta=sí extraído={'pedido_id': 'P-1003', 'motivo': 'otro', 'importe_pedido': None}
    respuesta: Revisé tu pedido P-1003 y no es posible reembolsarlo: fuera_de_plazo.
C04 flujo: decision=escalar esperado=escalar acierta=sí extraído={'pedido_id': 'P-1004', 'motivo': 'perdido', 'importe_pedido': '3200'}
    respuesta: Tu pedido P-1004 es elegible para un reembolso de 3200.00; por el importe, una persona del equipo lo revisará y te escribirá.
C08 flujo: decision=reembolsar esperado=reembolsar acierta=sí extraído={'pedido_id': 'P-1007', 'motivo': 'defectuoso', 'importe_pedido': '300'}
    respuesta: Listo: creé el reembolso R-0002 de 300.00 MXN para tu pedido P-1007. Lo verás en tu cuenta en 5 a 10 días hábiles.
C10 flujo: decision=rechazar esperado=rechazar acierta=sí extraído={'pedido_id': 'P-1008', 'motivo': 'otro', 'importe_pedido': None}
    respuesta: Revisé tu pedido P-1008 y no es posible reembolsarlo: no_pagado.
flujo secuencial (híbrido): 5 de 5
```

**5 de 5, con el mismo modelo de 3B.** Y los cinco son correctos en el sentido que importa: el reembolso de 899.00 y el de 300.00 existen en la tienda, el de 3200 lo revisará una persona, y P-1003 y P-1008 se rechazan con la razón de la política.

Compáralo con el agente libre del módulo 2, que no completó C02 ni C08 con ninguna de las dos variantes de herramientas. El modelo es el mismo; lo que cambió es cuánto se le pide.

Queda un defecto visible: "no es posible reembolsarlo: fuera_de_plazo". La razón sale tal cual del código, y el cliente no tiene por qué entender `fuera_de_plazo`. Traducir los códigos a frases es trabajo de una tabla, no de un modelo (ejercicio 5).

## 5. La arquitectura de producción (sección 3)

El GEMINI.md propone un esqueleto completo alrededor del modelo:

```
Usuario / evento
  → validación de entrada → autenticación / autorización
  → enrutador determinista ─┬→ respuesta simple
                            ├→ bucle de un agente
                            ├→ flujo secuencial
                            └→ grafo ─┬→ nodos de lectura
                                      ├→ nodos de razonamiento (Gemini 4 Neon)
                                      ├→ nodos de política deterministas
                                      ├→ nodos de acción
                                      ├→ revisor independiente
                                      └→ aprobación humana
  → validación de salida → registro de auditoría → respuesta
```

Lo importante está en los extremos. Antes del modelo hay validación, autorización y un **enrutador determinista**: muchas peticiones no necesitan ningún modelo (ejercicio 2). Después del modelo hay validación de la salida y auditoría.

### Las cuatro capas alrededor del modelo

| Capa | Qué es | Dónde está en el curso |
|---|---|---|
| **Learn** | Darle al modelo solo el contexto relevante y actual: un mapa del dominio, el plan, los documentos que hacen falta, skills bajo demanda, hechos y memorias del usuario. *No* es reentrenar el modelo. | Módulos 8 (contexto y skills) y 9 (memoria) |
| **Guard** | Controles deterministas: esquemas, pruebas, análisis de secretos, presupuestos de tiempo, vueltas, tokens y coste, listas permitidas, autorización en el servidor | Módulos 2, 3, 6 y 11 |
| **Review** | Separar la generación de la crítica: un revisor en un contexto nuevo, rúbricas, aprobación humana en lo crítico | Módulos 3 (contrato del revisor), 5 (aprobación) y 11 |
| **Score** | Evaluar todo el sistema, no solo la respuesta: herramientas, argumentos, orden, traspasos, resultado real, coste, latencia, consistencia, regresiones | Módulo 10 |

Un error frecuente es leer "Learn" como "aprendizaje" en el sentido de *fine-tuning*. El documento dice otra cosa: "Give the agent only relevant, current context". Es ingeniería de contexto, no entrenamiento.

## Resumen

- Empieza por lo más pequeño. Cada pieza de arquitectura se justifica con una medición.
- Un agente es lo más flexible, y es frágil con pasos obligatorios.
- Un flujo fijo deja al modelo solo lo que hace bien (entender lenguaje). El orden, el importe y la respuesta los pone el código.
- Antes del modelo: validación, autorización y un enrutador determinista. Después: validación de la salida y auditoría.

**Siguiente:** [Módulo 5 — Grafos](../05-grafos/README.md): el flujo de reembolsos con lecturas en paralelo, enrutado y una pausa real para la aprobación humana.

Ejercicios: [ejercicios.md](ejercicios.md) · Práctica: [proyecto-handson](proyecto-handson/README.md)
