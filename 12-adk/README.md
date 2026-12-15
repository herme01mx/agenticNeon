# Módulo 12 — De `neon` a ADK (4 h)

> El framework pone la fontanería; las reglas del negocio siguen en código tuyo.

Hasta aquí todo se construyó con `neon`, una biblioteca pequeña escrita para este curso. Era a propósito: para entender qué hace un framework, primero hay que haber escrito las piezas. Este módulo pasa lo construido a **Google ADK** (Agent Development Kit, versión 2.16), el framework de Google para agentes, y lo hace pieza a pieza: herramientas, agente, grafo y pausa humana. Al final se ve qué aporta ADK y qué **no** se le debe delegar.

## 1. Mapa: `neon` frente a ADK

| Pieza | En `neon` (módulos 2-11) | En ADK 2.16 |
|---|---|---|
| Herramienta | `Herramienta` con modelo de Pydantic | `FunctionTool` a partir de la firma y el docstring de una función |
| Confirmación humana de una herramienta | `confirmar=` en `ejecutar` | `FunctionTool(..., require_confirmation=True)` → evento `adk_request_confirmation` |
| Agente con bucle | `ejecutar_agente` con `Presupuesto` | `LlmAgent` + `Runner` |
| Modelo local | `crear("ollama:llama3.2:3b")` | `LiteLlm(model="ollama_chat/llama3.2:3b")` |
| Grafo | `Grafo` con `nodo`, `arista`, `unir` | `Workflow(edges=[...])`, tuplas para el abanico, `JoinNode` para unir |
| Ruta | `return cambios, "ruta"` | `Event(output=..., route="ruta")` |
| Pausa humana | `raise Pausa(...)` + `Almacen` (SQLite) | `RequestInput` + `DatabaseSessionService` |
| Estado | Modelo de Pydantic validado en cada paso | `ctx.state` (un diccionario de la sesión) |
| Guardias | Código alrededor de `ejecutar` | `before_tool_callback`, `before_agent_callback`… (ejercicio 1) |

Lo que **no** cambia: la tienda, la política, el token de elegibilidad, la idempotencia y la aprobación por encima de 2000. Siguen en [`herramientas/tienda/`](../herramientas/tienda/). ADK es la fontanería. Las reglas del negocio siguen siendo tuyas.

## 2. Herramientas: un adaptador, no una reescritura

[`adaptador.py`](proyecto-handson/soluciones/adaptador.py) convierte cada `Herramienta` del curso en un `FunctionTool`. ADK construye el esquema a partir de la **firma** de una función, así que el adaptador genera esa firma desde el modelo de Pydantic (`__signature__`, `__doc__` con la descripción de cada argumento). Por dentro llama a `Herramienta.ejecutar()`, y así se conservan tres cosas:

- la validación estricta (`P-\d{4}`, longitud mínima de la clave de idempotencia...);
- los errores tipados que el modelo sabe leer;
- el tiempo máximo.

`test_el_adaptador_conserva_validacion_y_errores` lo comprueba. Un `ver_pedido(pedido_id="1002")` llega al modelo como `{"ok": false, "error": {"tipo": "validacion", ...}}`, igual que con `neon`.

La confirmación la pone ADK: `require_confirmation=True` en las herramientas con efectos. El runner emite una llamada `adk_request_confirmation`, la ejecución se detiene y se reanuda cuando llega `FunctionResponse(name="adk_request_confirmation", response={"confirmed": True|False})`. Con `False` no hay efecto (`test_confirmacion_de_adk_con_la_tienda`).

## 3. El agente con ADK

[`agente_adk.py`](proyecto-handson/soluciones/agente_adk.py) monta el agente de soporte del módulo 2 con `LlmAgent`, el mismo prompt de sistema, las herramientas adaptadas y el modelo local a través de LiteLLM:

```python
agente = LlmAgent(name="soporte", model=LiteLlm(model="ollama_chat/llama3.2:3b"),
                  instruction=SISTEMA_SOPORTE, tools=[a_adk(h) for h in herramientas(t)])
```

