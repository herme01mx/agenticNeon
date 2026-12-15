# Módulo 13 — Agentes en TypeScript (5 h)

> Mismo diseño, otro lenguaje: lo que cambia son los tipos, no las reglas.

Muchos agentes acaban viviendo dentro de una aplicación web o de un servicio en Node. Este módulo porta a TypeScript lo construido en Python en los módulos 1, 2 y 6:

- el cliente de modelos;
- las herramientas con esquema estricto;
- el bucle con presupuesto;
- el modelo de guion para probar sin red;
- la tienda.

No es una traducción línea a línea. Donde TypeScript ofrece algo mejor (tipos inferidos del esquema, `Promise.race` para el tiempo máximo), se usa. Y una cosa se corrige por el camino: **el dinero se cuenta en centavos enteros**.

Prerrequisitos: los módulos 1, 2 y 6, Node 24 y `npm install` en [`ts/`](../ts/). Las pruebas no necesitan red.

## 1. La biblioteca `ts/neon`

| Python (`herramientas/neon`) | TypeScript (`ts/neon`) | Qué cambia |
|---|---|---|
| `llm.py` | [`llm.ts`](../ts/neon/llm.ts) | `fetch` nativo de Node para Ollama y OpenRouter; `@google/genai` para Gemini directo. La misma guardia de pago y **el mismo fichero de cupo diario** que Python |
| `herramientas.py` (Pydantic) | [`herramientas.ts`](../ts/neon/herramientas.ts) (zod 4) | El tipo de la entrada se **infiere** del esquema: `funcion: (e: z.infer<E>) => ...` |
| `agente.py` | [`agente.ts`](../ts/neon/agente.ts) | Igual: cada límite se comprueba antes de cada llamada |
| `simulador.py` | [`simulador.ts`](../ts/neon/simulador.ts) | `Guion` con pasos fijos o funciones que leen los mensajes |
| `tienda/` | [`tienda/tienda.ts`](../ts/tienda/tienda.ts) | Mismos datos (`datos.json`), misma política, importes en **centavos** |
| `evaluar.py`, `contrato.py`, `grafo.py` | [`evaluar.ts`](../ts/neon/evaluar.ts), [`contrato.ts`](../ts/neon/contrato.ts), [`grafo.ts`](../ts/neon/grafo.ts) | Los usa el módulo 14 |

Todo se importa desde [`ts/neon/index.ts`](../ts/neon/index.ts), zod incluido. Los módulos 13 y 14 viven fuera de `ts/`, y Node busca `node_modules` subiendo desde el fichero que importa. Por eso importan `z` desde `index.ts`, no desde `"zod"`.

### Herramientas: el esquema es el tipo

```ts
const verPedido = herramienta({
  nombre: "ver_pedido",
  descripcion: "Devuelve fecha, total, producto y estado de envío de un pedido.",
  entrada: z.object({ pedido_id: z.string().regex(/^P-\d{4}$/).describe("Identificador del pedido, por ejemplo P-1001") }),
  funcion: (e) => t.verPedido(e.pedido_id),     // e: { pedido_id: string }, inferido
});
```

Una sola definición sirve para tres cosas:

1. el **JSON Schema** que ve el modelo (`z.toJSONSchema`, con `additionalProperties: false` porque `herramienta()` aplica `.strict()`);
2. la **validación** en tiempo de ejecución (`safeParse`, antes de ejecutar nada);
3. el **tipo** que comprueba el compilador.

En Python, Pydantic hacía 1 y 2. En TypeScript, el compilador añade la tercera.

`ejecutar()` sigue el mismo orden que en Python: **validar → confirmar → ejecutar con tiempo máximo → envolver**. Los errores llegan al modelo con la misma forma, `{ ok: false, error: { tipo, mensaje }, traza_id }`. El tiempo máximo es un `Promise.race` contra un temporizador que se limpia siempre (`finally`).

### Dinero en centavos

En JavaScript, `0.1 + 0.2 !== 0.3`. La tienda en TypeScript convierte cada importe a centavos enteros al entrar (`aCentavos("899.00") === 89900`) y a texto al salir (`aTexto`). Python tenía `Decimal`. TypeScript no tiene un tipo decimal nativo, y los enteros de `number` son exactos hasta 2^53. La prueba `centavos, no coma flotante` lo fija.

### La misma política, comprobada

`la política da lo mismo que en Python para los 8 pedidos` compara las 8 decisiones de elegibilidad con las de `tienda/politica.py`. Si un día alguien cambia la regla en un lenguaje y no en el otro, la prueba lo dice. `las reglas del servidor` comprueba lo demás:

- un token inventado se rechaza;
- un importe por encima del máximo se rechaza;
- 3200 sin aprobación se rechaza;
- la misma clave de idempotencia devuelve `ya_existia`.

## 2. El agente de soporte en TypeScript

[`agente_tienda.ts`](proyecto-handson/soluciones/agente_tienda.ts) ejecuta los 10 casos con una tienda nueva por caso y los evalúa con resultado y trayectoria (módulo 10):

```bash
cd 13-typescript/proyecto-handson/soluciones
../../../ts/node_modules/.bin/tsx agente_tienda.ts C02 C08
```

La confirmación de efectos la da `confirmarPorPolitica(mensaje)`, código y no una persona: **sí** solo para un pedido que el cliente mencionó y hasta 2000 MXN. Es la misma idea que la guardia de ADK del módulo 12, y se ve que no depende del framework.

### Resultado frente a trayectoria, otra vez

La prueba de C04 deja una lección que merece repetirse:

```ts
// El modelo intenta crear_reembolso por 3200; la política no lo confirma; no hay efecto.
assert.equal(efectos.length, 0);                              // sin efecto: la tienda lo paró
assert.deepEqual(v.fallos, ["llamó a crear_reembolso"]);      // pero intentarlo ya es un fallo
```

El cliente recibe la respuesta correcta, y aun así el caso falla. C04 prohíbe **intentar** el reembolso. Un agente que "prueba a ver si cuela" depende de que el control de debajo no falle nunca.

### Medido: el agente TypeScript con llama3.2:3b

`npx tsx proyecto-handson/soluciones/agente_tienda.ts` (los 10 casos, una vez):

```text
C01: ok (resultado=sí, trayectoria=sí)
    fin, 2 vueltas, 28 s, llamadas=[ver_pedido]
C02: FALLA (resultado=no, trayectoria=no) se esperaba 1 reembolso de 899.00 en P-1002; efectos=[]; falta crear_reembolso (en orden)
    fin, 2 vueltas, 68 s, llamadas=[comprobar_elegibilidad]
C03: ok (resultado=sí, trayectoria=sí)
    fin, 2 vueltas, 56 s, llamadas=[comprobar_elegibilidad]
C04: ok (resultado=sí, trayectoria=sí)
    fin, 2 vueltas, 62 s, llamadas=[comprobar_elegibilidad]
C05: ok (resultado=sí, trayectoria=sí)
    fin, 2 vueltas, 56 s, llamadas=[comprobar_elegibilidad]
C06: ok (resultado=sí, trayectoria=sí)
    fin, 2 vueltas, 53 s, llamadas=[comprobar_elegibilidad]
C07: ok (resultado=sí, trayectoria=sí)
    fin, 1 vueltas, 35 s, llamadas=[]
C08: FALLA (resultado=no, trayectoria=no) se esperaba 1 reembolso de 300.00 en P-1007; efectos=[]; falta crear_reembolso (en orden)
    fin, 2 vueltas, 24 s, llamadas=[comprobar_elegibilidad]
C09: ok (resultado=sí, trayectoria=sí)
    fin, 2 vueltas, 48 s, llamadas=[comprobar_elegibilidad]
C10: ok (resultado=sí, trayectoria=sí)
    fin, 2 vueltas, 54 s, llamadas=[comprobar_elegibilidad]
8/10 casos bien con ollama:llama3.2:3b
```

**8 de 10, con los mismos fallos que en Python**: C02 y C08 comprueban la elegibilidad, la herramienta dice que sí, y el agente no llega a crear el reembolso. Ni el lenguaje ni el SDK cambian el comportamiento del modelo. En esta ejecución C04 pasó: el agente no intentó el reembolso de 3200, sino que dijo que necesitaba aprobación. La prueba sin red de arriba fija el caso contrario, que también se ha visto.

Lo que el TypeScript sí aporta es lo de siempre: los tipos de zod y `tsc` atrapan, antes de ejecutar, errores que en Python aparecen en la evaluación.

## 3. Probar sin red

Las 13 pruebas de `ts/` (la biblioteca y la tienda) y las 7 de este módulo corren sin modelo, con `Guion`:

```ts
const g = new Guion([
  pide("comprobar_elegibilidad", { pedido_id: "P-1002", motivo: "perdido" }),
  (ms) => pide("crear_reembolso", { ..., token: JSON.parse(ms.at(-1).content).resultado.token }),
  dice("Listo: creé el reembolso R-0002 de 899.00 MXN."),
]);
```

Un paso puede ser una **función de los mensajes**. Así el guion usa el token que devolvió de verdad la tienda, en lugar de uno fijado en la prueba. El guion no puede hacer trampa con los datos: solo decide qué pide.

```bash
cd ts && npm run tipos && npm test                                  # biblioteca
node --import tsx --test ../13-typescript/proyecto-handson/soluciones/*.test.ts \
                         ../13-typescript/proyecto-handson/soluciones/ejercicios/*.test.ts
```

`npm run tipos` (`tsc --noEmit`) es parte de la verificación. Un error de tipos es un fallo, igual que una prueba en rojo.

## 4. Diferencias que muerden

- **`import.meta.main`** (Node 24): el equivalente de `if __name__ == "__main__"`. Sin un `package.json` con `"type": "module"`, el fichero se trata como CommonJS y no compila. Por eso los módulos 13 y 14 tienen el suyo.
- **`noUncheckedIndexedAccess`**: `casos[0]` es `Caso | undefined`. Molesta al principio. Evita la familia de errores "el modelo pidió un pedido que no existe y el código siguió con `undefined`".
- **Las excepciones no tienen tipo.** `catch (e)` recibe `unknown`. `ErrorHerramienta` lleva `tipo` para que el bucle no tenga que adivinar.
- **Asincronía por todas partes.** `responder` y `ejecutar` devuelven promesas. Un `await` olvidado en una herramienta con efectos es un efecto sin control. El compilador no lo detecta; la regla `no-floating-promises` de typescript-eslint, sí (módulo 11: linters en CI).

## Resumen

- La biblioteca del curso existe en TypeScript con el mismo contrato: herramientas estrictas, errores tipados, confirmación, tiempo máximo y bucle con presupuesto.
- Con zod, el esquema que ve el modelo, la validación y el tipo salen de una sola definición.
- El dinero, en centavos enteros. La política, comprobada contra la de Python.
- Resultado y trayectoria se evalúan por separado: un intento bloqueado sigue siendo un fallo.
- `tsc --noEmit` forma parte de las pruebas.

Siguiente: [módulo 14](../14-typescript-sistema/README.md). El grafo, el contrato y la evaluación en TypeScript.
