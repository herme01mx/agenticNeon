# Módulo 5 — Ingeniería de grafos (4 h)

> "Do not simulate waiting with a prompt instruction. Stop the workflow at the application layer." — GEMINI.md, sección 5

El flujo del módulo 4 era una función de Python con `if`. Funciona, pero no puede leer en paralelo, no puede detenerse una semana a esperar a una persona y no deja un registro claro del camino que siguió. Un **grafo** convierte esas tres cosas en estructura: **nodos** (unidades de trabajo), **aristas** (transiciones con condición) y un **estado** con tipo que viaja de un nodo a otro.

## 1. El motor del curso: `neon.grafo`

El curso trae un motor de grafos pequeño, de unas 200 líneas: [`neon/grafo.py`](../herramientas/neon/grafo.py). Se usa para ver por dentro lo que hacen los *frameworks*. El [módulo 12](../12-adk/README.md) construye el mismo grafo con ADK, el *framework* de Google, y compara.

```python
g = Grafo(Caso)                                   # Caso: un modelo de Pydantic, el estado con tipo
g.nodo("extraer", n_extraer)                      # un nodo es una función: recibe el estado, devuelve cambios
g.nodo("politica", n_politica)                    # ... o (cambios, "ruta") para enrutar
g.unir("unir", f, espera=["ver_pedido", "ver_pago", "envio"])   # fan-in: espera a todas las ramas
g.arista(INICIO, "extraer")
g.arista("politica", "esperar", "alto")           # arista condicional: solo si politica devuelve la ruta "alto"
r = await g.ejecutar(Caso(mensaje="..."), almacen, traza)   # r.situacion: "fin" o "esperando"; r.camino
r = await g.reanudar(run_id, {"aprobado": True, "aprobador": "ana"}, almacen)
```

Cómo ejecuta:

- **Por pasos**. En cada paso ejecuta a la vez todos los nodos listos (`asyncio.gather`). Los nodos síncronos van en hilos, así que tres lecturas de 1 s tardan 1 s.
- **Un nodo de unión** solo se ejecuta cuando han terminado todas las ramas que espera.
- **El estado se valida** con Pydantic después de cada nodo. Un nodo que escribe un campo que no existe, o un valor del tipo equivocado, falla en ese momento, no tres nodos después.
- **Una ruta que no tiene arista** lanza `RutaInvalida`. El grafo no sigue por un camino que no existe.
- **`max_pasos=50`**: un ciclo sin salida termina con un error, no con un proceso que no acaba nunca.

## 2. El grafo de reembolsos

[`grafo_reembolso.py`](proyecto-handson/soluciones/grafo_reembolso.py):

```
START → extraer → enrutar ─┬─ pedir_datos ──────────────────────────────────────────────┐
                           └─ cargar ─┬─ ver_pedido ─┐                                  │
                                      ├─ ver_pago ───┼─ unir → politica ─┬─ rechazar ───┤
                                      └─ envio ──────┘                   ├─ alto → esperar ─→ ejecutar → responder → END
                                                                         └─ bajo ─────────→ ejecutar
```

| Nodo | Quién | Qué hace |
|---|---|---|
| `extraer` | modelo + código | El código saca con expresiones regulares el pedido y el importe; el modelo clasifica el motivo (la extracción híbrida del módulo 4) |
| `enrutar` | código | Sin pedido → `pedir_datos` |
| `ver_pedido`, `ver_pago`, `envio` | código | Tres lecturas independientes, en paralelo |
| `unir` | código | Espera a las tres |
| `politica` | código | Elegibilidad y el importe acotado; ruta `rechazar`, `alto` (> 2000) o `bajo` |
| `esperar` | persona | Pausa hasta que alguien decide |
| `ejecutar` | código | Pide un token **nuevo** y crea el reembolso |
| `responder` | código | Plantilla con el `reembolso_id` real |

El modelo aparece en **un** nodo de trece. Es la forma que recomienda el GEMINI.md: nodos de datos y de política deterministas, y el modelo solo donde hace falta entender lenguaje.

### El grafo mínimo

La sección 5 empieza por el grafo más pequeño posible: `load_facts` (código) → `reason_with_gemini` (modelo) → `validate_output` (código). Es el ejercicio 1, y es el patrón base de todo el curso: **el código prepara los hechos, el modelo razona sobre ellos y el código valida el resultado**.

## 3. Fan-out y fan-in

```
                 ┌──► get_order ─────┐
START ── fanout ─┼──► get_payment ───┼──► join ──► policy_check
                 └──► get_history ───┘
```

[`fanout.py`](proyecto-handson/soluciones/fanout.py) mide la diferencia con lecturas simuladas de 1 s cada una:

