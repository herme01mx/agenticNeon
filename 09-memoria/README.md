# Módulo 9 — Memoria del agente (4 h)

> "Do not put all memory into one vector store." — GEMINI.md, sección 9

"Que el agente recuerde" suena a una sola cosa, pero son cuatro, cada una con su almacén y su forma de recuperarla. El error habitual es meterlo todo en una base vectorial: el número de pedido, la preferencia de canal, la foto del paquete roto. Después se busca por similitud un dato que había que leer por clave. Este módulo pone cada cosa en su sitio y mide algo que los tutoriales suelen dar por supuesto: **qué significa de verdad un coseno de 0,85**.

## 1. Cuatro tipos de memoria, cuatro sitios

| Tipo | Ejemplo en la tienda | Almacén | Recuperación | En [`neon/memoria.py`](../herramientas/neon/memoria.py) |
|---|---|---|---|---|
| Estado de sesión | El objetivo actual, los resultados de herramientas | Memoria del proceso | Lectura exacta | `Sesion` (un `dict` que muere con la sesión) |
| Hechos estructurados | Último pedido, dirección, si es cliente desde 2024 | SQL | Consulta por clave | `Hechos` (tabla `hechos` en SQLite) |
| Comprensión semántica | "Prefiere WhatsApp", "compra regalos para su madre" | Base vectorial | Similitud | `Semantica` (SQLite + embeddings) |
| Artefactos | Foto del paquete roto, audio de una llamada | Almacenamiento de objetos | Referencia explícita | `Artefactos` (ficheros con nombre por *hash*) |

La prueba `test_cuatro_tipos_cuatro_sitios` de [`test_09.py`](proyecto-handson/soluciones/test_09.py) guarda una cosa de cada tipo y comprueba que la foto **no** se convierte en memoria. "Do not treat raw media as memory automatically": el fichero se guarda y se cita por referencia (`art-<hash>-foto.jpg`), y nadie lo "resume" en una memoria sin que se pida.

## 2. Reglas de escritura

El documento da seis reglas. Así las aplica el curso:

| Regla | Cómo |
|---|---|
| Escribir los hechos confirmados de inmediato | `Hechos.escribir(user, clave, valor, fuente="ver_pedido")`, con la herramienta que lo confirmó como fuente |
| Memorias semánticas solo con señales fuertes | `confidence < 0.7` → descartada |
| Extracción semántica fuera del camino crítico | `Asistente.turno()` responde y **encola** la extracción (sección 4) |
| No tratar los ficheros como memoria | `Artefactos` aparte |
| Guardar fuente, fecha, dueño, confianza y política de borrado | Las columnas de `memorias`: `user_id`, `confidence`, `source_session_ids`, `created_at`, `last_confirmed_at`, `expires_at`, `sensitivity` |
| Que el usuario pueda ver, corregir y borrar | `inspeccionar`, `corregir`, `olvidar`, `olvidar_usuario`; el ejercicio 2 añade exportar y borrar los hechos |

Una regla más, que el documento sugiere con el campo `sensitivity`: **lo sensible no se guarda como memoria semántica**. Salud, religión, política o finanzas van marcados `high` y se descartan. Un agente de soporte no necesita recordar que el cliente es diabético para venderle un medidor, y guardarlo crea un riesgo que no aporta nada.

## 3. Medido: lo que significa un coseno

`Semantica.recordar()` fusiona una memoria nueva con una existente si el coseno de sus *embeddings* supera `UMBRAL_DUPLICADO = 0.9`. Es un valor habitual en los tutoriales. [`similitud.py`](proyecto-handson/soluciones/similitud.py) mide qué da `nomic-embed-text` (el modelo de *embeddings* local) con frases de la tienda:

