# Proyecto práctico — Módulo 12: el sistema en Google ADK

Objetivo: pasar las herramientas, el agente y el grafo de reembolsos a ADK 2.16 sin mover las reglas del negocio, y reanudar una aprobación humana en otro proceso.

## Pasos

1. Lee [`adaptador.py`](soluciones/adaptador.py) y comprueba qué se conserva de `Herramienta`: validación, errores y tiempo máximo.
2. `pytest test_12.py ejercicios/`: grafo con abanico y unión, pausa y reanudación con otro `Runner`, el "no" humano, rechazo y datos que faltan, adaptador, confirmación de ADK, guardia y resumen de eventos. Todo con modelos de guion.
3. `python agente_adk.py C01 C02`: el agente con LiteLLM y el modelo local.
4. `python grafo_adk.py iniciar C04` y, con el JSON que imprime, `python grafo_adk.py decidir '<json>' si`. Son dos procesos distintos; mira los `pid`.
5. Repite el paso 4 con `no` y comprueba que no hay reembolso.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_12.py ejercicios/` | 9 passed |
| `agente_adk.py C01 C02` | Una línea por caso con llamadas, efectos y `acierta` |
| `grafo_adk.py iniciar C04` | `esperando: {...}` sin efectos |
| `grafo_adk.py decidir ... si` | Otro `pid`; `final: {"decision": "reembolsar", ... "importe": "3200.00" ...}` |

Todo junto: `./verificar.sh`. Usa el modelo local 1 vez (extraer el motivo de C04).

## Checklist

- [ ] Las herramientas pasan a ADK con un adaptador que conserva validación, errores tipados y tiempo máximo.
- [ ] Las herramientas con efectos usan `require_confirmation`.
- [ ] La política y las reglas del servidor siguen fuera del framework.
- [ ] Sé qué recibe un nodo al reanudar (`rerun_on_resume=False`) y guardo en `ctx.state` lo que necesito después.
- [ ] La sesión vive en una base de datos y se reanuda en otro proceso.
- [ ] Las guardias van en callbacks; lo que debe sobrevivir a una pausa va en el estado.
- [ ] La evaluación lee los eventos de ADK con mi propio resumen, sin depender de su forma interna.
