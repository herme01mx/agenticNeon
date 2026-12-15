# Proyecto práctico — Módulo 7: un equipo con traspasos validados

Objetivo: montar un coordinador en código con dos especialistas que tienen herramientas separadas, pasar entre ellos un traspaso validado con hechos respaldados, y medir la delegación y la transferencia de hechos.

## Pasos

1. Lee la sección 7 del [GEMINI.md](../../GEMINI.md) y [`neon/equipo.py`](../../herramientas/neon/equipo.py): `Traspaso`, `Especialista.atender` y `hechos_respaldados`.
2. `pytest test_07.py ejercicios/`: herramientas separadas, coordinador como regla, validación del traspaso, cadena completa con un modelo simulado y reintento de un traspaso inválido.
3. `python equipo_tienda.py C02 C04 C08`: el equipo con el modelo local. Mira la ruta, cada traspaso, sus `respaldados` y los reintentos.
4. Cambia `reintentos=1` a `reintentos=0` en `coordinar` y vuelve a ejecutarlo. Compara cuántos traspasos llegan.
5. Ejercicio 1: etiqueta a mano los 10 casos y mide la regla del coordinador.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_07.py ejercicios/` | 7 passed |
| `equipo_tienda.py` | Cada caso termina con una ruta, traspasos con `respaldados`, o `TRASPASO RECHAZADO` con el error. Nunca un efecto sin un traspaso válido |
| Delegación (ejercicio 1) | La regla original acierta 7 de 10; la v2, 10 de 10 |

Todo junto: `./verificar.sh`. Usa el modelo local para C02: entre 2 y 8 peticiones.

## Checklist

- [ ] Cada especialista tiene sus propias herramientas; la frontera no está solo en el prompt.
- [ ] El coordinador es código, o tengo una razón medida para que sea un modelo.
- [ ] Entre especialistas pasa un traspaso con esquema estricto, no un resumen.
- [ ] Cada hecho del traspaso está respaldado por un resultado de herramienta.
- [ ] Un traspaso inválido se pide otra vez una sola vez, con el error y el esquema; después, se escala.
- [ ] Mido la delegación contra una etiqueta humana, con mensajes que no usé para escribir la regla.
- [ ] Compruebo que las actualizaciones del cliente llegan al siguiente especialista.