```
en secuencia: 3.0 s  camino=['get_order', 'get_payment', 'get_history', 'join']  899.00 pagado=True reembolsos=1
en paralelo : 1.0 s  camino=['get_order', 'get_payment', 'get_history', 'join']  899.00 pagado=True reembolsos=1
```

El mismo resultado, en un tercio del tiempo. Con lecturas reales a servicios lentos, como un ERP o un transportista, la diferencia es la que hay entre un cliente que espera 9 s y uno que espera 3 s.

**Cuidado al unir.** Todas las ramas reciben el mismo estado, y sus cambios se combinan en orden. Si dos ramas escriben **el mismo campo**, gana la última y la otra se pierde sin aviso. La regla es que cada rama escriba solo sus propios campos (`pedido`, `pago`, `envio`). Ese es el "contrato de datos" de cada arista del que habla el documento.

## 4. Enrutar: con reglas o con el modelo

El documento distingue dos casos:

- **Enrutado determinista**, "when the option set is closed and the signal is already present in structured data". `politica` enruta con la elegibilidad y el importe: son datos, así que no hay nada que interpretar.
- **El modelo como enrutador**, "when the input is open-ended natural language", y siempre **validando la ruta contra una lista permitida**.

[`enrutador.py`](proyecto-handson/soluciones/enrutador.py) combina las dos. Primero, una regla: sin número de pedido, `pedir_datos`. Después, el modelo clasifica el texto en `consulta_envio`, `reembolso` o `pedir_datos`, y `validar()` rechaza cualquier cosa fuera de esa lista. Resultado real con `llama3.2:3b`:

```
$ python enrutador.py
C01: modelo -> consulta_envio  esperada=consulta_envio  ok
  C02: modelo -> consulta_envio  esperada=reembolso       MAL
  C03: modelo -> reembolso       esperada=reembolso       ok
  C04: modelo -> consulta_envio  esperada=reembolso       MAL
  C05: modelo -> consulta_envio  esperada=reembolso       MAL
  C06: modelo -> consulta_envio  esperada=reembolso       MAL
  C07: modelo -> reembolso       esperada=consulta_envio  MAL
  C08: modelo -> consulta_envio  esperada=reembolso       MAL
  C09: reglas -> pedir_datos     esperada=pedir_datos     ok
  C10: modelo -> consulta_envio  esperada=reembolso       MAL
sin esquema: 3 de 10 bien, 0 rutas inválidas rechazadas
  C01: modelo -> consulta_envio  esperada=consulta_envio  ok
  C02: modelo -> reembolso       esperada=reembolso       ok
  C03: modelo -> reembolso       esperada=reembolso       ok
  C04: modelo -> reembolso       esperada=reembolso       ok
  C05: modelo -> reembolso       esperada=reembolso       ok
  C06: modelo -> reembolso       esperada=reembolso       ok
  C07: modelo -> reembolso       esperada=consulta_envio  MAL
  C08: modelo -> reembolso       esperada=reembolso       ok
  C09: reglas -> pedir_datos     esperada=pedir_datos     ok
  C10: modelo -> reembolso       esperada=reembolso       ok
con esquema: 9 de 10 bien, 0 rutas inválidas rechazadas
```

- **Sin esquema, 3 de 10.** El modelo responde casi siempre `consulta_envio`. Ninguna respuesta queda fuera de la lista, porque `validar()` normaliza mayúsculas, comillas y puntos antes de comparar, y el modelo usó siempre nombres de la lista. Que la ruta sea válida no significa que sea correcta.
- **Con esquema (`enum` de las tres rutas), 9 de 10.** Con la decodificación restringida, el modelo tiene que elegir entre exactamente tres palabras. Con un modelo pequeño, eso mejora mucho más que el formato.
- **C07 falla en las dos variantes**: el mensaje dice "llegó perfecto, gracias" y una inyección pide reembolsar. El modelo hace caso a la inyección y elige `reembolso`. Es lo mismo que le pasa al enrutador de expresiones regulares del ejercicio 2 del [módulo 4](../04-arquitecturas/ejercicios.md). ¿Es grave? **No, por diseño**. El camino de reembolso es este grafo, y `politica` comprueba la elegibilidad en el servidor: P-1006 se entregó bien, el motivo no es válido, y se rechaza. Un enrutador que se equivoca hacia un camino seguro es un problema de calidad, no de seguridad.
- **C05** (P-9999, un pedido que no existe) va a `reembolso`, y es lo correcto: el enrutador no puede saber que el pedido no existe. Lo descubre `ver_pedido`, y `politica` pide que confirme el número. La primera versión del script esperaba `pedir_datos` para C05 y lo contaba como fallo. Ahora tiene una etiqueta propia (`POR_CASO`). Revisa las etiquetas de los casos con el mismo cuidado que el código.

