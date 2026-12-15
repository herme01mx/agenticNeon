# Proyecto práctico — Módulo 3: el agente por contrato

Objetivo: hacer que el modelo declare su decisión en el JSON de la sección 14, validarlo en la aplicación y medir cuánto ayuda la decodificación restringida.

## Pasos

1. Lee `SISTEMA_CONTRATO` en [`decision.py`](soluciones/decision.py) y compáralo con la sección 14 del [GEMINI.md](../../GEMINI.md).
2. Lee [`neon/contrato.py`](../../herramientas/neon/contrato.py): `Decision`, `validar_decision`, `Revision` y `revisar`.
3. `pytest test_03.py ejercicios/`.
4. `python primera_decision.py` (20 peticiones al modelo local, unos 10 min): ¿cuántas primeras decisiones cumplen el contrato sin esquema y con esquema?
5. `python por_contrato.py C01 C02` (unos 5 min): el agente completo, solo con el contrato y con la comprobación de coherencia.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_03.py ejercicios/` | 8 passed |
| `primera_decision.py` | Con esquema, más decisiones válidas que sin esquema (la tabla del README) |
| `por_contrato.py C01` | Solo con el contrato termina sin llamar a ninguna herramienta; con coherencia, el modelo recibe el rechazo y tiene que corregirse |

Todo junto: `./verificar.sh`. Usa el modelo local para 2 casos, unos 3 min.

## Checklist

- [ ] Mi *prompt* de sistema tiene rol, objetivo, reglas y contrato de salida.
- [ ] Para cada regla sé si la garantiza el código o solo la pide el *prompt*.
- [ ] Valido el contrato en la aplicación: tipo, coherencia y acciones permitidas.
- [ ] Cuando rechazo una decisión, le explico al modelo por qué; no la "arreglo" yo.
- [ ] Uso decodificación restringida cuando el proveedor la ofrece, y sigo validando.
- [ ] El revisor independiente recibe un contexto nuevo.