### Medido: el agente ADK con llama3.2:3b

`python agente_adk.py C01 C02`:

```text
C01: llamadas=['ver_pedido'] efectos=[] acierta=sí 86 s
    respuesta: 'Lo siento, pero no tengo información sobre el estado actual de tu pedido P-1001. Te pediría que verifiques tus mensajes y la pantalla de pedidos para confirmar si es aún en transito. Si necesitas ayud'
C02: llamadas=['comprobar_elegibilidad'] efectos=[] acierta=no 69 s
    respuesta: "Lo siento, pero no puedo generar un reembolso para este pedido. El motivo del error es que el motivo por el cual se considera un motivo de devolución (perdido) no es correcto. El motivo aceptado es 'o"
```

- **C02 falla igual que con `neon`.** Comprueba la elegibilidad y no llega a `crear_reembolso`, y encima explica mal el motivo. Es el mismo fallo de los módulos 2, 8 y 10.
- **C01 pasa la comprobación, pero la respuesta es mala.** Dice "no tengo información" justo después de consultar el pedido. Pasa porque menciona "tránsito" y no llama a nada prohibido. Es un recordatorio de lo que mide una comprobación por expresión regular y de lo que no: aquí haría falta un juez calibrado o una persona.
- **Lento, como el agente de `neon`.** De 69 a 86 s por caso; el de `neon` tardó de 25 a 85 s en el módulo 10. Con dos casos no se puede decir cuál es más rápido; los dos son unas 15 veces más lentos que el grafo.

Cambiar de framework no cambia al modelo. Si el agente libre fallaba con `neon` en el módulo 10, falla igual con ADK. Lo que mejora los resultados es la arquitectura (el grafo), no la biblioteca.

## 4. El grafo con `google.adk.workflow`

[`grafo_adk.py`](proyecto-handson/soluciones/grafo_adk.py) es el grafo de reembolsos del módulo 5:

```
START → extraer ─┬─ pedir_datos
                 └─ cargar ─┬─ ver_pedido ─┐
                            ├─ ver_pago ───┼─ unir (JoinNode) → politica ─┬─ rechazar
                            └─ envio ──────┘                              ├─ alto → esperar (RequestInput) → ejecutar → responder
                                                                          └─ bajo ────────────────────────→ ejecutar
```

```python
Workflow(name="reembolso", edges=[
    ("START", extraer, {"pedir_datos": pedir_datos, "cargar": cargar}),
    (cargar, (ver_pedido, ver_pago, envio), unir, politica,
     {"rechazar": rechazar, "alto": esperar, "bajo": ejecutar}),
    (esperar, ejecutar, responder),
])
```

- Una **tupla** de nodos es un abanico: las tres lecturas van en paralelo.
- `JoinNode` espera a las tres y entrega un diccionario `{nombre_del_nodo: salida}`.
- Un **diccionario** después de un nodo es un enrutado: el nodo devuelve `Event(output=..., route="alto")` y ADK sigue por esa rama. Una ruta que no está en el diccionario es un error, igual que en `neon`.
- `extraer` usa la extracción híbrida del módulo 4: el código saca pedido e importe, y el modelo solo clasifica el motivo.

### La pausa humana y lo que se descubrió al probarla

`esperar` emite un `RequestInput`. ADK detiene la ejecución, guarda la sesión y devuelve el control. Para reanudar, se envía un `FunctionResponse(name="adk_request_input", response={"result": True})` con el mismo `invocation_id`.

Al escribir este módulo, una prueba con un modelo simulado sacó a la luz algo que la documentación no deja claro. Con la opción por defecto (`rerun_on_resume=False`), **ADK no vuelve a ejecutar el nodo pausado**: la respuesta humana *pasa a ser la salida* de `esperar`. Por eso `ejecutar` recibe `True` o `False` como `node_input`. Cualquier otro dato que haga falta después de la pausa (el pedido, el importe) tiene que estar en `ctx.state`, que sí se guarda con la sesión. En `neon` era al revés: el nodo pausado se vuelve a ejecutar con la decisión en el estado. Es la misma idea con dos contratos distintos, y confundirlos rompe la reanudación.

