# Proyecto práctico — Módulo 13: el agente de soporte en TypeScript

Objetivo: usar la biblioteca `ts/neon` para ejecutar y evaluar el agente de soporte con los 10 casos, probarlo sin red con un guion, y comprobar que la tienda en TypeScript aplica la misma política que la de Python.

## Pasos

1. `cd ts && npm install` (una vez) y `npm run tipos && npm test`: tipos y 13 pruebas de la biblioteca y la tienda.
2. Lee [`herramientas.ts`](../../ts/neon/herramientas.ts) y [`tienda.ts`](../../ts/tienda/tienda.ts). Busca dónde se valida, dónde se confirma y dónde se cuentan los centavos.
3. Desde `ts/`: `node --import tsx --test ../13-typescript/proyecto-handson/soluciones/*.test.ts`. Son 4 pruebas: C02 con el token real, C04 (resultado bien, trayectoria mal), token inventado y política de confirmación.
4. `../../../ts/node_modules/.bin/tsx agente_tienda.ts C02 C04 C07` desde `soluciones/`: el agente con el modelo local.
5. Los 3 ejercicios: guardia de salida, límite por herramienta y cotizar.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `npm run tipos` | Sin salida (sin errores de tipos) |
| `npm test` (en `ts/`) | 13 pass |
| Pruebas del módulo y de los ejercicios | 7 pass |
| `agente_tienda.ts` | Una línea por caso con veredicto, motivo de parada, vueltas, llamadas y respuesta, y el total de aciertos |

Todo junto: `./verificar.sh`. Usa el modelo local en C02: unas 3 peticiones.

## Checklist

- [ ] Cada herramienta tiene un esquema de zod estricto; su tipo se infiere de él.
- [ ] `ejecutar` valida, confirma, ejecuta con tiempo máximo y envuelve el error con un tipo.
- [ ] El dinero se cuenta en centavos enteros.
- [ ] La política de TypeScript está comprobada contra la de Python.
- [ ] La confirmación de los efectos es una política en código, no un `() => true`.
- [ ] `tsc --noEmit` forma parte de las pruebas.
- [ ] Pruebo sin red con un guion que usa los datos reales que devuelve la tienda.
