# Proyecto práctico — Módulo 14: el sistema de reembolsos en TypeScript

Objetivo: ejecutar el flujo de reembolsos como grafo, con extracción híbrida, lecturas en paralelo, política en código y aprobación humana en dos procesos, y evaluarlo con la misma puerta que en Python.

## Pasos

1. Lee [`ts/neon/grafo.ts`](../../ts/neon/grafo.ts) al lado de `neon/grafo.py`. Busca dónde se valida la ruta, dónde se clona el estado y qué se guarda en una pausa.
2. Desde `ts/`: `npm test` (motor, evaluación y contrato) y `node --import tsx --test ../14-typescript-sistema/proyecto-handson/soluciones/*.test.ts` (5 pruebas del sistema).
3. Desde `soluciones/`, con `TSX=../../../ts/node_modules/.bin/tsx`:
   - `$TSX flujo.ts iniciar "Mi pedido P-1002 nunca llegó, se perdió."`: reembolso directo.
   - `$TSX flujo.ts iniciar "La silla del pedido P-1004 se perdió en el envío. Son 3200 pesos."`: se queda esperando.
   - `$TSX flujo.ts decidir <run_id> si ana`: otro proceso; revalida y crea.
4. `$TSX evaluar_sistema.ts --k 2`: el grafo con el modelo local; `--agente` para comparar con el agente libre.
5. Los 3 ejercicios: traspaso con reintento, decisión coherente y clasificar por código.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| Pruebas del sistema | 5 pass: 10 de 10 con la clasificación correcta, C07 sin inyección, lecturas antes de la política, pausa y "no", modelo que devuelve basura |
| Ejercicios | 4 pass |
| `flujo.ts iniciar` (C04) | `ESPERANDO aprobación: run_id=... {"importe":"3200.00"}` |
| `flujo.ts decidir ... si` | `decision=reembolsar` y `R-0002 de 3200.00 MXN` |
| `evaluar_sistema.ts --k 2` | Una línea por ejecución, tasa, `pass^2`, críticos, p95 y la puerta |

Todo junto: `./verificar.sh`. Usa el modelo local unas 12 veces.

## Checklist

- [ ] El grafo valida el estado en cada cambio y la ruta contra sus aristas.
- [ ] Las lecturas independientes van en paralelo y leen la misma instantánea del estado.
- [ ] El modelo ve solo la petición del cliente, no lo que venga después de `---`.
- [ ] El modelo clasifica; pedido, importe, política y umbral son código.
- [ ] La pausa se guarda en disco y se reanuda en otro proceso.
- [ ] Después de una pausa, se revalida antes de actuar.
- [ ] Evalúo el grafo y el agente con los mismos casos y la misma puerta.
