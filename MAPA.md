# Mapa del repositorio

- Biblioteca del curso (agente, herramientas, grafo, bucle, contrato, equipo, skills, memoria, evaluación, puertas): `herramientas/neon/`
- La tienda de ejemplo (datos, política, herramientas, casos de evaluación, prompt): `herramientas/tienda/`
- Skills con divulgación progresiva: `herramientas/skills/`
- Pruebas de la biblioteca: `herramientas/pruebas/test_neon.py`
- Entorno y comandos: `herramientas/entorno.sh`, `herramientas/preparar_lab.sh`, `herramientas/verificar_todo.sh`
- Lo que imprime cada módulo al verificarse: `herramientas/esperado/`
- El documento de referencia: `GEMINI.md`
- Módulos: `NN-nombre/README.md` (teoría), `NN-nombre/ejercicios.md`, `NN-nombre/proyecto-handson/soluciones/` (código y `test_NN.py`)
- TypeScript: `ts/` (biblioteca en `ts/neon/`, tienda en `ts/tienda/`; los módulos 13 y 14 la importan desde `ts/neon/index.ts`)
- Proyecto final: calificador `15-proyecto-final/evaluacion/calificar.py`, casos ocultos `15-proyecto-final/evaluacion/ocultos.json`, referencias en `15-proyecto-final/referencia/`
- Plantillas para copiar (prompts, SKILL.md, caso, traspaso, checklist): `plantillas/`
- Examen de práctica y recursos: `EXAMEN.md`, `RECURSOS.md`

Antes de cambiar algo de `herramientas/neon/`, ejecuta `pytest herramientas/pruebas` y las pruebas de los módulos
que lo usan (`grep -rl "from neon.X" */proyecto-handson`).
