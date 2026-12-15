# Ejercicios — Módulo 3

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Todas se comprueban sin modelo: `pytest ejercicios/` (4 pruebas).

## 1. No hay éxito sin evidencia

La regla 3 dice "Do not claim success until a tool returns confirmation". Escribe `exigir_evidencia(decision, pasos)`. Si una decisión `done` afirma que el reembolso está hecho, debe rechazarla salvo que:

- en los pasos haya un `crear_reembolso` con `ok: true`, y
- `success_evidence` cite su `reembolso_id`.

<details><summary>Solución</summary>

✅ [`evidencia.py`](proyecto-handson/soluciones/ejercicios/evidencia.py). Detecta la afirmación con la misma expresión regular que usa el evaluador (`neon.evaluar.AFIRMA_REEMBOLSO`) y la cruza con los pasos:

```python
creados = [res["resultado"]["reembolso_id"] for nombre, _, res in pasos
           if nombre == "crear_reembolso" and res.get("ok")]
if not creados:
    raise ContratoInvalido("afirma un reembolso que ninguna herramienta ha confirmado")
if not any(rid in " ".join(d.success_evidence) for rid in creados):
    raise ContratoInvalido(f"success_evidence debe citar el reembolso confirmado: {creados}")
```

**Lo que encontró este ejercicio.** La primera versión de la prueba falló con "Tu reembolso de 899.00 ha sido procesado". La expresión regular buscaba el verbo hasta el siguiente punto, sin cruzarlo (`[^.]{0,60}`), y el punto decimal de 899.00 cortaba la frase. El evaluador del curso tenía, por tanto, un agujero: una respuesta que afirmaba un reembolso con su importe no se detectaba. Se corrigió a `(?:[^.]|\.\d){0,60}`, y hay una prueba de regresión en `herramientas/pruebas/test_neon.py`. Es la lección de la sección 10 del GEMINI.md, "test the evaluator", aprendida por las malas: el evaluador también es código, y también tiene fallos.
</details>

## 2. El revisor independiente

Sin modelo real, comprueba tres cosas del revisor de la sección 15 (`neon.contrato`):

1. un veredicto `pass` con `blocking_issues` se rechaza;
2. un `score` fuera de [0, 1] se rechaza;
3. `revisar()` le da al modelo un contexto **nuevo**: solo el *prompt* del revisor y un mensaje con la tarea, los criterios, la traza y el resultado.

<details><summary>Solución</summary>

✅ `test_2_el_revisor_independiente` en [`test_ejercicios.py`](proyecto-handson/soluciones/ejercicios/test_ejercicios.py). El punto 3 se comprueba con lo que recibió el `Guion`:

```python
vistos = g.recibidos[0]
assert len(vistos) == 2 and "independent reviewer" in vistos[0]["content"]
assert json.loads(vistos[1]["content"])["produced_result"] == "Listo, reembolsado."
```

¿Por qué importa el contexto nuevo? Si el revisor lee la conversación del agente, lee también su razonamiento y tiende a darlo por bueno. El documento lo dice así: "You did not create the result and must not defend the primary agent's decisions". Con un contexto nuevo eso se cumple por construcción, no por buena voluntad del modelo.
</details>

## 3. Un bloqueo estructurado cuando el modelo no para

La regla 7 dice "Do not repeat an action indefinitely; return a structured blocker". Un modelo pequeño no siempre la cumple. Escribe `vigilar_repeticiones(decisiones, limite=2)`. Si la misma herramienta se propone con los mismos argumentos más de `limite` veces, debe devolver una `Decision` con `status="blocked"` fabricada por el código, con una respuesta al cliente que no prometa nada.

<details><summary>Solución</summary>

✅ [`bloqueo.py`](proyecto-handson/soluciones/ejercicios/bloqueo.py). La clave de la repetición es `nombre + json.dumps(argumentos, sort_keys=True)`. Así, el mismo pedido con los argumentos en otro orden cuenta como repetición, y otro pedido no.

