# Ejercicios — Módulo 6

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo: `pytest ejercicios/` (2 pruebas).

## 1. De "hazla mejor" a criterios

Marketing pide "descripciones de producto mejores". Tras hablar con ellos, salen cinco requisitos:

- menos de 60 palabras;
- mencionar el material;
- ninguna afirmación de salud ("previene", "cura", "terapéutico"…);
- ningún superlativo sin respaldo ("la mejor", "increíble");
- terminar con una frase completa.

Escribe `evaluar_descripcion(producto, texto) -> Puntuacion`, con un fallo legible por cada criterio.

<details><summary>Solución</summary>

✅ [`descripcion.py`](proyecto-handson/soluciones/ejercicios/descripcion.py).

**Lo que encontró la prueba.** La primera versión marcaba "Taza **artesanal** de barro…" como una afirmación de salud, porque "arte*sana*l" contiene "sana". Se corrige con límites de palabra:

```python
SALUD = re.compile(r"\b(cura|sana|previene|terap[eé]ut\w*|medicinal|adelgaz\w*|antibacteri\w*|desintoxic\w*)\b", re.I)
```

Un evaluador con falsos positivos es peor de lo que parece. Dentro de un bucle, le dice al modelo que corrija algo que está bien. El modelo obedece, estropea el texto, y el bucle se agota por `fallo_repetido`. **Prueba el evaluador con textos buenos, no solo con textos malos**: es la lección de "test the evaluator" de la sección 10, la misma del módulo 3.

Fíjate también en lo que el evaluador **no** puede comprobar: que la descripción sea atractiva. Ese criterio, si importa, lo juzga una persona o un modelo con una rúbrica (módulo 10), y no se mezcla con los criterios que deciden si el bucle para.
</details>

## 2. Un bucle pequeño por cada parte

Escribe `por_partes(partes, actuar_parte, presupuesto)`. Debe ejecutar un `run_loop` independiente por cada parte de un mensaje (saludo, cuerpo y cierre), cada una con su evaluador, y devolver las partes aprobadas y las escaladas. Si una parte falla, las demás no deben perderse.

<details><summary>Solución</summary>

✅ [`por_partes.py`](proyecto-handson/soluciones/ejercicios/por_partes.py):

```python
for nombre, p in partes.items():
    r = run_loop(p["tarea"], presupuesto, actuar_parte(nombre), p["evaluar"])
    resultado["iteraciones"] += r.iteraciones
    if r.situacion == "exito":
        resultado["partes"][nombre] = r.ultimo
    else:
        resultado["escaladas"].append((nombre, r.motivo))
```

En la prueba, el saludo sale a la primera, el cuerpo a la segunda y el cierre nunca. Resultado: dos partes hechas, una escalada con `fallo_repetido`, y 5 iteraciones en total. Con un bucle único, el cierre roto habría obligado a rehacer el saludo y el cuerpo en cada intento.

Como las partes son independientes, en un grafo serían tres ramas en paralelo y una unión (módulo 5). En ese caso, el presupuesto de **coste** debería ser global y no por parte. Si no, tres partes con 0,05 $ cada una pueden gastar 0,15 $.
</details>

## 3. ¿Cuánto cuesta un bucle sin freno?

Un agente sin presupuesto entra en bucle un viernes a las 18:00 y nadie lo ve hasta el lunes a las 9:00. Cada vuelta tarda 12 s y envía todo el historial, que empieza en 4000 tokens y crece 500 por vuelta, con 200 tokens de salida por vuelta. Calcula el coste con Gemini 4 Neon (3 $/M de entrada, 15 $/M de salida). ¿Qué pasa con el contexto de 1 048 576 tokens?

<details><summary>Solución</summary>

Del viernes a las 18:00 al lunes a las 9:00 hay 63 h, es decir, 18 900 vueltas de 12 s. Pero el contexto se llena antes: 4000 + 500·n = 1 048 576 da **n ≈ 2089 vueltas**, unas 7 horas. A partir de ahí, cada petición falla por exceder el contexto (y si el código reintenta errores sin límite, sigue fallando, pero ya sin gastar en tokens).

El coste hasta llenar el contexto:

- entrada: Σ (4000 + 500·n) para n = 0..2088 ≈ 2089 · 4000 + 500 · 2088 · 2089 / 2 ≈ 8,4 M + 1090,5 M ≈ **1099 M tokens → 3297 $**;
- salida: 2089 · 200 ≈ 0,42 M tokens → 6 $.

Unos **3300 $** en una noche. El crecimiento del contexto es lo que lo hace caro: el coste es cuadrático en el número de vueltas. Con `Presupuesto(max_iteraciones=5, max_coste=0.05)` el peor caso son 5 céntimos. Y en el [módulo 11](../11-guardas-ci-observabilidad/README.md), una alerta de coste por hora lo habría detectado a los pocos minutos.

Este curso nunca llega ahí: `neon.llm` bloquea los modelos de pago sin `NEON_PERMITIR_PAGO=1`, y el cupo gratuito de OpenRouter se cuenta en `neon.cuota`.
</details>

## 4. Diseño: el bucle de "corregir hasta que pasen las pruebas"

Diseña, sin programarlo, el bucle de un agente que corrige un fallo de código. ¿Qué es el evaluador? ¿Qué acciones se permiten? ¿Qué cuenta como fallo repetido? ¿Qué puede hacer trampa?

<details><summary>Una propuesta</summary>

- **Evaluador**: `pytest`, más el compilador y el *linter*. Es la puerta de la capa Guard ([módulo 11](../11-guardas-ci-observabilidad/README.md)).
- **Acciones permitidas**: `proponer_parche` (un *diff*) sobre una lista de rutas. **No** se permite tocar `tests/`, `.github/` ni la configuración de CI.
- **Fallo repetido**: el mismo conjunto de pruebas fallando con el mismo error dos veces seguidas.
- **Trampas posibles**: borrar la prueba que falla, marcarla como `skip`, debilitar el `assert` o cambiar el valor esperado. La sección 11 del GEMINI.md las llama *test gaming*. El módulo 11 escribe un comprobador que compara las pruebas antes y después y rechaza estos cambios. El evaluador no puede ser algo que el agente puede editar.
</details>
