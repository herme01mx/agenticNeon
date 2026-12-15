# Proyecto práctico — Módulo 4: del agente al flujo

Objetivo: aplicar el árbol de decisión y comprobar, con el mismo modelo pequeño, cuánto cambia el resultado al pasar de un agente libre a un flujo fijo.

## Pasos

1. `python arbol.py`: el árbol con 4 escenarios. Añade uno tuyo a `ESCENARIOS`.
2. Lee [`flujo_reembolso.py`](soluciones/flujo_reembolso.py) (unas 80 líneas). Localiza dónde decide el modelo y dónde el código.
3. `pytest test_04.py ejercicios/`.
4. `python comparar.py` (5 peticiones al modelo local): el modelo extrae todo. Mira `extraído=` en la salida: cuando el flujo falla, ¿falla la extracción o la política?
5. `python comparar.py --hibrido`: el código extrae el pedido y el importe, y el modelo solo el motivo. Compara con el paso 4 y con la tabla del módulo 2.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_04.py ejercicios/` | 9 passed |
| `arbol.py` | "Reembolsos con política…" → `grafo con nodos deterministas + lecturas en paralelo + unión` |
| `comparar.py` | Varios `pedido_id: None` en `extraído=` (1 de 5 en el laboratorio) |
| `comparar.py --hibrido C02` | `decision=reembolsar`, reembolso de 899.00 creado |
| `comparar.py --hibrido C04` | `decision=escalar`, ningún reembolso creado |

Todo junto: `./verificar.sh`. Usa el modelo local para 2 casos, unos 2 min.

## Checklist

- [ ] Sé recorrer el árbol de decisión de la sección 2 y justificar cada pieza.
- [ ] Puedo explicar cuándo **no** hace falta un grafo.
- [ ] En mis flujos, el modelo entiende el lenguaje y el código decide el orden, los importes y los permisos.
- [ ] Lo que ya es un dato con formato fijo (identificadores, importes) lo extrae el código, no el modelo.
- [ ] Pongo un enrutador determinista antes del modelo, y cada camino es seguro por sí mismo.
- [ ] Sé qué significan Learn, Guard, Review y Score, y que Learn no es *fine-tuning*.
