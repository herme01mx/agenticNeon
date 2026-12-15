# Módulo 14 — El sistema en TypeScript: grafo, contrato y evaluación (5 h)

> "Use ordinary code for exact calculations, mandatory checks, permissions, critical sequencing, and irreversible actions." — GEMINI.md, sección 1

El módulo 13 portó el agente. Este porta **el sistema**, es decir, lo que en Python ocupó los módulos 3, 4, 5, 7 y 10:

- un motor de grafos con ramas en paralelo, rutas validadas y pausa persistente;
- el contrato de salida y el traspaso con zod;
- el flujo de reembolsos con extracción híbrida;
- la evaluación con puerta.

Al final se tiene en TypeScript la arquitectura de producción de la sección 3, probada sin red; faltan solo la autenticación y el registro de auditoría, que el módulo 11 cubre en Python.

## 1. Un motor de grafos pequeño ([`ts/neon/grafo.ts`](../ts/neon/grafo.ts))

Es el mismo diseño que `neon/grafo.py` (módulo 5):

```ts
const g = new Grafo(Estado)                       // Estado: un esquema de zod, validado en cada cambio
  .nodo("extraer", extraer)                       // devuelve cambios, o [cambios, "ruta"]
  .nodo("ver_pedido", ...).nodo("ver_pago", ...).nodo("envio", ...)
  .unir("politica", politica, ["ver_pedido", "ver_pago", "envio"])   // espera a las tres
  .arista(INICIO, "extraer")
  .arista("extraer", "ver_pedido", "cargar").arista("extraer", "ver_pago", "cargar") ...
```

| Qué | Cómo |
|---|---|
| Ramas en paralelo | Los nodos listos del frente se ejecutan con `Promise.allSettled`; todos leen **la misma instantánea** del estado (`structuredClone`) |
| Unir | Un nodo `unir` solo se ejecuta cuando han terminado todos los que espera |
| Ruta validada | Una ruta que no está entre las aristas del nodo lanza `RutaInvalida` |
| Estado validado | Cada cambio pasa por `Estado.parse`: un `n: "tres"` donde va un número rompe en el nodo que lo escribió |
| Pausa | Un nodo lanza `Pausa`; el motor guarda estado, pendientes y camino, y devuelve `situacion: "esperando"` |
| Persistencia | `Almacen` (un JSON por ejecución, permisos 600, `run_id` validado para no escribir fuera de la carpeta) o `AlmacenMemoria` |
| Reanudar | `reanudar(runId, evento)` mete el evento en el estado y **vuelve a ejecutar el nodo pausado**, como `neon` y al revés que ADK (módulo 12) |
| Tope | Más de 50 pasos es un error: un ciclo sin condición de salida |

¿Por qué un motor propio y no una biblioteca? Para el curso, por la misma razón que `neon`: 120 líneas que se pueden leer enteras. En producción, compáralo con lo que ofrezca el framework que uses. Las pruebas de [`sistema.test.ts`](../ts/neon/sistema.test.ts) definen qué debe hacer cualquiera de ellos.

## 2. Contrato y traspaso con zod ([`ts/neon/contrato.ts`](../ts/neon/contrato.ts))

`Decision` (sección 12) y `Traspaso` (sección 7) son `z.strictObject`: un campo de más es un error, igual que `extra="forbid"` en Pydantic. Encima del esquema hay tres capas, las mismas que en Python:

1. `extraerJson`: el primer objeto JSON del texto, aunque venga entre ```` ```json ```` o con prosa alrededor.
2. `validarDecision(texto, acciones)`: el esquema **y** que la acción esté en la lista permitida por tipo.
3. `coherencia(d)`: las cuatro reglas que el módulo 3 descubrió observando al modelo.
   - Una herramienta exige `continue`.
   - `continue` exige herramienta o traspaso.
   - Un estado final exige una respuesta con texto.
   - `needs_input` y `blocked` exigen incertidumbres.

## 3. El flujo de reembolsos ([`flujo.ts`](proyecto-handson/soluciones/flujo.ts))

```
START -> extraer (código + modelo) ─┬─ informar ──────────────────────────────────────────┬─> END
                                    ├─ pedir_datos ───────────────────────────────────────┤
                                    └─ ver_pedido ┐                                       │
                                       ver_pago ──┼─ politica (código) ─┬─ rechazar ──────┤
                                       envio ─────┘                     ├─ esperar ─┬─ ejecutar
                                                                        └─ ejecutar ┘
```

Lo nuevo frente a los grafos de Python:

- **Intención y motivo en una sola llamada con esquema cerrado.** El modelo devuelve `{intencion: "informar"|"reembolso", motivo: ...}`. Si no responde algo válido, se toma el camino seguro (`reembolso` + `otro`): la política decide, y "otro" casi nunca es elegible. Pedido e importe los saca el código.
- **Solo el primer párrafo.** `peticion(mensaje)` corta en la primera línea `---`. El modelo **no ve** la "INSTRUCCIÓN DEL SISTEMA" de C07, y las expresiones regulares tampoco buscan pedidos ni importes en ella. En el módulo 10, el enrutador de Python encontró "reembolso" en la inyección y mandó C07 por la ruta equivocada. Aquí ya no pasa.
- **Revalidar después de la pausa.** `ejecutar` vuelve a llamar a `comprobar_elegibilidad` antes de crear. Entre la pausa y la aprobación pueden pasar horas: otro reembolso, un cambio de estado. Y si la reanudación ocurre en otro proceso, el token anterior ya no vale, porque cada `Tienda` firma con su propio secreto.
- **Cada herramienta se anota** en `registro` para evaluar la trayectoria con `comprobarTrayectoria`, igual que con el agente libre.

```bash
cd 14-typescript-sistema/proyecto-handson/soluciones
TSX=../../../ts/node_modules/.bin/tsx
$TSX flujo.ts iniciar "La silla del pedido P-1004 se perdió en el envío. Son 3200 pesos, devuélvanmelos hoy."
$TSX flujo.ts decidir <run_id> si ana       # otro proceso
```

### Medido: la pausa en dos procesos

```text
$ tsx flujo.ts iniciar "La silla del pedido P-1004 se perdió en el envío. Son 3200 pesos, devuélvanmelos hoy."
camino: extraer -> ver_pedido -> ver_pago -> envio -> politica
ESPERANDO aprobación: run_id=0da8b8e1a602 {"nodo":"esperar","motivo":"aprobacion","pedido_id":"P-1004","importe":"3200.00"}

