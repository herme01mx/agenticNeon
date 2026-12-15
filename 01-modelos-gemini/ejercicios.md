# Ejercicios — Módulo 1

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/).

## 1. El presupuesto de una evaluación

Vas a evaluar el agente de soporte con los 10 casos, repitiendo 3 veces cada uno, en cada cambio de *prompt*. Calcula cuánto cuesta una ronda con Gemini 4 Neon y con Gemini 3.5 Flash Lite, si cada caso gasta 6000 tokens de entrada y 600 de salida. ¿Cuántas rondas al mes caben en 20 $?

<details><summary>Solución</summary>

`python coste.py 6000 600 30`:

- Gemini 4 Neon: 30 × (6000 × 3 + 600 × 15) / 10⁶ = **0,81 $** por ronda, unas 24 rondas con 20 $.
- Flash Lite: 30 × (6000 × 0,3 + 600 × 2,5) / 10⁶ = **0,099 $** por ronda, unas 200 rondas.

La pregunta de verdad es otra: ¿aciertan igual? Eso solo lo dice una evaluación ([módulo 10](../10-evaluacion/README.md)). Una práctica habitual es evaluar con el modelo barato mientras se itera y confirmar con el caro antes de publicar.
</details>

## 2. Tu clave de Gemini, bien guardada

Crea una clave en [Google AI Studio](https://aistudio.google.com) y guárdala para que el curso la use sin que aparezca en ningún fichero del curso ni en el historial. Comprueba los permisos.

<details><summary>Solución</summary>

```bash
umask 077
read -rs -p "Clave de Gemini: " K && printf 'GEMINI_API_KEY=%s\n' "$K" > ~/.config/gemini.env; unset K; echo
stat -c '%a %n' ~/.config/gemini.env     # 600 /home/.../.config/gemini.env
source herramientas/entorno.sh && [ -n "$GEMINI_API_KEY" ] && echo cargada
```

`read -s` no muestra la clave ni la deja en el historial. Antes de ejecutar `gemini_directo.py` con `NEON_PERMITIR_PAGO=1`, revisa en la consola de Google Cloud si el proyecto tiene facturación activa, y pon un presupuesto con alerta.

**No verificado en el laboratorio** (no hay clave de Gemini).
</details>

## 3. Dos herramientas a la vez, en formato Gemini

El modelo pide `ver_pago` y `estado_envio` en la misma vuelta (llamadas paralelas). Escribe una prueba que compruebe que `a_gemini()` pone las dos respuestas en **un solo** turno de usuario, en orden y con el nombre correcto.

<details><summary>Solución</summary>

✅ [`test_paralelas_gemini.py`](proyecto-handson/soluciones/ejercicios/test_paralelas_gemini.py). Los mensajes de Chat Completions son `user, assistant(2 tool_calls), tool, tool`, y en Gemini quedan como `user, model(2 function_call), user(2 function_response)`. Si mandaras dos turnos de usuario seguidos, cada uno con una respuesta, la API de Gemini podría rechazar la conversación, o emparejar mal las respuestas.
</details>

## 4. ¿Qué modelo para cada papel?

Un sistema de soporte tiene un enrutador (clasifica la petición en 5 categorías), un especialista de facturación (decide reembolsos con herramientas) y un redactor (escribe la respuesta final). Elige un modelo para cada uno y justifícalo con el catálogo.

<details><summary>Una propuesta</summary>

- **Enrutador**: primero, código. Si la categoría ya está en un dato estructurado, no hace falta modelo (sección 5 del GEMINI.md). Si hay que entender texto libre, uno barato y rápido (Flash Lite), validando la ruta contra la lista permitida.
- **Facturación**: el mejor razonador que puedas pagar (Gemini 4 Neon). Es el que decide con herramientas y consecuencias. Las reglas exactas siguen en el código, así que el modelo solo elige el camino.
- **Redactor**: uno barato. El formato lo comprueba un evaluador de código en un bucle acotado ([módulo 6](../06-bucles/README.md)).

Mídelo antes de decidir: el [módulo 10](../10-evaluacion/README.md) da las herramientas.
</details>
