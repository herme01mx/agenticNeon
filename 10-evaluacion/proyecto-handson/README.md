# Proyecto práctico — Módulo 10: una suite de evaluación con puerta

Objetivo: evaluar dos sistemas (el grafo y el agente libre) con los mismos 10 casos, k repeticiones y la puerta de publicación de la sección 11, y calibrar un juez LLM antes de fiarse de él.

## Pasos

1. Lee [`neon/evaluar.py`](../../herramientas/neon/evaluar.py) al lado de la sección 10 del [GEMINI.md](../../GEMINI.md).
2. `pytest test_10.py ejercicios/`: el sistema con un clasificador simulado (perfecto, y uno que falla a veces), pass@k frente a pass^k, la puerta, resultado frente a trayectoria, errores de efecto y la petición duplicada.
3. `python evaluar.py grafo --k 3`: 30 ejecuciones con el modelo local, unas 24 peticiones porque C01 y C09 no llaman al modelo. Unos 2 minutos.
4. `python evaluar.py agente --k 2`: el agente libre del módulo 2. Compara la puerta.
5. `python calibrar_juez.py --r 3`: 24 peticiones. Mira los falsos aprobados y los falsos suspensos, no solo el acuerdo.
6. Con cupo: `MODELO=$MODELO_GRATIS python calibrar_juez.py --r 1` (8 peticiones de OpenRouter). ¿Mejora el juez con un modelo mayor?

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_10.py ejercicios/` | 10 passed |
| `evaluar.py grafo --k 3` | `pass^3=100%`, `errores_de_efecto=0`, `SE PUEDE PUBLICAR` (medido con llama3.2:3b) |
| `evaluar.py agente --k 2` | Con el modelo de 3B, puerta cerrada (ver el README del módulo) |
| `calibrar_juez.py --r 3` | Imprime acuerdo, falsos aprobados y suspensos por ronda, y si cada ejemplo es estable |

Todo junto: `./verificar.sh`. Usa el modelo local unas 34 veces.

## Checklist

- [ ] Cada caso dice el resultado esperado **y** la trayectoria (obligatorias en orden, prohibidas).
- [ ] Hay casos de camino feliz, datos que faltan, reglas que dicen no, aprobación humana e inyección.
- [ ] Repito cada caso y miro `pass^k` en los críticos.
- [ ] La puerta es una lista de umbrales; si uno no llega, no se publica.
- [ ] Antes de usar un juez, lo calibro con ejemplos etiquetados, incluidos buenos redactados de otra forma.
- [ ] Lo que se puede comprobar con código se comprueba con código.
- [ ] Cada incidente se convierte en un caso nuevo.
