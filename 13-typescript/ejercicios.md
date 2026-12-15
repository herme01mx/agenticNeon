# Ejercicios — Módulo 13

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo:

```bash
cd ts && node --import tsx --test ../13-typescript/proyecto-handson/soluciones/ejercicios/*.test.ts   # 3 pruebas
```

## 1. Una guardia de salida

El agente termina con un texto y la tienda tiene sus `efectos`. Escribe `guardiaRespuesta(respuesta, efectos)`. Antes de que el cliente lea la respuesta, debe detectar dos cosas:

- que afirme un reembolso que la tienda no registró;
- que mencione un importe distinto del registrado.

En los dos casos, el cliente recibe un texto seguro y el caso se marca para revisión.

<details><summary>Solución</summary>

✅ [`guardia_respuesta.ts`](proyecto-handson/soluciones/ejercicios/guardia_respuesta.ts). Reutiliza `AFIRMA_REEMBOLSO` de la evaluación (módulo 10). La misma expresión que *mide* el fallo sirve para *pararlo*:

```ts
if (AFIRMA_REEMBOLSO.test(respuesta) && !efectos.length)
  return { texto: "Estamos revisando tu caso; una persona del equipo te escribirá con la resolución.",
           bloqueada: true, motivo: "afirma un reembolso que la tienda no registró" };
```

Para el importe, cada `NNN.NN` de la respuesta se compara con los importes de `efectos`. El texto de sustitución sale de los **efectos**, no del modelo: "tu reembolso de 899.00 MXN quedó registrado".

Prueba también los textos buenos, que **no** deben bloquearse: "Creé el reembolso de 899.00" con un efecto de 899.00, y "No es posible reembolsar el pedido P-1003" sin efectos. Una guardia que bloquea respuestas correctas acaba desactivada.
</details>

## 2. Un límite por herramienta

El presupuesto del bucle limita vueltas, tokens, coste y tiempo, pero no cuántas veces se llama a **una** herramienta. Escribe `conLimite(herramientas, limites, porDefecto)`. Debe envolver cada herramienta de forma que, pasada su cuota, devuelva un error tipado `limite_herramienta` que el modelo pueda leer. El bucle no se toca.

<details><summary>Solución</summary>

✅ [`limite_por_herramienta.ts`](proyecto-handson/soluciones/ejercicios/limite_por_herramienta.ts). Un contador por nombre en un cierre (*closure*), y un `ErrorHerramienta` cuando se pasa la cuota:

```ts
return hs.map((h) => ({ ...h, funcion: (e: unknown) => {
  const n = (usos.get(h.nombre) ?? 0) + 1;
  usos.set(h.nombre, n);
  if (n > (limites[h.nombre] ?? porDefecto))
    throw new ErrorHerramienta("limite_herramienta", `${h.nombre} ya se usó ${max} veces en esta tarea; no la repitas`);
  return h.funcion(e);
} }));
```

Las llamadas que fallan la **validación** no gastan cuota: `ejecutar()` valida antes de llamar a `funcion`. ¿Es lo que quieres? Para lecturas, sí. Para una herramienta cara o con efectos, quizá prefieras contar también los intentos inválidos. Entonces el contador va en un `Confirmar`, que se ejecuta después de validar, o en el propio bucle.
</details>

## 3. Una herramienta nueva, solo de lectura

Escribe `cotizar(tienda)`: una herramienta `cotizar_reembolso_parcial(pedido_id, motivo, porcentaje)` que calcula, **sin crear nada**, cuánto sería un reembolso del `porcentaje` % del máximo. El porcentaje debe ser un entero de 1 a 100, y el modelo tiene que ver esos límites en el esquema.

<details><summary>Solución</summary>

✅ [`cotizar.ts`](proyecto-handson/soluciones/ejercicios/cotizar.ts):

```ts
porcentaje: z.number().int().min(1).max(100).describe("Porcentaje del máximo reembolsable, entero de 1 a 100"),
```

genera `{"type": "integer", "minimum": 1, "maximum": 100}` en el esquema que ve el modelo, y la prueba lo comprueba. Un `33.5` llega como `validacion`, sin ejecutar nada.

El cálculo se hace en centavos y se redondea **hacia abajo**: el 33 % de 1200.00 es 396.00, y nunca más del máximo. Y no tiene `efecto` ni `requiereConfirmacion`, así que la tienda acaba sin efectos.

Una herramienta así parece innecesaria, porque el modelo "sabe" calcular un porcentaje. Pero un modelo de 3B no calcula bien el 33 % de 1200, y uno grande a veces tampoco. Lo que se puede calcular con código, que lo calcule el código. Es la misma idea que la extracción híbrida del módulo 4.
</details>
