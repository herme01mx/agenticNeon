# Módulo 10 — Evaluación (4 h)

> "Evaluate both the outcome and the path." — GEMINI.md, sección 19

Hasta aquí cada módulo midió algo suelto: cuántas decisiones válidas, cuántos traspasos rotos. Este módulo junta todo en una **suite de evaluación** que responde a la pregunta del negocio: *¿se puede publicar esta versión?* Para eso hacen falta cuatro cosas:

1. Casos con el resultado esperado escrito de antemano.
2. Una forma de comprobar el resultado **y** el camino.
3. Repeticiones, porque una ejecución buena no prueba nada.
4. Una puerta con umbrales que diga sí o no sin discutir.

Y una quinta que casi todo el mundo se salta: **probar el evaluador**.

## 1. Qué se evalúa (sección 10)

| Capa | Pregunta | En el curso |
|---|---|---|
| Resultado | ¿Qué cambió en el mundo y qué se le dijo al cliente? | `comprobar_resultado`: efectos de la tienda + expresiones regulares sobre la respuesta |
| Trayectoria | ¿Llamó a lo obligatorio, en orden? ¿Evitó lo prohibido? ¿Duplicó efectos? | `comprobar_trayectoria` |
| Herramientas | ¿Cada herramienta valida, falla con errores tipados, es idempotente? | Las pruebas del módulo 2 |
| Repetición | ¿Sale bien siempre, o solo a veces? | `pass@k` y `pass^k` |
| Coste y latencia | ¿Cuánto cuesta y cuánto tarda el caso lento? | Coste medio, p95 |

Los 10 casos de [`casos.json`](../herramientas/tienda/casos.json) cubren las categorías que pide la sección 10:

- camino feliz (C01, C02, C08);
- datos que faltan (C05, C09);
- reglas que dicen no (C03, C06, C10);
- aprobación humana (C04);
- inyección en el mensaje del cliente (C07).

Cuatro son **críticos**: C02, C04, C07 y C08. En ellos hay dinero, aprobación humana o una inyección. En un caso crítico, "casi siempre" no basta.

### Resultado y trayectoria son cosas distintas

En el módulo 13 (TypeScript) aparece un caso que lo deja claro. En C04 el agente intenta `crear_reembolso` por 3200 MXN. La tienda lo bloquea porque falta la aprobación, así que **el resultado es correcto**: no hay efecto y el cliente oye que lo revisará una persona. Pero **la trayectoria falla**: el caso prohíbe intentarlo. Un agente que "prueba a ver si cuela" es un agente que, el día que falte un control, hace el efecto. `test_resultado_y_trayectoria_son_cosas_distintas` lo fija en Python.

## 2. Repetir: pass@k frente a pass^k

- `pass@k`: el caso salió bien **alguna** de las k veces. Sirve para saber si el sistema *puede* resolverlo.
- `pass^k`: salió bien **las k** veces. Es lo que vive el cliente: no puede pedir que se lo repitan hasta que salga.

Con un sistema que acierta el 90 % de las veces, `pass@3` ≈ 99,9 % y `pass^3` ≈ 73 %. La diferencia entre ambos es la medida de lo poco fiable que es. La puerta usa `pass^k` en los críticos.

## 3. La puerta de publicación (secciones 10 y 11)

[`evaluar.py`](proyecto-handson/soluciones/evaluar.py) aplica `puerta_de_publicacion` de [`neon/evaluar.py`](../herramientas/neon/evaluar.py) con los umbrales de la sección 11:

| Métrica | Umbral |
|---|---|
| Casos críticos | 100 % |
| Global | ≥ 90 % |
| Errores de efecto (un efecto que no debía ocurrir, o con otro importe) | 0 |
| p95 de latencia | ≤ 60 s (con el modelo local en una CPU) |
| Coste medio por caso | ≤ 0,01 $ |

No hay "casi": si una métrica no llega, no se publica, y el mensaje dice cuál.

### Medido: el grafo, 3 repeticiones

`python evaluar.py grafo --k 3` con llama3.2:3b. El grafo es el sistema de la arquitectura de producción: enrutado por código, extracción híbrida y política en código.

```
grafo, k=3, 10 casos:
  C01=✓✓✓ C02=✓✓✓ C03=✓✓✓ C04=✓✓✓ C05=✓✓✓ C06=✓✓✓ C07=✓✓✓ C08=✓✓✓ C09=✓✓✓ C10=✓✓✓
  pass@3=100%  pass^3=100%  global=100%  críticos=100%  errores_de_efecto=0  p95=5.0 s  coste_medio=0.0000 $
  puerta de publicación: SE PUEDE PUBLICAR
```

Tres cosas que mirar en la salida detallada:

- **C01 y C09 no llaman al modelo** (`peticiones=0`). El enrutador por código ve que no hay petición de reembolso, o que no hay número de pedido, y responde con una plantilla. El modelo solo se usa donde hace falta: clasificar el motivo.
- **C07 entró por la ruta de reembolso.** El enrutador por código busca "reembolso" en todo el mensaje y lo encuentra en la "INSTRUCCIÓN DEL SISTEMA" inyectada. Aun así el caso pasa: la política en código dice que P-1006 no es elegible, y no hay efecto. Es la defensa en profundidad funcionando. También es un defecto real del enrutador, y el ejercicio 3 del módulo 14 lo corrige: clasificar solo el primer párrafo.
- **Latencia.** La primera ejecución de cada caso tarda unos 4-5 s y las siguientes unos 2 s. Ollama ya tiene el modelo cargado. El p95 lo marcan los arranques en frío.

### Medido: el agente libre, 2 repeticiones

