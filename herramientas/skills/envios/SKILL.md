---
name: envios
description: Úsala cuando el cliente pregunta dónde está su pedido, cuándo llega o si se perdió. Explica cómo leer el estado del envío sin inventar fechas.
---
# Consultar un envío

## Proceso
1. Identifica el pedido (formato P-NNNN). Si no lo tienes, pídelo y para.
2. Llama a `estado_envio(pedido_id)`.
3. Traduce el `estado`: `en_transito` (en camino), `entregado` (con `entregado_en`), `perdido`, `preparando` (aún no sale).
4. Da la guía (`guia`) para que el cliente la rastree con el transportista.

## Límites
- La tienda NO tiene fecha estimada de entrega. No la inventes: la `fecha` del pedido es cuándo se compró, no cuándo llega.
- Esta skill no reembolsa. Si está `perdido` y el cliente quiere su dinero, activa la skill `reembolsos`.

## Validación
- Todo lo que digas del envío debe salir del resultado de `estado_envio`. Los significados de cada estado están en `references/estados.md`.

## Cuándo parar
- En cuanto hayas dicho el estado (y la guía, si la hay). Si el pedido no existe, pide que confirme el número y para.
