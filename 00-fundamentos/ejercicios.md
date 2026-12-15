# Ejercicios — Módulo 0

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/).

## 1. Lo que cuesta el *prompt* de sistema

El agente de soporte usa [`SISTEMA_SOPORTE`](../herramientas/tienda/prompts.py), ocho reglas adaptadas de la sección 14 del GEMINI.md. ¿Cuántos tokens añade a **cada** petición?

<details><summary>Solución</summary>

[`tokens_sistema.py`](proyecto-handson/soluciones/ejercicios/tokens_sistema.py) hace dos peticiones con `max_tokens=1`, una con el *prompt* de sistema y otra sin él, y resta los tokens de entrada. ✅

```
entrada sin sistema: 26 tokens; con sistema: 310 tokens; el prompt cuesta 284 por petición
un caso de 3 vueltas lo paga 3 veces: 852 tokens
```

El *prompt* de sistema se paga en cada vuelta del bucle. Por eso la sección 8 del GEMINI.md pide no meter un manual entero en él ([módulo 8](../08-contexto-y-skills/README.md)).
</details>

## 2. La suma, con una herramienta

El modelo suma mal. Dale una herramienta `sumar` y comprueba si el total llega exacto a la respuesta.

<details><summary>Solución</summary>

Hay dos versiones, las dos ejecutadas con `llama3.2:3b`. ✅

[`suma_con_herramienta.py`](proyecto-handson/soluciones/ejercicios/suma_con_herramienta.py) recibe `importes: list[str]` y lleva un *prompt* de sistema. El modelo **no pide la herramienta: escribe la llamada como texto**, y además mete la lista entera dentro de un solo string:

```
respuesta: {"name":"sumar","parameters":{"importes":["['899.00', '3352.40', '1499.00', ...]"]}}
modelo=ollama:llama3.2:3b motivo=fin vueltas=1 llamadas=0 ...
```

Para el bucle eso es una respuesta final: `llamadas=0`. Es un fallo frecuente en los modelos pequeños, y la razón por la que el curso mira `r.pasos` y no el texto.

[`suma_con_herramienta_v2.py`](proyecto-handson/soluciones/ejercicios/suma_con_herramienta_v2.py) recibe `importes: str` ("separados por comas") y no lleva *prompt* de sistema:

```
    [1] sumar({"importes": "899.00, 3352.40, 1499.00, 650.00, 780.00, 1200.00, 567.54"}) -> "8947.94"
respuesta: La suma de los importes es: $8.947,94
```

La herramienta acierta, pero **el modelo cambia el formato al redactar**: "8.947,94" en formato europeo, que en México se lee como ocho pesos. El número es el mismo y el mensaje engaña. En otra ejecución, con la misma semilla, respondió "8947.94": cada resultado de herramienta lleva un `traza_id` aleatorio, así que la entrada del modelo nunca es idéntica y la semilla no basta para repetir un agente. Son tres lecciones que vuelven en todo el curso:

1. Un argumento fácil de rellenar (un texto) funciona mejor con un modelo pequeño que una estructura (una lista). Lo verás en el [módulo 2](../02-herramientas/README.md).
2. Hay que comprobar que la respuesta final **concuerda** con lo que devolvió la herramienta (sección 10 del GEMINI.md, [módulo 10](../10-evaluacion/README.md)). La [*skill* `respuesta-al-cliente`](../herramientas/skills/respuesta-al-cliente/SKILL.md) fija el formato.
3. Una ejecución buena no demuestra nada: los casos se repiten y se mide la tasa de acierto.
</details>

## 3. Cinco trabajos más

Clasifica con `quien_lo_hace()` estos trabajos y escribe la prueba:

1. validar que un email tiene formato correcto;
2. resumir la queja de un cliente para un supervisor;
3. enviar el correo de confirmación al cliente;
4. mejorar una respuesta hasta que el revisor la apruebe;
5. cobrar, empaquetar y enviar, en ese orden.

<details><summary>Solución</summary>

[`test_ejercicios.py`](proyecto-handson/soluciones/ejercicios/test_ejercicios.py) ✅

- función;
- modelo;
- validación, confirmación y auditoría;
- bucle acotado;
- validación, confirmación y auditoría.

El 5 tiene trampa: es una secuencia obligatoria, pero cobrar es irreversible, así que gana la regla de lo irreversible. En un grafo ([módulo 5](../05-grafos/README.md)) serían las dos cosas: el orden lo fija el grafo y el cobro es un nodo con confirmación.
</details>

## 4. Tu propio sistema

Piensa en un proceso de tu trabajo que te gustaría automatizar con un agente. Escribe la lista de sus trabajos y clasifícalos con la regla práctica. ¿Cuántos son de verdad para el modelo?

<details><summary>Pista</summary>

Suele salir que el modelo hace muy poco: entender la petición, elegir entre opciones y redactar. Todo lo demás es código, flujo o confirmación. Eso no es un fracaso del agente, es un buen diseño.
</details>