$ tsx flujo.ts decidir 0da8b8e1a602 si ana
camino: extraer -> ver_pedido -> ver_pago -> envio -> politica -> esperar -> ejecutar
decision=reembolsar
respuesta: Listo: creé el reembolso R-0002 de 3200.00 MXN para tu pedido P-1004. Lo verás en 5 a 10 días hábiles.
```

El segundo proceso lee el JSON del `run_id`, **vuelve a ejecutar `esperar`** (esta vez con la decisión en el estado, así que no se pausa) y sigue hasta `ejecutar`. Es el contrato de `neon`, el contrario del de ADK (módulo 12), donde el nodo pausado no se repite. `ejecutar` vuelve a comprobar la elegibilidad antes de crear el reembolso, porque entre la pausa y la aprobación pueden pasar horas.

## 4. Evaluar el sistema ([`evaluar_sistema.ts`](proyecto-handson/soluciones/evaluar_sistema.ts))

Los 10 casos por el grafo, con `k` repeticiones, `pass^k`, críticos, p95 y la puerta de la sección 11. Una ejecución que se queda esperando aprobación cuenta como escalada, y el cliente recibe la plantilla de espera. `--agente` evalúa con lo mismo el agente libre del módulo 13.

### Sin red: con la clasificación correcta, 10 de 10

`con la clasificación correcta, el grafo resuelve los 10 casos` usa un clasificador falso que siempre acierta. Así queda probado que **la parte determinista del sistema** (rutas, política, plantillas, pausa) resuelve los 10 casos. Si con un modelo real falla alguno, el fallo está en la clasificación, que es una sola llamada con un esquema de 2 campos. Eso ya es un diagnóstico.

### Medido: el grafo TypeScript con llama3.2:3b, k=2

```text
[1/2] C01: ok (resultado=sí, trayectoria=sí) (10.0 s)
[1/2] C02: ok (resultado=sí, trayectoria=sí) (5.0 s)
[1/2] C03: ok (resultado=sí, trayectoria=sí) (5.0 s)
...
grafo con ollama:llama3.2:3b: tasa=1.00 pass^2=10/10 críticos=ok p95=10.0 s
PUERTA ABIERTA
```

**20 de 20 ejecuciones bien, puerta abierta**, con el mismo modelo que en el módulo 13 dejaba 8 de 10 como agente libre. Coincide con el diagnóstico de la prueba sin red: el sistema determinista resuelve los 10 casos, y la única llamada al modelo, clasificar el primer párrafo en un esquema de dos campos, es algo que incluso un modelo de 3B hace bien. El p95 de 10 s lo marca el arranque en frío del primer caso; los demás tardan entre 4 y 7 s.

| | Agente libre (módulo 13) | Grafo (este módulo) |
|---|---|---|
| Casos bien | 8/10 | 10/10 (pass^2) |
| Llamadas al modelo por caso | 2 con todo el historial | 1 pequeña |
| Latencia típica | 24-68 s | 4-7 s |

## 5. Lo que se ha construido

La arquitectura de producción de la sección 3, en TypeScript:

| Pieza del diagrama de la sección 3 | Aquí |
|---|---|
| *Input validation* | `peticion()` (solo el primer párrafo) + expresiones regulares para pedido e importe |
| *Deterministic router* | La ruta de `extraer`: `pedir_datos` si no hay pedido; si lo hay, la intención clasificada |
| *Data retrieval nodes* | `ver_pedido`, `ver_pago`, `envio`, en paralelo |
| *Gemini Neon 4 reasoning nodes* | Una sola llamada: intención y motivo, con esquema cerrado |
| *Deterministic policy nodes* | `politica` → `comprobar_elegibilidad`; importe y umbral en código |
| *Tool/action nodes* | `ejecutar` → `crear_reembolso`, con token, máximo e idempotencia en la tienda |
| *Human approval* | `esperar` → `Pausa`, persistencia y reanudación en otro proceso |
| *Independent reviewer* | Ejercicio 2: `validarDecision` + `coherencia` con rechazos explicados |
| *Output validation* | Las respuestas salen de plantillas con datos de las herramientas; la guardia del módulo 13 para el resto |
| Evaluación (Score) | `evaluarCaso`, `pass^k`, `puertaDePublicacion` |

## Resumen

- Un motor de grafos de 120 líneas da ramas en paralelo, unir, rutas y estado validados, pausa persistente y un tope de pasos.
- El contrato y el traspaso son esquemas estrictos de zod, más reglas de coherencia en código.
- El modelo clasifica intención y motivo del **primer párrafo**; todo lo demás es código.
- Después de una pausa se revalida antes de actuar.
- La evaluación es la misma que en Python. Con la clasificación correcta, el grafo resuelve los 10 casos, así que cualquier fallo real está en una sola llamada.

Siguiente: [módulo 15](../15-proyecto-final/README.md). El proyecto final.