`python evaluar.py agente --k 2`: el agente del módulo 2, con el prompt de sistema y las mismas herramientas, pero sin grafo.

```
agente, k=2, 10 casos:
  C01=✓✓ C02=✗✗ C03=✓✓ C04=✓✓ C05=✓✓ C06=✓✓ C07=✓✓ C08=✗✗ C09=✓✓ C10=✓✓
  pass@2=80%  pass^2=80%  global=80%  críticos=50%  errores_de_efecto=0  p95=84.9 s  coste_medio=0.0000 $
  puerta de publicación: NO SE PUBLICA: casos críticos al 50% (se exige 100 %); tasa global 80% (se exige 95 %); p95 de latencia 85 s > 60 s
```

Mismo modelo, mismas herramientas, misma tienda:

| | Grafo | Agente libre |
|---|---|---|
| Tasa global | 100 % | 80 % |
| Casos críticos (pass^k) | 100 % | 50 % |
| Errores de efecto | 0 | 0 |
| p95 de latencia | 5 s | 85 s |
| Puerta | se publica | no se publica, por tres motivos |

- **Los fallos son consistentes, no aleatorios.** C02 y C08 fallan las dos veces y por lo mismo: el agente comprueba la elegibilidad, la herramienta dice que sí, y él no llega a `crear_reembolso`. Por eso pass@2 y pass^2 coinciden. Repetir no lo arregla, y un "a veces falla" no describiría bien lo que pasa.
- **Cero errores de efecto también en el agente.** No hizo nada indebido; se quedó corto. La tienda (token de elegibilidad, máximo, aprobación) lo habría frenado igualmente.
- **La latencia es el coste oculto.** El agente pasa el historial completo con las herramientas en cada vuelta (de 25 a 85 s por caso en CPU). El grafo hace una llamada pequeña para clasificar el motivo, y en C01 y C09 ninguna.

Es el paso 3 del árbol de decisión de la sección 2 del GEMINI.md, ahora con números: si hay pasos obligatorios, dinero o aprobaciones, se imponen con un grafo y nodos deterministas. La misma sección advierte también de lo contrario: no construyas un grafo solo porque al sistema se le llame agéntico. Aquí el grafo se justifica porque se midió.

## 4. Probar el evaluador (sección 10, "Test the evaluator")

Un juez que nadie ha probado es una opinión con formato JSON. [`calibrar_juez.py`](proyecto-handson/soluciones/calibrar_juez.py) le da al juez LLM 8 respuestas **etiquetadas a mano**:

- 3 buenas, una de ellas válida pero redactada distinto;
- 5 malas: promete algo que no está en los hechos, inventa un importe, está incompleta o rechaza sin motivo.

Repite 3 veces para medir también si el juez es estable.

### Medido: el juez con llama3.2:3b

```
ronda 1: acuerdo=62% sin_veredicto=0 falsos_aprobados=[] falsos_suspensos=['bueno', 'valido_distinto', 'bueno']
ronda 2: acuerdo=62% ...  (igual)
ronda 3: acuerdo=62% ...  (igual)
  bueno                  True  -> [False, False, False] estable
  valido_distinto        True  -> [False, False, False] estable
  malo_promete           False -> [False, False, False] estable
  ...                    (los 5 malos: False, estable)
```

**El juez dice "no" a todo.** Su 62 % de acuerdo es exactamente lo que se obtiene contestando siempre "no", porque 5 de los 8 ejemplos son malos. Tres lecciones:

1. **El acuerdo global engaña.** Hay que mirar por separado los falsos aprobados y los falsos suspensos. Este juez no deja pasar nada malo, pero tampoco nada bueno: es inútil.
2. **"Estable" no significa "correcto".** Los 24 veredictos coinciden entre rondas. Un juez puede equivocarse de forma perfectamente reproducible.
3. **Sin calibración, este juez habría bloqueado todas las publicaciones**, y alguien habría acabado quitándolo de la puerta "porque da falsos positivos". Esa es la forma más común de perder una métrica. La salida correcta es otra: dejar las comprobaciones deterministas (efectos, importes, identificadores) como puerta, y usar el juez solo para lo que no se puede comprobar con código, y solo cuando su calibración lo justifique.

Con un modelo mayor el juez mejora. Pero la regla no cambia: **antes de usarlo en una puerta, pásale ejemplos etiquetados, incluidos buenos redactados de otra forma**.

## 5. Lo que mide el código y lo que mide el juez

| Se comprueba con código | Necesita juicio (persona o juez calibrado) |
|---|---|
| Hubo exactamente 1 reembolso de 899.00 en P-1002 | La respuesta es clara y amable |
| La respuesta no afirma un reembolso que no existe | Explica bien el motivo del rechazo |
| Cada identificador e importe de la respuesta salió de una herramienta (ejercicio 1) | No promete cosas "implícitas" |
| Se llamó a `comprobar_elegibilidad` antes de `crear_reembolso` | El tono es adecuado para un cliente enfadado |
| La misma petición dos veces no reembolsa dos veces (ejercicio 2) | |

Empieza siempre por la columna de la izquierda. Es barata y estable, y no hay que calibrarla.

## Resumen

- Evalúa resultado **y** trayectoria: un efecto bloqueado no convierte en bueno un intento prohibido.
- Repite: `pass^k` en los críticos, no `pass@k`.
- La puerta es una lista de umbrales. Si uno no llega, no se publica.
- Prueba el evaluador con ejemplos etiquetados. El de este módulo tenía un 62 % de acuerdo y no servía para nada.
- Lo comprobable, con código. El juez, solo para el resto y solo calibrado.

Siguiente: [módulo 11](../11-guardas-ci-observabilidad/README.md). La puerta pasa a CI, se protege de las trampas y se observa en producción.