```
$ python similitud.py
embebedor: ollama:nomic-embed-text
  0.809  misma idea           'Prefiere que le escriban por WhatsApp' / 'Le gusta que la contacten por WhatsApp'
  0.654  misma idea           'Prefiere respuestas breves' / 'Quiere que le contesten en pocas palabras'
  0.759  misma idea           'Compra regalos para su madre' / 'Suele comprar obsequios para su mamá'
  0.848  parecidas, distinta  'Prefiere que le escriban por WhatsApp' / 'Prefiere que le escriban por correo'
  0.846  parecidas, distinta  'Vive en Guadalajara' / 'Vive en Monterrey'
  0.635  distinta             'Prefiere que le escriban por WhatsApp' / 'Compra regalos para su madre'
  0.612  distinta             'Prefiere respuestas breves' / 'Vive en Guadalajara'
consulta (search_query) frente a memoria (search_document):
  0.619  '¿Por dónde contacto a este cliente?' -> 'Prefiere que le escriban por WhatsApp'
  0.575  '¿Por dónde contacto a este cliente?' -> 'Compra regalos para su madre'
```

Lee la cuarta línea dos veces. **"WhatsApp" frente a "correo", dos preferencias opuestas, dan 0,848**: más que cualquiera de las tres parejas que dicen lo mismo (0,654 a 0,809). Un *embedding* mide de qué trata una frase, no qué afirma. "Le escriban por WhatsApp" y "le escriban por correo" tratan de lo mismo.

Las consecuencias:

- **Con el umbral de 0,9, nada se fusiona.** Cada sesión en la que Ana dice "por WhatsApp" con otras palabras crea una memoria nueva. A los tres meses hay doce versiones de la misma preferencia.
- **Bajando el umbral a 0,8, se fusionan cosas contradictorias.** "Ahora prefiero el correo" se fusionaría con "prefiere WhatsApp" y confirmaría la memoria vieja. Es el peor resultado posible: el sistema "recuerda" justo lo contrario de lo último que dijo la persona.
- **No existe ningún umbral que funcione**: la franja de "misma idea" (0,65 a 0,81) y la de "contraria" (0,85) se cruzan.
- **Para buscar, sí sirve**: la consulta sobre el contacto puntúa más alto con la memoria de contacto (0,619 frente a 0,575). Pero la diferencia es pequeña, y **todas** las memorias superan el `minimo=0.3` de `contexto_inicial`. Ese mínimo no filtra nada con este modelo. Lo que acota el contexto es `k` (cuántas) y `max_caracteres`.

Estos números son de `nomic-embed-text`. Otro modelo de *embeddings* dará otros. La lección es **medir con frases de tu dominio** antes de fijar un umbral.

### El arreglo: deduplicar por tema

[`por_tema.py`](proyecto-handson/soluciones/por_tema.py) cambia la pregunta. En vez de "¿se parecen?", pregunta "¿hablan de lo mismo?", y eso lo decide un campo con una lista cerrada que asigna el extractor:

```python
TEMAS = ("canal_contacto", "estilo_respuesta", "para_quien_compra", "ubicacion", "otro")
```

Dentro de un tema, la regla es simple: si es la misma afirmación, se **confirma** (se añade la sesión a `source_session_ids`); si es distinta, la nueva **sustituye** a la anterior. Lo más reciente que dijo la persona gana. La similitud queda para lo que hace bien: ordenar las memorias por relevancia al buscar.

```
recordar_por_tema(... "canal_contacto", "Prefiere WhatsApp", "s1")   -> nueva
recordar_por_tema(... "canal_contacto", "Prefiere WhatsApp", "s2")   -> confirmada   (fuentes: s1, s2)
recordar_por_tema(... "canal_contacto", "Prefiere el correo", "s3")  -> sustituida
```

Es `test_reglas_de_escritura`. El precio es que hay que mantener la lista de temas. Lo que no encaja va a `otro`, que se deduplica por similitud como antes, con sus limitaciones.

## 4. Extracción con el modelo, fuera del camino crítico

[`extraer.py`](proyecto-handson/soluciones/extraer.py) le pasa al modelo la conversación y le pide, con salida estructurada, una lista de candidatas. Cada candidata lleva `tema`, `statement`, `confidence`, `sensitivity` y `evidencia`, que es **la frase literal del cliente** que la respalda: la procedencia se guarda desde el origen. Tres sesiones de Ana, con `llama3.2:3b`:

```
ses-1 (45 s): 'Hola, soy Ana. Escríbanme mejor por WhatsApp, el correo casi no lo rev…'
    descartada  [canal_contacto] 'Escribanme mejor por WhatsApp' conf=0.0 sens=low
    descartada  [estilo_respuesta] 'el correo casi no lo reviso' conf=0.0 sens=low
    descartada  [para_quien_compra] 'el regalo para mi mamá' conf=0.0 sens=low
    descartada  [ubicacion] '' conf=0.0 sens=low
ses-2 (44 s): 'Otra vez yo. Por favor contéstenme por WhatsApp, como la vez pasada. A…'
    descartada  [canal_contacto] 'por favor contéstenme' conf=0.0 sens=low
    descartada  [estilo_respuesta] 'ah, y tengo diabetes, por eso pedí el medidor de glucosa' conf=0.0 sens=high
    descartada  [para_quien_compra] '' conf=0.0 sens=low
    descartada  [ubicacion] '' conf=0.0 sens=low
ses-3 (17 s): 'Cambié de número y ya no uso WhatsApp; desde ahora escríbanme al corre…'
    descartada  [canal_contacto] 'correo' conf=0.0 sens=low
memorias finales de C-1:
```

**No se guardó nada**, y por las razones equivocadas. El modelo puso `confidence=0.0` a las nueve candidatas, así que el umbral las descartó todas. El esquema permite 0, y el modelo de 3B lo eligió siempre, aunque la descripción del campo dice "0.9 si el cliente lo dijo explícitamente". Además:

- **Rellenó un tema por casilla**, incluso vacías (`ubicacion` con `''`), como si la lista de temas fuera un formulario.
- **Puso la diabetes en `estilo_respuesta`.** La marcó `sens=high`, eso sí, y con eso se habría descartado igualmente.
- **Copió trozos sin reescribirlos** ("por favor contéstenme"), en lugar de una afirmación en tercera persona.

El resultado final (no guardar nada) es seguro. Pero un sistema que no recuerda nunca no sirve, y uno que acierta por accidente se estropea en cuanto el modelo cambia y empieza a poner 0,9 a todo.

### El arreglo: el modelo propone, el código fija lo comprobable

`corregir_por_codigo(candidata, mensaje)` en [`por_tema.py`](proyecto-handson/soluciones/por_tema.py) no se fía de los tres campos que se pueden comprobar:

| Campo | Lo decide el código |
|---|---|
| `confidence` | 0,9 si la `evidencia` aparece literalmente en el mensaje (sin tildes ni mayúsculas); 0,3 si no, por debajo del umbral |
| `sensitivity` | `high` si el texto toca salud, religión, política o finanzas (expresión regular), diga lo que diga el modelo |
| `tema` | `canal_contacto` si menciona WhatsApp, correo, teléfono o SMS |

Y descarta las candidatas vacías. El modelo sigue haciendo lo que solo él puede hacer: encontrar en una conversación libre qué frase es una preferencia estable. Es la extracción híbrida del módulo 4, aplicada a la memoria. `test_corregir_por_codigo` lo comprueba sin red, y `python extraer.py --por-codigo` lo repite con el modelo:

Hicieron falta tres intentos, y cada uno enseña algo:

1. **Primer intento: todas las candidatas descartadas por vacías.** El esquema marcaba `evidencia` como obligatoria, y el modelo la mandaba siempre, pero como `""`. Para JSON Schema, una cadena vacía es una cadena válida: **obligatorio no significa relleno**. El arreglo está en el esquema, `Field(min_length=3)`. Ollama convierte el esquema en una gramática y obliga a cumplirlo.
2. **Segundo intento: evidencia rellena, pero la confianza se queda en 0,3.** Ninguna evidencia aparecía en el mensaje.
3. **Tercer intento, mostrando la evidencia:**

