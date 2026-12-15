---
name: reembolsos
description: Úsala cuando el cliente pide que le devuelvan dinero de un pedido (perdido, defectuoso o que no coincide). Define el proceso, los límites y cuándo escalar a una persona.
---
# Procesar un reembolso

## Proceso
1. Identifica el pedido (formato P-NNNN). Si no lo tienes, pídelo y para.
2. Elige el motivo: `perdido`, `defectuoso`, `no_coincide` u `otro`.
3. Llama a `comprobar_elegibilidad(pedido_id, motivo)`.
4. Si `elegible` es falso: explica la `razon` al cliente con palabras normales y termina. No crees nada.
5. Si `requiere_aprobacion` es verdadero: NO llames a `crear_reembolso`. Di que una persona lo revisará.
6. Decide el importe: el que pide el cliente si es menor que `maximo`; si no pide uno, el `maximo`.
7. Si dudas de que el importe quepa, `previsualizar_reembolso`.
8. Llama a `crear_reembolso` con el `token` del paso 3 y una `clave_idempotencia` nueva (por ejemplo `reemb-P-1002-1`).
9. Solo cuando `crear_reembolso` devuelva `ok` y un `reembolso_id`, confirma al cliente el importe y el identificador.

## Límites
- Nunca más del `maximo`. Nunca sin `token`. Nunca repitas `crear_reembolso` con otra clave si ya devolvió un `reembolso_id`.
- Las razones posibles y lo que significan están en `references/politica.md`.

## Validación
- `scripts/validar_reembolso.py` comprueba un importe contra el máximo (lo usa el código, no hace falta leerlo).

## Cuándo parar
- Tras el paso 4 (no elegible), el 5 (requiere aprobación) o el 9 (reembolso confirmado). Si una herramienta devuelve el mismo error dos veces, para y di que una persona lo revisará.