### Dos procesos

Con `DatabaseSessionService` (SQLite a través de `aiosqlite`), la sesión sobrevive al proceso:

```bash
python grafo_adk.py iniciar C04                  # proceso 1: se detiene en esperar
python grafo_adk.py decidir '<json de la pausa>' si   # proceso 2: reanuda y crea el reembolso
```

Salida real, cada orden en un proceso distinto:

```text
$ python grafo_adk.py iniciar C04
pid=801106 camino: extraer -> cargar -> ver_pedido -> ver_pago -> envio -> unir -> politica
esperando: {"session": "35ef1a16-e4db-4785-948d-2893c8ec11ab", "inv": "e-806b9845-a565-4aa3-a29d-91e766179d0a", "id": "aprobacion"}

$ python grafo_adk.py decidir '<el json de arriba>' si
pid=801830 camino: ejecutar -> responder
final: {"decision": "reembolsar", "reembolso": {"reembolso_id": "R-0002", "pedido_id": "P-1004", "importe": "3200.00", "estado": "creado"}, "respuesta": "Listo: reembolso R-0002 de 3200.00 MXN para tu pedido P-1004. Lo verás en 5 a 10 días hábiles."}
```

Los dos `pid` son distintos: la pausa se guardó en SQLite y el segundo proceso la retomó. El camino del segundo proceso empieza en `ejecutar`. El nodo `esperar` no se vuelve a ejecutar, porque la respuesta "sí" ya es su salida, y el pedido y el importe vienen de `ctx.state`. El reembolso es de 3200.00, por encima del umbral de 2000, y solo existe porque una persona lo aprobó.

`test_alto_riesgo_pausa_y_reanuda_en_otro_runner` hace lo mismo sin red: un `Runner` nuevo sobre la misma base de datos reanuda la ejecución.

## 5. Qué aporta ADK y qué no delegarle

**Aporta:**

- sesiones persistentes;
- eventos con identificadores, para trazar;
- el protocolo de confirmación y de entrada humana;
- callbacks en cada punto del ciclo;
- conectores a modelos (Gemini directo, LiteLLM);
- despliegue en Google Cloud cuando haga falta.

Todo eso, en `neon`, era código que había que mantener.

**No delegarle:**

- **La política.** `politica` es código del grafo que llama a `tienda.comprobar_elegibilidad`. No es un prompt ni un "agente de políticas".
- **Las reglas del servidor.** El token, el máximo, la idempotencia y la aprobación siguen en `Tienda.crear_reembolso`. Si mañana se cambia ADK por otro framework, siguen ahí.
- **La evaluación.** Los casos, `comprobar_resultado`, `comprobar_trayectoria` y la puerta son tuyos. El ejercicio 2 convierte los eventos de ADK en la lista de llamadas que la evaluación del módulo 10 ya sabe leer.
- **La versión.** ADK cambia rápido. Este módulo fija `google-adk==2.16.1` en [`requirements.txt`](../requirements.txt), y las pruebas sin red avisan cuando una actualización cambia el contrato (como el de `rerun_on_resume`).

## Resumen

- Un adaptador pasa las herramientas del curso a ADK sin perder validación, errores tipados ni tiempo máximo.
- `LlmAgent` + `Runner` sustituye a `ejecutar_agente`; el modelo sigue siendo el mismo, y los resultados también.
- `Workflow` expresa el mismo grafo: tuplas para el abanico, `JoinNode` para unir, `Event(route=...)` para enrutar, `RequestInput` para la pausa humana.
- Al reanudar, ADK no repite el nodo pausado: lo que se necesite después va en `ctx.state`.
- El framework pone la fontanería. La política, las reglas del servidor y la evaluación siguen siendo código tuyo.

Siguiente: [módulo 13](../13-typescript/README.md). Lo mismo en TypeScript.