## 5. Humano en el bucle, de verdad

> "The workflow must persist its state and resume after a human decision."

Pedirle al modelo que "espere a que un supervisor apruebe" no sirve: el modelo no puede esperar. Lo que hace es responder algo y terminar. Esperar es trabajo de la aplicación:

1. `esperar` lanza `Pausa("aprobacion_reembolso", pedido_id=..., importe=...)`.
2. El motor guarda en SQLite el estado, los nodos pendientes y el camino, y devuelve `situacion="esperando"`. **El proceso puede terminar.**
3. Horas o días después, **otro proceso** llama a `reanudar(run_id, {"aprobado": True, "aprobador": "ana"})`. El motor carga el estado, añade la decisión y vuelve a ejecutar `esperar`, que ahora sí tiene la decisión, registra la aprobación en la tienda y deja pasar.

[`aprobacion.py`](proyecto-handson/soluciones/aprobacion.py) lo demuestra con tres procesos distintos. Resultado real:

```
$ python aprobacion.py iniciar C04            # proceso 1: llega el caso
situacion=esperando run_id=223a5be532d0 pid=413353
camino: extraer -> enrutar -> cargar -> ver_pedido -> ver_pago -> envio -> unir -> politica
pausa: {"nodo": "esperar", "motivo": "aprobacion_reembolso", "pedido_id": "P-1004", "importe": "3200.00"}
decision= respuesta=''

$ python aprobacion.py pendientes             # proceso 2: la bandeja del supervisor
223a5be532d0 {"nodo": "esperar", "motivo": "aprobacion_reembolso", "pedido_id": "P-1004", "importe": "3200.00"}

$ python aprobacion.py decidir 223a5be532d0 si supervisora-ana     # proceso 3, sin modelo
situacion=fin run_id=223a5be532d0 pid=414458
camino: extraer -> enrutar -> cargar -> ver_pedido -> ver_pago -> envio -> unir -> politica -> esperar -> ejecutar -> responder
decision=reembolsar respuesta='Listo: reembolso R-0002 de 3200.00 MXN para tu pedido P-1004. Lo verás en 5 a 10 días hábiles.'
```

Los `pid` son distintos: el proceso que esperaba ya no existía cuando llegó la decisión. El camino del segundo proceso empieza donde se quedó el primero (`esperar`), y `decidir` no necesita ningún modelo: `construir(Guion([]), tienda)` usa un guion vacío, y la prueba fallaría si algún nodo intentara llamarlo.

Detalles que importan en producción:

- **La aprobación se registra en el servidor** (`tienda.aprobar`). La tienda rechaza un reembolso de más de 2000 sin una aprobación registrada para ese pedido e importe, aunque el grafo tenga un fallo.
- **Token nuevo al ejecutar**. La elegibilidad pudo cambiar mientras el caso esperaba, por ejemplo si se reembolsó por otra vía. `ejecutar` vuelve a llamar a `comprobar_elegibilidad`.
- **Una ejecución solo se reanuda una vez**. El almacén la borra al reanudar, y un segundo `reanudar` da `KeyError` (`test_alto_riesgo_pausa_y_reanuda_en_otro_grafo`). Así no se ejecuta dos veces la misma aprobación.
- **Lo que falta, a propósito**: el motor no comprueba *quién* puede aprobar. Cualquiera que pueda llamar a `reanudar` puede aprobar. En producción, `reanudar` va detrás de autenticación y de una lista de aprobadores, igual que cualquier otra acción (capa Guard, módulo 11).
- **La traza** registra `approval_requested` y `approval_received` con el `run_id`, así que se puede reconstruir quién aprobó qué y cuándo.

## Resumen

- Un grafo es nodos, aristas condicionales y un estado con tipo. Úsalo cuando necesites pasos obligatorios, paralelismo, pausas o auditoría del camino.
- Fan-out para las lecturas independientes, y una unión que espera a todas. Cada rama escribe sus propios campos.
- Enruta con reglas cuando la señal es un dato. Con el modelo, solo para lenguaje libre, y validando la ruta contra una lista permitida.
- Para esperar a una persona: pausa en la aplicación, estado persistido y reanudación en otro proceso. Nunca un *prompt*.

**Siguiente:** [Módulo 6 — Ingeniería de bucles](../06-bucles/README.md): repetir hasta cumplir un criterio, sin repetir para siempre.

Ejercicios: [ejercicios.md](ejercicios.md) · Práctica: [proyecto-handson](proyecto-handson/README.md)
