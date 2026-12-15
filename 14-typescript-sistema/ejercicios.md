# Ejercicios — Módulo 14

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo:

```bash
cd ts && node --import tsx --test ../14-typescript-sistema/proyecto-handson/soluciones/ejercicios/*.test.ts   # 4 pruebas
```

## 1. Un traspaso con reintento estructurado

Es el arreglo del módulo 7, en TypeScript. Escribe `pedirTraspaso(modelo, mensajes, de, taskId, reintentos = 1)`:

- Pide un `Traspaso` y lo valida con el esquema.
- Comprueba también que `from` y `task_id` son los que tocan.
- Si falla, se lo devuelve al modelo **una vez**, con el error exacto y el JSON Schema del traspaso en las opciones.
- Si vuelve a fallar, el coordinador recibe un traspaso `blocked` que construye **el código**.

<details><summary>Solución</summary>

✅ [`traspaso.ts`](proyecto-handson/soluciones/ejercicios/traspaso.ts). En el segundo intento se pasa `esquema: z.toJSONSchema(Traspaso)`. Con Ollama y OpenRouter, eso activa la salida estructurada, así que el reintento no es "inténtalo otra vez", sino "inténtalo otra vez con el formato forzado".

```ts
const bloqueado: Traspaso = { task_id: taskId, from: de, to: "coordinator", status: "blocked", facts: {}, evidence: [],
  uncertainties: [`traspaso inválido tras ${reintentos + 1} intentos: ${ultimo}`], requested_next_action: "human_review" };
```

Tres detalles que fija la prueba:

1. El primer intento malo es el que dio el modelo de 3B en el módulo 7: `{"name": "facturacion", "arguments": {}}`, con forma de llamada a herramienta. El error que vuelve al modelo menciona `task_id`, el primer campo que falta.
2. Un traspaso válido **de otro especialista** (`from: "facturacion"` cuando habla envíos) tampoco vale. El esquema no puede saber quién habla; el código sí.
3. El traspaso `blocked` no lleva hechos. Lo que el modelo escribió mal no se rescata a medias, porque un hecho sin validar es peor que ninguno.
</details>

## 2. Una decisión coherente, o ninguna

Es el agente por contrato del módulo 3, un paso. Escribe `decidir(modelo, mensajes, acciones, max = 3)`:

- Valida la decisión con `validarDecision` (esquema y lista de acciones) y con `coherencia`.
- Cada rechazo vuelve al modelo como `RECHAZADA: <motivo>`.
- Tras `max` rechazos, devuelve `decision: null` con la lista de motivos.

<details><summary>Solución</summary>

✅ [`decision_coherente.ts`](proyecto-handson/soluciones/ejercicios/decision_coherente.ts). La prueba reproduce el fallo más común del módulo 3: `status: "needs_input"` con una herramienta como acción. El primer rechazo dice exactamente qué regla se rompió:

```
RECHAZADA: status=needs_input con una acción tool 'ver_pedido': para actuar usa status=continue
```

y el modelo corrige a `continue`. La segunda prueba es un modelo que repite siempre `{"status": "done"}` sin respuesta. Tras 3 rechazos, `decision: null` y 3 motivos. Quien llama decide qué hacer: escalar, o responder con una plantilla. **Nunca** ejecutar la última decisión rechazada "porque es lo que hay".
</details>

## 3. Clasificar por código primero

El grafo llama al modelo en todos los casos con pedido. Escribe `clasificarPorCodigo(modelo, mensaje)`: reglas para la intención y el motivo en las frases claras, y el modelo solo cuando ninguna regla decide. Cuenta cuántas veces se llama al modelo en los 10 casos.

<details><summary>Solución</summary>

✅ [`clasificar_por_codigo.ts`](proyecto-handson/soluciones/ejercicios/clasificar_por_codigo.ts). Expresiones regulares sobre el **primer párrafo** sin tildes: "reembolsar", "devolver" o "cancelar" para la intención; "se perdió" o "nunca llegó" para `perdido`; "roto" o "defectuoso" para `defectuoso`; "ya no lo quiero" para `otro`. El resultado en los 10 casos:

| Decide el código | Llama al modelo |
|---|---|
| C01, C02, C03, C04, C06, C07, C08, C10 | C05 ("quiero un reembolso", sin motivo), C09 (sin pedido) |

De 10 llamadas se pasa a 2, con la misma calidad en las 8 que decide el código (la prueba lo compara con la clasificación correcta).

Dos avisos:

- **Las reglas se escribieron mirando estos 10 mensajes.** Antes de usarlas en serio, pruébalas con mensajes que no hayas visto. Es lo que hace el proyecto final con sus casos ocultos.
- **Una regla que decide mal es peor que el modelo**, porque se equivoca siempre igual y nadie la revisa. Si una frase es ambigua ("llegó, pero no es lo que pedí y además vino roto"), que no la decida una regla: que caiga al modelo.
</details>