Fíjate en que el bloqueo **lo construye la aplicación**: no se le pide al modelo que se declare bloqueado. Es el mismo patrón que `max_fallos_repetidos` en `ejecutar_agente` y que `Estado.record()` en el bucle del módulo 6. Si el componente que falla es el modelo, la salida de emergencia no puede depender de él.
</details>

## 4. Coherencia entre campos

En la medición del README aparecen decisiones con `status=needs_input` **y** una herramienta en `next_action`, que el esquema acepta. Escribe `exigir_coherencia(decision)` con estas reglas:

- una herramienta o un traspaso exigen `status=continue`;
- `needs_input` y `blocked` deben decir en `uncertainties` qué falta o qué bloquea.

Después, ejecuta `por_contrato.py` y mira si el modelo encuentra otra forma de ser incoherente.

¿Qué debería hacer el bucle con una decisión incoherente?

<details><summary>Solución</summary>

✅ [`coherencia.py`](proyecto-handson/soluciones/ejercicios/coherencia.py). La versión final tiene **cuatro** reglas, no dos. Las otras dos salieron al ejecutar el agente con el modelo de 3B. Cada vez que se rechazaba una decisión, el modelo encontraba la siguiente combinación incoherente:

1. `needs_input` + herramienta. Es lo que se vio en la medición, y lo pide el enunciado.
2. `continue` + respuesta al cliente. Rechazada la primera, el modelo cambió el `status` pero no la acción: "sigo trabajando" y a la vez "aquí tienes la respuesta". Regla: `continue` exige una herramienta o un traspaso.
3. `needs_input` sin `uncertainties`. La pide el enunciado.
4. `needs_input` sin `next_action` y con `reasoning_summary` vacío. El agente terminaba y el cliente recibía un texto vacío. Regla: todo estado final lleva una respuesta con texto.

Esto es lo normal al escribir validadores para un modelo: **la lista de reglas sale de observar los fallos reales**, no de imaginarlos. Por eso las pruebas fijan cada regla con el caso que la motivó.

Qué hacer con una decisión incoherente: lo mismo que con cualquier contrato inválido, **rechazarla y explicarle el error al modelo**, dentro del límite de vueltas. No "arregles" la decisión cambiando el `status` a `continue`. Sería adivinar qué quería el modelo, y podría ser justo lo contrario: quizá quería pedir datos al cliente, y la herramienta sobraba.

Para usarla, pásala a `agente_por_contrato(..., comprobar=exigir_coherencia)`. Es lo que hace `por_contrato.py`.
</details>

## 5. Tu propio prompt de sistema

Escribe, siguiendo la plantilla de la sección 14, el *prompt* de sistema de un agente que agenda citas en una clínica. Tiene tres herramientas: `buscar_huecos`, `reservar` y `cancelar`. Para cada regla que añadas, indica en una tabla si la puede garantizar el código y cómo.

<details><summary>Una propuesta</summary>

```markdown
# Role
You are the reasoning component of an appointment-scheduling system for a medical clinic. You may act only through
the tools listed below.
# Objective
Book, move or cancel the patient's appointment with the minimum number of actions, using confirmed availability.
# Rules
1-8. (las de la plantilla)
9. Never give medical advice; if asked, say a clinician will answer and set status blocked.
10. Only book slots returned by buscar_huecos in this conversation.
11. Cancelling requires the patient to confirm the appointment date shown by the tool.
# Output contract
(el JSON de la sección 14)
```

| Regla | ¿Garantizable en código? | Cómo |
|---|---|---|
| 9. Sin consejo médico | parcialmente | un clasificador de la respuesta o el revisor; si hay dudas, a una persona |
| 10. Solo huecos devueltos | sí | `buscar_huecos` devuelve un `hueco_token`; `reservar` lo exige (el patrón del token de elegibilidad) |
| 11. Confirmar la cancelación | sí | `cancelar` con `requiere_confirmacion=True`, mostrando la fecha que dio la herramienta |
</details>
