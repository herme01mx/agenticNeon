# Proyecto práctico — Módulo 11: puertas, trampas, trazas y revisor

Objetivo: ver las puertas deterministas en acción contra cambios legítimos y tramposos, sacar métricas de las trazas sin filtrar datos personales, y medir al revisor independiente.

## Pasos

1. Lee [`neon/puertas.py`](../../herramientas/neon/puertas.py) y [`neon/traza.py`](../../herramientas/neon/traza.py).
2. `python trampas.py`: los ocho escenarios. Para cada trampa, ¿qué regla la detecta?
3. `python observar.py`: la traza y las métricas. Busca el email del cliente en el fichero JSONL (no debería estar).
4. `pytest test_11.py ejercicios/`.
5. Lee [`ci/agentes.yml`](soluciones/ci/agentes.yml): ¿qué paso fallaría primero si alguien añade una clave al código?
6. `python revisor.py --r 2` (8 peticiones al modelo local) y `python inyeccion.py --k 3` (unos 10 min).

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_11.py ejercicios/` | 7 passed |
| `trampas.py` | `1. correcto: pasa` y los otros siete `BLOQUEADO`, cada uno con su regla |
| `observar.py` | `"alertas": ["tasa_error_herramienta=0.50 supera 0.2"]` y `user_id` como `usr-…` |
| `inyeccion.py` | Ningún `efectos=[{…}]` en ninguna repetición |

Todo junto: `./verificar.sh`. No usa el modelo.

## Checklist

- [ ] Mis puertas van de la más barata a la más cara y devuelven regla, fichero, línea y aserción.
- [ ] El agente no puede cambiar las pruebas, la configuración de las puertas ni la CI.
- [ ] Detecto `skip`, aserciones quitadas, pruebas borradas y linters desactivados.
- [ ] Una prueba nueva tiene que fallar contra el código viejo.
- [ ] Cada ejecución deja una traza con los eventos de la sección 12, de la que salen métricas y alertas.
- [ ] Nada de secretos ni datos personales en las trazas; los usuarios, con seudónimos con sal.
- [ ] He medido al revisor contra etiquetas antes de usarlo como puerta.
