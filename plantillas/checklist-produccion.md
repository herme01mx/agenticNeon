# Lista de comprobación de producción (GEMINI.md, sección 18)

Traducida y con el módulo donde se trabaja cada punto.

## Arquitectura
- [ ] Cada llamada al modelo tiene una razón clara para existir. (4)
- [ ] Las reglas exactas están en código. (0, 4)
- [ ] El orden obligatorio lo impone un flujo. (4, 5)
- [ ] Las operaciones en paralelo son de verdad independientes. (5)
- [ ] Cada agente tiene una frontera de responsabilidad clara. (7)

## Herramientas y seguridad
- [ ] Entradas y salidas de las herramientas tienen esquema. (2)
- [ ] Lectura y escritura están separadas. (2)
- [ ] Los efectos exigen confirmación y son idempotentes. (2)
- [ ] La autorización se comprueba en el servidor. (2, 4)
- [ ] El modelo no ve los secretos, y no aparecen en los registros. (11)
- [ ] El agente no puede cambiar sus propias puertas. (11)

## Bucles
- [ ] Hay presupuesto de iteraciones, tiempo, tokens y coste. (6)
- [ ] El éxito se puede comprobar objetivamente. (6)
- [ ] Los fallos repetidos paran el bucle. (6)
- [ ] Se puede escalar a una persona. (5, 6)

## Memoria
- [ ] Estado de sesión, hechos, memoria semántica y artefactos están separados. (9)
- [ ] Las memorias llevan procedencia y confianza. (9)
- [ ] La extracción semántica no bloquea el camino en vivo. (9)
- [ ] Hay caducidad, corrección y borrado. (9)

## Evaluación
- [ ] Se prueban el resultado y la trayectoria. (10)
- [ ] Se cubren la elección de herramienta, los argumentos y el orden. (10)
- [ ] Hay casos de varios turnos y de traspasos. (7, 10)
- [ ] Los evaluadores se prueban con ejemplos etiquetados. (10)
- [ ] Los casos críticos se repiten. (10)
- [ ] Las regresiones bloquean la publicación. (10, 11)

## Observabilidad
- [ ] Cada ejecución tiene una traza. (11)
- [ ] Se registran las versiones del modelo, del prompt y de las herramientas. (11)
- [ ] Se vigilan la tasa de aciertos, el p95 de latencia y el coste. (11)
- [ ] Los incidentes se convierten en casos de regresión. (10, 15)