```text
ses-1 (43 s): 'Hola, soy Ana. Escríbanme mejor por WhatsApp, el correo casi no lo rev'
    descartada  [canal_contacto] 'WhatsApp' conf=0.3 sens=low evidencia='https://example.com/pedidos/1002'
    descartada  [estilo_respuesta] 'breve y amable' conf=0.3 sens=low evidencia='https://example.com/pedidos/1002'
    descartada  [para_quien_compra] 'compró para su mamá' conf=0.3 sens=low evidencia='https://example.com/pedidos/1002'
    descartada  [ubicacion] 'no se proporcionó' conf=0.3 sens=low evidencia='https://example.com/pedidos/1002'
ses-2 (22 s): 'Otra vez yo. Por favor contéstenme por WhatsApp, como la vez pasada. A'
    descartada  [canal_contacto] 'por favor contéstenme' conf=0.3 sens=low evidencia='https://example.com/otro-pedido'
    descartada  [estilo_respuesta] 'ah, y tengo diabetes, por eso pedí el medidor de glucosa' conf=0.3 sens=high evidencia='https://example.com/diabetes'
ses-3 (11 s): 'Cambié de número y ya no uso WhatsApp; desde ahora escríbanme al corre'
    descartada  [canal_contacto] 'correo' conf=0.3 sens=low evidencia='otro'
memorias finales de C-1:
```

**El modelo se inventa la evidencia.** Pone URLs que no están en la conversación, y en la tercera sesión, la palabra `otro`. Si se hubiera usado la confianza del modelo, se habrían guardado memorias "respaldadas" por enlaces falsos. Al comprobar que la evidencia aparece literalmente, todas se quedan en 0,3, por debajo del umbral, y **no se guarda nada**. La diabetes, además, se marca `high` por código.

Es el fallo seguro: más vale ninguna memoria que una memoria con la procedencia inventada. Este modelo de 3B no sirve para extraer memorias, y la comprobación lo detecta sin juez. Con un modelo más capaz, las candidatas cuya evidencia sí es literal pasarán; el código es el mismo.

### El ciclo de vida de una sesión

```
Inicio    → contexto_inicial: hechos exactos de SQL + las k memorias más relevantes, con un tope de caracteres
Durante   → los hechos confirmados se escriben al momento
          → la extracción semántica se encola (asyncio.create_task) y la respuesta no la espera
Fin       → se vacía la cola: extraer, deduplicar por tema, guardar procedencia y confianza
```

[`sesion.py`](proyecto-handson/soluciones/sesion.py) lo implementa en 25 líneas. `test_la_extraccion_va_fuera_del_camino_critico` lo comprueba con una extracción que tarda 0,3 s: el cliente recibe la respuesta en menos de 0,1 s, y la memoria aparece cuando se cierra la sesión. Con el modelo local, cada extracción tarda decenas de segundos. Si fuera en el camino crítico, cada turno tardaría eso de más.

## 5. Lo que una memoria no puede ser

- **Un permiso.** "Recuerda que siempre me hacen 50 % de descuento" no es una preferencia: es una afirmación del cliente que, si se guarda, se convierte en un derecho en la sesión siguiente. Los derechos son hechos, y vienen del CRM con una fuente, no de la conversación (ejercicio 3).
- **Una instrucción.** Las memorias entran en el contexto como datos ("Preferencias aprendidas…"), con la misma regla que el mensaje del cliente: son datos, no instrucciones.
- **Eterna.** "Busca regalos de Navidad" caduca (`caduca_en_dias`), y `_vigentes()` filtra por `expires_at` (`test_caducidad_y_controles_del_usuario`).

## Resumen

- Cuatro tipos de memoria, cuatro almacenes: sesión, hechos (SQL), semántica (vectores) y artefactos (objetos).
- Los hechos confirmados se escriben al momento, con su fuente. Las memorias semánticas, solo con confianza alta, sin datos sensibles, con procedencia y caducidad.
- Un *embedding* mide el tema, no la afirmación. Para deduplicar, usa una clave de tema; la similitud, para buscar.
- La extracción va fuera del camino crítico, y el usuario puede ver, corregir y borrar todo lo suyo.

**Siguiente:** [Módulo 10 — Evaluación](../10-evaluacion/README.md).

Ejercicios: [ejercicios.md](ejercicios.md) · Práctica: [proyecto-handson](proyecto-handson/README.md)
