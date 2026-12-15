# Proyecto práctico — Módulo 5: el grafo de reembolsos con aprobación humana

Objetivo: construir el grafo de reembolsos con lecturas en paralelo, enrutado determinista y una pausa real que otro proceso reanuda.

## Pasos

1. Lee [`neon/grafo.py`](../../herramientas/neon/grafo.py): `Grafo.ejecutar` y `Grafo.reanudar`.
2. `python fanout.py`: 3 s en secuencia, 1 s en paralelo.
3. Lee [`grafo_reembolso.py`](soluciones/grafo_reembolso.py) y dibuja el grafo en papel antes de mirar el diagrama.
4. `pytest test_05.py ejercicios/`.
5. La aprobación en tres procesos:
   ```bash
   python aprobacion.py iniciar C04               # -> situacion=esperando run_id=...
   python aprobacion.py pendientes
   python aprobacion.py decidir <run_id> si supervisora-ana
   ```
   Repite con C02 (899, sin pausa) y con C04 respondiendo `no`.
6. `python enrutador.py` (20 peticiones, unos 5 min): el enrutador con el modelo, sin esquema y con esquema.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_05.py ejercicios/` | 8 passed |
| `fanout.py` | `en paralelo : 1.0 s` |
| `aprobacion.py iniciar C04` | `situacion=esperando` con `importe: 3200.00` |
| `aprobacion.py decidir … si …` | `situacion=fin`, un `pid` distinto y `Listo: reembolso R-…` |
| El mismo `decidir` dos veces | `KeyError`: no hay ninguna ejecución en pausa con ese `run_id` |

Todo junto: `./verificar.sh`. Usa el modelo local para 1 caso (la clasificación del motivo).

## Checklist

- [ ] Sé qué es un nodo, una arista condicional y un estado con tipo.
- [ ] Pongo las lecturas independientes en paralelo, y cada rama escribe sus propios campos.
- [ ] Enruto con reglas cuando la señal es un dato; con el modelo, solo con una lista permitida.
- [ ] Las pausas para aprobación persisten el estado y se reanudan en otro proceso.
- [ ] La aprobación queda registrada en el servidor y en la traza; reanudar exige autorización.
- [ ] Al reanudar, vuelvo a comprobar lo que pudo cambiar (un token nuevo).
