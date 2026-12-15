# Proyecto práctico — Módulo 9: memoria en su sitio

Objetivo: guardar cada tipo de memoria en su almacén, calibrar los *embeddings* con frases reales, deduplicar por tema y sacar la extracción del camino crítico.

## Pasos

1. Lee [`neon/memoria.py`](../../herramientas/neon/memoria.py).
2. `pytest test_09.py ejercicios/`.
3. `python similitud.py` (necesita `nomic-embed-text` en Ollama; tarda unos segundos): mira la cuarta línea.
4. Lee [`por_tema.py`](soluciones/por_tema.py) y explica con tus palabras por qué no basta un umbral de coseno.
5. `python extraer.py` (3 peticiones al modelo local, unos 3 min): ¿qué extrajo el modelo de cada sesión? ¿Descartó la diabetes? ¿Sustituyó WhatsApp por correo en la tercera? Mira la `conf` de cada candidata.
6. `python extraer.py --por-codigo`: lo mismo, con `corregir_por_codigo` fijando confianza, sensibilidad y tema. Compara.
7. Lee [`sesion.py`](soluciones/sesion.py) y la prueba `test_la_extraccion_va_fuera_del_camino_critico`.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_09.py ejercicios/` | 8 passed |
| `similitud.py` | "WhatsApp / correo" puntúa más alto que las paráfrasis |
| `extraer.py` | Ninguna memoria `sensitivity=high` guardada; con llama3.2:3b, `conf=0.0` en todas y nada guardado. Con `--por-codigo`, la evidencia inventada deja `conf=0.3` y tampoco se guarda nada |
| `extraer.py --por-codigo` | Ninguna memoria `sensitivity=high` guardada; al final, como mucho una memoria de `canal_contacto` |

Todo junto: `./verificar.sh`. Usa `nomic-embed-text`; las extracciones con el modelo local (pasos 5 y 6) se ejecutan a mano.

## Checklist

- [ ] Sé qué va en sesión, en hechos, en memoria semántica y en artefactos.
- [ ] Los hechos llevan fuente; las memorias, confianza, procedencia, dueño y caducidad.
- [ ] No guardo datos sensibles como memoria semántica.
- [ ] He medido mis *embeddings* con frases de mi dominio antes de fijar un umbral.
- [ ] Deduplico por tema, y uso la similitud para buscar.
- [ ] La extracción no retrasa la respuesta.
- [ ] El usuario puede ver y borrar todo lo suyo, y ninguna memoria concede permisos.
