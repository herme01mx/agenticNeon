# Proyecto práctico — Módulo 8: divulgación progresiva con skills

Objetivo: medir cuánto contexto ahorra un catálogo de skills frente a un manual entero, ver si el modelo activa la skill correcta y, si no lo hace, mover esa decisión al código.

## Pasos

1. Lee la sección 8 del [GEMINI.md](../../GEMINI.md), [`neon/skills.py`](../../herramientas/neon/skills.py) y una skill completa: [`skills/reembolsos/`](../../herramientas/skills/reembolsos/).
2. `pytest test_08.py ejercicios/`: el catálogo es corto, las tres etapas, no se lee nada fuera de la skill, el nombre coincide con la carpeta, el revisor y el mapa.
3. `python contexto.py`: tokens del manual frente al catálogo, contados por el modelo local. Sin modelo: `--estimar`.
4. `python con_skills.py C02 C01`: ¿activa el modelo alguna skill? ¿Su respuesta concuerda con lo que devolvió `comprobar_elegibilidad`?
5. `python con_skills.py --por-codigo C02 C01`: la skill la elige el código. Compara.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_08.py ejercicios/` | 7 passed |
| `contexto.py` | El catálogo ocupa en torno al 13 % del manual (179 frente a 1347 tokens con llama3.2:3b) |
| `con_skills.py C02 C01` | Con 3B: `activadas=[]`. Anota si la respuesta contradice a la herramienta |
| `con_skills.py --por-codigo` | `activadas=['reembolsos (código)']` en C02 |

Todo junto: `./verificar.sh`. Usa el modelo local unas 6 veces.

## Checklist

- [ ] El prompt de sistema lleva un catálogo, no un manual.
- [ ] Cada descripción dice cuándo se aplica la skill, en menos de 300 caracteres.
- [ ] Cada skill tiene proceso, límites, validación y cuándo parar.
- [ ] Las referencias y scripts se cargan solo si hacen falta, y solo desde dentro de la skill.
- [ ] Mido si el modelo activa la skill correcta; si no, la elige el código.
- [ ] El repositorio tiene un mapa corto, y una prueba que comprueba que sus rutas existen.
