# Proyecto práctico — Módulo 2: herramientas estrechas y confirmación

Objetivo: entender el protocolo de llamadas a herramientas, el ejecutor (validar → confirmar → ejecutar → envolver) y por qué las herramientas estrechas son más seguras que una amplia.

## Pasos

1. Lee [`herramientas/neon/herramientas.py`](../../herramientas/neon/herramientas.py) (85 líneas) y [`herramientas/tienda/herramientas.py`](../../herramientas/tienda/herramientas.py).
2. `pytest test_02.py`: el protocolo, los errores tipados, la confirmación, la idempotencia y el tiempo máximo, con un modelo simulado.
3. Imprime el esquema de la escritura:
   ```bash
   python -c "from tienda import Tienda; from tienda.herramientas import herramientas; import json
   print(json.dumps([h.esquema() for h in herramientas(Tienda()) if h.nombre=='crear_reembolso'][0], ensure_ascii=False, indent=1))"
   ```
4. `python soporte.py C02`: el agente de verdad, y tú decides en la terminal. Prueba también `--no`, y `C04` (3200 MXN, por encima del umbral).
5. `TRAZA=/tmp/traza.jsonl python soporte.py C02 --si` y luego `cat /tmp/traza.jsonl`: busca el token y el email del cliente (deberían aparecer enmascarados).
6. `python amplia_vs_estrecha.py C02 C03 C08` (unos 5 min con el modelo local): compara con la tabla del README.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_02.py ejercicios/` | 9 passed |
| Esquema de `crear_reembolso` | `"additionalProperties": false`, 4 campos obligatorios |
| `soporte.py C02 --no` | La tienda no cambia: `efectos en la tienda: []` |
| `amplia_vs_estrecha.py C02` | La amplia va directa a `reembolsar` y pide confirmación; la estrecha empieza por `comprobar_elegibilidad` |

Todo junto: `./verificar.sh`. Usa el modelo local para un caso, unos 2 min.

## Checklist

- [ ] Sé explicar quién ejecuta una herramienta: el modelo la pide y mi código la ejecuta.
- [ ] Mis herramientas tienen esquema estricto, errores tipados, tiempo máximo y `traza_id`.
- [ ] Separo lecturas de escrituras; solo las escrituras caras o irreversibles piden confirmación.
- [ ] Las escrituras exigen una comprobación previa (token) y una clave de idempotencia.
- [ ] Importes y permisos los decide el servidor, nunca el modelo ni la descripción de la herramienta.
- [ ] Las trazas no guardan tokens ni datos personales.
