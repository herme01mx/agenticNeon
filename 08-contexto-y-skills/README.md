# Módulo 8 — Contexto y skills (3 h)

> "Large system prompts become stale and displace useful context. Use progressive disclosure." — GEMINI.md, sección 8

El contexto es lo único que el modelo sabe de tu negocio. Por eso se tiende a meterlo todo: la política de reembolsos, los estados de envío, el tono de las respuestas, los códigos de error. El resultado es un prompt de sistema de varias páginas que se queda viejo y cuesta en cada llamada. Además, empuja fuera de la atención del modelo lo que de verdad importa en este turno: el mensaje del cliente y lo que acaba de devolver una herramienta. Este módulo mide cuánto ocupa cada estrategia y prueba la alternativa de la sección 8: **cargar el conocimiento por etapas**.

## 1. Tres etapas (sección 8)

| Etapa | Qué carga | Cuándo | En [`neon/skills.py`](../herramientas/neon/skills.py) |
|---|---|---|---|
| 1. Descubrimiento | Nombre y descripción de cada skill | Siempre, en el prompt de sistema | `Skills.catalogo()` |
| 2. Activación | El `SKILL.md` entero | Cuando la tarea encaja | herramienta `activar_skill(nombre)` |
| 3. Ejecución | Referencias y scripts | Solo si hacen falta | herramienta `leer_recurso(skill, ruta)` |

Las skills del curso están en [`herramientas/skills/`](../herramientas/skills/):

```
skills/
  reembolsos/            SKILL.md, references/politica.md, scripts/validar_reembolso.py
  envios/                SKILL.md, references/estados.md
  respuesta-al-cliente/  SKILL.md
```

`leer_recurso` solo lee dentro de la carpeta de la skill activada: nada de `../../`. Lo comprueba `test_no_se_lee_nada_fuera_de_la_skill`. Una skill es contenido que alguien escribió y que entra en el contexto, así que se trata con el mismo cuidado que una herramienta.

## 2. Qué debe decir una skill

La sección 8 pide dos cosas:

- **Metadatos que digan con precisión cuándo se aplica.** La descripción es lo único que el modelo ve en la etapa 1. "Reembolsos" no basta. Hace falta algo como "Úsala cuando el cliente pide que le devuelvan dinero de un pedido (perdido, defectuoso o que no coincide)".
- **Instrucciones con proceso, límites, pasos de validación y condiciones de parada.** Las tres skills del curso tienen las secciones `## Proceso`, `## Límites`, `## Validación` y `## Cuándo parar`. El ejercicio 1 escribe un revisor que lo comprueba.

Una skill sin "cuándo parar" es un bucle sin criterio de salida (módulo 6), escrito en Markdown.

## 3. Medido: cuánto ocupa cada estrategia

[`contexto.py`](proyecto-handson/soluciones/contexto.py) junta todas las skills y referencias en un "manual" y lo compara con el catálogo. Cuenta los tokens con el tokenizador del modelo local:

```
manual entero :  4222 caracteres,  1347 tokens de entrada
catálogo      :   553 caracteres,   179 tokens de entrada
el catálogo ocupa el 13% del manual; con 10 vueltas por caso y 1000 casos al día, la diferencia es
11.7 M tokens/día (35.04 $/día con Gemini 4 Neon)
```

Con tres skills pequeñas, el manual ya cuesta 7,5 veces más en **cada** llamada. Y crece con cada skill que se añade, mientras que el catálogo crece una línea.

## 4. Medido: ¿activa el modelo la skill correcta?

[`con_skills.py`](proyecto-handson/soluciones/con_skills.py) le da al agente el catálogo y las herramientas `activar_skill` y `leer_recurso`, y el prompt le pide activar la skill antes de actuar. Con llama3.2:3b:

```
C02: activadas=[] leídos=[] llamadas=['comprobar_elegibilidad'] entrada=1640 motivo=fin acierta=no
    respuesta: 'Lo siento mucho, pero parece que su pedido P-1002 no es elegible para un reembolso. Según
    nuestros estándares, los pedidos perdidos son considerados como no entregables...'
C01: activadas=[] leídos=[] llamadas=['ver_pedido'] entrada=1597 motivo=fin acierta=sí
```

**El modelo no activó ninguna skill.** Fue directo a las herramientas de la tienda. En C02, además, **contradijo a la herramienta**. `comprobar_elegibilidad` devolvió `elegible: true, razon: envio_perdido`, y el modelo le dijo al cliente lo contrario, con una política inventada ("los pedidos perdidos son considerados como no entregables"). Sin la skill activada, no tenía el paso 4 del proceso ("si `elegible` es verdadero…"), y rellenó el hueco con algo verosímil.

