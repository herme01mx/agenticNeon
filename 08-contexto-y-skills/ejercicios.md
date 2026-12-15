# Ejercicios — Módulo 8

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo: `pytest ejercicios/` (3 pruebas).

## 1. Un revisor de skills

Escribe `revisar_skill(skill) -> list[str]`. Debe comprobar lo que pide la sección 8 y devolver un aviso legible por cada hueco:

- la descripción dice **cuándo** se aplica (empieza por "Úsala cuando…", "Úsala si…");
- la descripción cabe en el catálogo (≤ 300 caracteres), porque se carga siempre;
- el cuerpo tiene las secciones **Proceso**, **Límites**, **Validación** y **Cuándo parar**;
- cada `references/…` o `scripts/…` que menciona el cuerpo existe.

Pásalo por las tres skills del curso y por una skill mala que escribas tú en una carpeta temporal.

<details><summary>Solución</summary>

✅ [`revisar_skill.py`](proyecto-handson/soluciones/ejercicios/revisar_skill.py). Cada regla es una expresión regular o una comprobación de fichero, y cada aviso dice qué falta:

```python
SECCIONES = {"proceso": r"^##\s+Proceso", "límites": r"^##\s+L[ií]mites",
             "validación": r"^##\s+Validaci[oó]n", "cuándo parar": r"^##\s+Cu[aá]ndo parar"}
```

**Lo que encontró.** Al escribir este ejercicio, dos de las tres skills del curso (`envios` y `respuesta-al-cliente`) no lo pasaban. No tenían "Validación" ni "Cuándo parar", y hubo que reescribirlas. Es la utilidad de un revisor automático: las skills las escribe gente distinta en momentos distintos, y nadie revisa a mano la forma de cada una.

Lo que el revisor **no** comprueba es que las instrucciones sean correctas. "Si `elegible` es falso, crea el reembolso" pasa el revisor. Eso solo lo detecta la evaluación del módulo 10, con casos.
</details>

## 2. El mapa no miente

Escribe una prueba que lea [`MAPA.md`](../MAPA.md), extraiga cada ruta entre comillas invertidas y compruebe que existe en el curso. Ignora los patrones (`NN-…`) y las líneas de código.

<details><summary>Solución</summary>

✅ [`test_ejercicios.py`](proyecto-handson/soluciones/ejercicios/test_ejercicios.py), `test_2_el_mapa_no_miente`:

```python
rutas = [r for r in re.findall(r"`([^`\s]+)`", mapa) if "/" in r or r.endswith(".md")]
rutas = [r for r in rutas if "NN" not in r and not r.startswith("from ")]
assert len(rutas) >= 8
assert [r for r in rutas if not (CURSO / r).exists()] == []
```

El `>= 8` evita que la prueba pase en vacío: una expresión regular rota que no encuentre ninguna ruta daría "0 rutas que no existen". **Una prueba que pasa porque no comprueba nada es la trampa más común** (módulo 11).

Esta prueba falló de verdad mientras se escribía el curso. El mapa mencionaba `ts/` antes de que existiera esa carpeta. Así, el mapa se mantiene honesto solo: si alguien mueve una carpeta y no actualiza el mapa, CI se pone en rojo.
</details>

## 3. (Abierto) Una skill nueva, de principio a fin

Escribe `herramientas/skills/cambio-de-direccion/` para un cliente que quiere cambiar la dirección de un pedido que aún no ha salido. Necesita una descripción con "Úsala cuando…", las cuatro secciones y una referencia con los estados en los que se permite el cambio. Pásala por el revisor y añádela al catálogo. Comprueba con `contexto.py --estimar` cuánto crece el catálogo y cuánto el manual.

No hay herramienta de la tienda para cambiar direcciones. ¿Qué debe decir la sección "Cuándo parar" en ese caso? (Respuesta: que el agente no puede hacerlo, que lo explique y que pase el caso a una persona. Una skill no da permisos que las herramientas no tienen.)