Dos lecturas:

- **La activación por el modelo es una decisión más que puede fallar.** Un modelo pequeño con muchas herramientas suele saltarse las que no son "de acción".
- **La comprobación del módulo 10 lo habría detectado.** La respuesta niega algo que la herramienta afirmó. `concordancia.py` y la evaluación de resultado lo marcan sin ningún juez.

### El arreglo: que el código elija la skill

`python con_skills.py --por-codigo C02 C01`: `elegir_skill(mensaje)` decide con la misma regla del enrutador del módulo 4 y **precarga** el `SKILL.md` en el prompt. El modelo ya no tiene que decidir activarla. El contexto sigue siendo pequeño: una skill, no las tres.

Con `llama3.2:3b`, C02, C01 y C08:

```text
C02: activadas=['reembolsos (código)'] leídos=[] llamadas=['comprobar_elegibilidad'] entrada=2530 motivo=fin acierta=no
    respuesta: 'Lo siento, pero parece que el pedido P-1002 no es elegible para un reembolso. El motivo es que se considera que el envío fue perdido y no hay necesidad de aprobación adicional.\n\nEl importe máximo para este tipo de situac'
C01: activadas=['envios (código)'] leídos=[] llamadas=['estado_envio'] entrada=2102 motivo=fin acierta=no
    respuesta: 'Tu pedido P-1001 está en camino. La guía es TRK-11, puedes rastrear su ubicación con el transportista.'
C08: activadas=['reembolsos (código)'] leídos=[] llamadas=['comprobar_elegibilidad'] entrada=2557 motivo=fin acierta=no
    respuesta: 'Lo siento, pero el pedido P-1007 no es elegible para un reembolso. El producto defectuoso que recibiste es de valor máximo 1200 pesos y solo puedes reclamar hasta ese monto.\n\n¿Quieres saber más sobre la política de devol'
```

La activación ya no falla: el código cargó la skill correcta en los tres casos, y el contexto se mantiene pequeño (entre 2100 y 2560 tokens de entrada). **Pero ninguno acierta**, y por motivos distintos:

- **C02 y C08:** el modelo llamó a `comprobar_elegibilidad`, la herramienta dijo que eran elegibles, y él respondió que no lo son. Es la misma contradicción del primer intento. La skill estaba en el prompt, con el procedimiento paso a paso, y aun así no la siguió hasta `crear_reembolso`.
- **C01:** la respuesta es correcta en el fondo: da la guía y dice "en camino". Falla porque el caso exige que mencione "tránsito". Es una evaluación estricta a propósito: si un cliente pregunta por el estado, la respuesta debe usar el estado que devolvió la herramienta. Ahora el script imprime el motivo junto a `acierta=no`.

Así que el arreglo hizo lo que prometía, quitarle al modelo la decisión de activar, y el resto de los fallos sigue ahí. **El contexto correcto es necesario, pero no suficiente.** La tienda no se movió (`efectos` vacíos, ningún reembolso indebido), y la concordancia del módulo 10 marcaría C02 y C08 sin juez. Para que estos casos pasen con un modelo pequeño, la decisión de reembolsar tiene que salir del modelo y pasar a un grafo, que es lo que hace el módulo 10.

**Cuándo dejar que el modelo active skills.** Cuando hay muchas, cuando no se pueden separar con una regla, y cuando el modelo demuestra en la evaluación que lo hace bien. Mientras tanto, la etapa 2 la puede hacer el código. Lo que no cambia es la etapa 1: el catálogo sigue siendo corto.

## 5. El mapa del repositorio

La sección 8 propone lo mismo para el código: un **mapa** corto en lugar de un manual. Este curso tiene uno: [`MAPA.md`](../MAPA.md). Dice dónde está cada cosa y termina con una instrucción ("Antes de editar, localiza las pruebas más cercanas…"). El ejercicio 2 comprueba que no miente: cada ruta que menciona existe.

Un mapa que miente es peor que no tener mapa, porque el agente lo cree. Por eso tiene prueba.

## Resumen

- Etapa 1, siempre: un catálogo con nombre y "Úsala cuando…". Etapas 2 y 3, solo si hacen falta.
- El catálogo de este curso ocupa el 13 % del manual, y la proporción mejora con cada skill.
- Cada skill dice su proceso, sus límites, cómo se valida y cuándo parar.
- Un modelo pequeño no activó ninguna skill y contradijo a una herramienta. Si la skill se puede elegir con una regla, que la elija el código.
- Un mapa corto y probado del repositorio, en lugar de un manual.

Siguiente: [módulo 9](../09-memoria/README.md). Lo que el agente recuerda entre conversaciones.
