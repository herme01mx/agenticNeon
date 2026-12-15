# Examen de práctica

40 preguntas, entre 2 y 3 por módulo. La mayoría tiene una sola respuesta correcta. Las marcadas con ✍️ son de respuesta corta. La respuesta está plegada, con el módulo donde se explica.

Cómo usarlo: responde sin mirar y cuenta los aciertos. Con 32 o más (80 %), pasa al [proyecto final](15-proyecto-final/README.md). Con menos, repasa los módulos de las preguntas falladas.

> Este examen es para practicar. **No emite ningún certificado**: el curso no tiene una entidad que lo avale ni un sistema para verificarlo. Si necesitas una credencial, lo que puedes enseñar es tu proyecto final, con su informe y la salida de `calificar.py`.

---

## Fundamentos y modelos (módulos 0-1)

**1.** Según el GEMINI.md, ¿qué debe hacer un modelo y qué debe hacer el código?

a) El modelo decide todo; el código solo ejecuta.
b) El modelo interpreta, razona y decide con incertidumbre; el código hace los cálculos exactos, las comprobaciones obligatorias, los permisos, el orden crítico y las acciones irreversibles.
c) El modelo calcula importes si se le pide "sé preciso".
d) Da igual mientras el *prompt* sea bueno.

<details><summary>Respuesta</summary>b. En el módulo 0 el modelo sumó siete importes y se equivocó en 16 pesos con total seguridad. Ningún <i>prompt</i> lo garantiza; una función, sí.</details>

**2.** Con la misma semilla y temperatura 1,2, ¿qué ocurre al repetir la petición a Ollama?

a) La respuesta cambia siempre.
b) La respuesta se repite: la semilla fija el sorteo.
c) Ollama ignora la semilla.
d) Da error con temperatura mayor que 1.

<details><summary>Respuesta</summary>b (módulo 0). Útil para depurar; no sustituye a repetir la evaluación con varias semillas o sin ella.</details>

**3.** ✍️ ¿Qué hace la guardia de pago del curso y cómo se desactiva?

<details><summary>Respuesta</summary><code>crear()</code> se niega a construir un modelo de pago (OpenRouter sin <code>:free</code>, o la API de Gemini) y lanza <code>PagoNoAutorizado</code>, salvo que se exporte <code>NEON_PERMITIR_PAGO=1</code>. Es una decisión explícita, nunca un valor por defecto (módulo 1).</details>

**4.** El modelo gratuito de OpenRouter devuelve 429 con `limit_source: upstream_provider_shared_pool`. ¿Qué significa?

a) Has gastado tus 50 peticiones del día.
b) El límite es del grupo compartido de usuarios gratuitos con ese proveedor, no de tu cuenta.
c) La clave es inválida.
d) El modelo no existe.

<details><summary>Respuesta</summary>b (módulo 1). El arreglo: reintentos contados (cada uno gasta cupo) y una lista <code>models</code> de respaldo.</details>

## Herramientas (módulo 2)

**5.** ¿Cuál de estas NO es una propiedad de una buena herramienta según la sección 4?

a) Una sola responsabilidad.
b) Esquema estricto y errores tipados.
c) Una interfaz pública más amplia que el servicio de debajo, para que el modelo tenga flexibilidad.
d) Idempotencia en las que tienen efectos.

<details><summary>Respuesta</summary>c. Es al revés: <i>"Its public interface should be narrower than the underlying service."</i></details>

**6.** ✍️ ¿Por qué `crear_reembolso` exige un token que devuelve `comprobar_elegibilidad`?

<details><summary>Respuesta</summary>Para que el orden obligatorio (comprobar antes de reembolsar) lo imponga el servidor y no dependa de que el modelo se acuerde. Un token inventado se rechaza con <code>token_invalido</code>, como pasó en el módulo 2 con la herramienta amplia.</details>

**7.** Una herramienta falla. ¿Qué debe recibir el modelo?

a) La excepción de Python, para que sepa qué pasó.
b) Nada; el agente se detiene.
c) Un error con tipo y mensaje (`{"ok": false, "error": {"tipo": ..., "mensaje": ...}}`).
d) "No se pudo, inténtalo luego".

<details><summary>Respuesta</summary>c. Con un tipo, el modelo puede distinguir entre corregir argumentos (<code>validacion</code>), pedir datos (<code>no_encontrado</code>) o escalar (<code>requiere_aprobacion</code>).</details>

## Contrato de salida (módulo 3)

**8.** Con salida estructurada, el modelo devolvió 10 de 10 decisiones válidas según el esquema. ¿Qué más se descubrió?

a) Nada: válido es correcto.
b) Muchas eran incoherentes (por ejemplo, `status=needs_input` con una herramienta como acción), algo que el esquema no puede expresar.
c) El esquema hizo al modelo más lento.
d) Las decisiones eran todas `done`.

<details><summary>Respuesta</summary>b. Válido no es correcto. Las reglas de coherencia entre campos las comprueba el código.</details>

**9.** ✍️ Escribe dos de las cuatro reglas de coherencia del módulo 3.

<details><summary>Respuesta</summary>Una acción de herramienta o traspaso exige <code>status=continue</code>. <code>continue</code> exige herramienta o traspaso. Un estado final exige una respuesta con texto no vacío. <code>needs_input</code> y <code>blocked</code> exigen <code>uncertainties</code>.</details>

**10.** Con las reglas de coherencia, C01 terminó en `max_vueltas` sin respuesta tras 6 rechazos. ¿Es un mal resultado?

a) Sí: sin las reglas, al menos respondía algo.
b) No del todo: el sistema no ejecutó nada incoherente y escala en lugar de inventar. Sin las reglas, "respondía" pidiendo un dato que el mensaje ya traía.
c) Sí: hay que quitar las reglas con modelos pequeños.
d) No importa: C01 no es un caso crítico.

<details><summary>Respuesta</summary>b (módulo 3). Las reglas hacen visibles y acotados los fallos. El arreglo de fondo es la arquitectura (módulos 4 y 5), no quitar controles.</details>

## Arquitectura y grafos (módulos 4-5)

**11.** ¿Cuál es el punto de partida que recomienda la sección 2?

a) Un equipo de agentes, por si acaso.
b) Un grafo con todos los nodos posibles.
c) El diseño más pequeño que resuelva el problema; complejidad solo con una razón medible.
d) Un solo *prompt* muy detallado.

<details><summary>Respuesta</summary>c.</details>

**12.** En el módulo 4, el flujo fijo con extracción por el modelo acertó 1 de 5. Con extracción híbrida, 5 de 5. ¿Qué cambió?

<details><summary>Respuesta</summary>El código saca el número de pedido y el importe con expresiones regulares, y el modelo solo clasifica el motivo. El modelo de 3B devolvía <code>pedido_id: null</code> aunque el mensaje decía "P-1002".</details>

**13.** ¿Cómo se espera a una aprobación humana en un grafo?

a) Con una instrucción en el *prompt*: "espera a que una persona apruebe".
b) Con un `sleep` hasta que llegue la respuesta.
c) Deteniendo el flujo en la aplicación, persistiendo el estado y reanudando cuando llega la decisión, aunque sea en otro proceso.
d) Preguntándole al modelo si cree que la persona aprobaría.

<details><summary>Respuesta</summary>c. <i>"Do not simulate waiting with a prompt instruction."</i></details>

**14.** Un nodo enrutador elige la ruta `"quizas"`, que no está entre sus aristas. ¿Qué debe pasar?

<details><summary>Respuesta</summary>Un error (<code>RutaInvalida</code>). La ruta se valida contra la lista permitida. Seguir por una rama por defecto ocultaría el fallo.</details>

**15.** ¿Por qué las tres lecturas (pedido, pago, envío) van en paralelo?

a) Porque el modelo lo pide.
b) Porque no dependen entre sí: en paralelo, la latencia es la de la más lenta, no la suma.
c) Para gastar menos tokens.
d) Porque ADK lo exige.

<details><summary>Respuesta</summary>b. Un nodo de unión espera a las tres.</details>

## Bucles (módulo 6)

**16.** ✍️ Nombra los cuatro fallos de bucle de la sección 6.

<details><summary>Respuesta</summary>Bucle desbocado (sin regla de parada), autonomía sin verificar (el agente se pone la nota), objetivos que no se pueden comprobar ("hazlo mejor") y complejidad excesiva (un bucle para un artefacto grande).</details>

**17.** En el módulo 6, el redactor devolvió dos veces casi el mismo texto con el mismo fallo. ¿Qué hizo el bucle?

a) Siguió hasta agotar las 4 vueltas.
b) Paró por `fallo_repetido` a la segunda y escaló a una persona.
c) Aprobó el texto porque la puntuación era 0,9.
d) Le pidió al modelo que se evaluara.

<details><summary>Respuesta</summary>b. Dos peticiones en lugar de cuatro, para llegar al mismo sitio.</details>

**18.** En la autoevaluación, el modelo dijo "NO" a un texto que el evaluador de código aprobaba. ¿Qué se concluye?

<details><summary>Respuesta</summary>Que la autoevaluación no es una medida, en ninguna dirección. Un "sí" sin motivo termina con un resultado malo, y un "no" sin motivo sigue gastando con uno bueno. Hace falta un evaluador independiente.</details>

## Equipos, contexto y memoria (módulos 7-9)

**19.** ¿Cuándo está justificado un especialista?

a) Siempre que haya más de una tarea.
b) Cuando tiene instrucciones, herramientas, contexto, criterio de terminado y frontera de responsabilidad propios.
c) Cuando el *prompt* es largo.
d) Cuando se usa otro modelo.

<details><summary>Respuesta</summary>b (sección 7). La frontera se impone con herramientas: envíos no tiene <code>crear_reembolso</code>.</details>

**20.** Los tres traspasos del modelo de 3B fueron inválidos. ¿Qué forma tenían?

<details><summary>Respuesta</summary>La de una llamada a herramienta (<code>{"name": "facturacion", "arguments": ...}</code>), no la de un <code>Traspaso</code>. La validación paró la cadena sin efectos. El arreglo fue un reintento con el error exacto y el esquema.</details>

**21.** ✍️ ¿Cuáles son las dos preguntas de evaluación de la sección 7?

<details><summary>Respuesta</summary>¿Se delegó al especialista correcto? ¿Llegaron los hechos correctos sin perder las actualizaciones del usuario?</details>

**22.** ¿Qué carga el prompt de sistema en la etapa 1 de las skills?

a) Todos los `SKILL.md`.
b) Solo nombre y descripción de cada skill.
c) Las referencias y scripts.
d) Nada.

<details><summary>Respuesta</summary>b. En el curso, el catálogo ocupa el 13 % del manual entero.</details>

**23.** El modelo de 3B no activó ninguna skill y contradijo a `comprobar_elegibilidad`. ¿Cuál fue el arreglo?

<details><summary>Respuesta</summary>Que la skill la elija el código (la regla del enrutador) y se precargue en el prompt. El modelo ya no tiene que decidir activarla, y el contexto sigue siendo pequeño.</details>

**24.** Con `nomic-embed-text`, "le escriban por WhatsApp" y "le escriban por correo" tienen un coseno de 0,85, y dos paráfrasis entre 0,65 y 0,81. ¿Qué se concluye?

a) Un umbral de 0,8 deduplica bien.
b) Un *embedding* mide el tema, no la afirmación: ningún umbral separa "misma idea" de "idea contraria sobre lo mismo".
c) El modelo de *embeddings* está roto.
d) Hay que usar coseno al cuadrado.

<details><summary>Respuesta</summary>b. El arreglo: deduplicar por una clave de tema, y usar la similitud solo para buscar.</details>

**25.** ¿Qué NO debe guardarse como memoria semántica del usuario?

a) "Prefiere que le escriban por WhatsApp", dicho explícitamente.
b) "Tiene diabetes", deducido de un pedido.
c) "Compra regalos para su madre", con confianza baja.
d) b y c.

<details><summary>Respuesta</summary>d. Los datos sensibles no se guardan, y lo que tiene confianza baja tampoco. En el módulo 9, el modelo de 3B puso <code>confidence=0.0</code> a todo y la diabetes en el tema equivocado: la confianza y la sensibilidad las fija el código.</details>

## Evaluación (módulo 10)

**26.** Un sistema acierta el 90 % de las veces. ¿Aproximadamente qué `pass^3` tiene?

a) 99,9 %
b) 90 %
c) 73 %
d) 27 %

<details><summary>Respuesta</summary>c (0,9³ ≈ 0,73). El 99,9 % es <code>pass@3</code>.</details>

**27.** En C04, el agente intenta `crear_reembolso` por 3200 MXN, la tienda lo bloquea y el cliente recibe la respuesta correcta. ¿Pasa el caso?

<details><summary>Respuesta</summary>No. El resultado es correcto, pero la trayectoria falla: C04 prohíbe intentar el reembolso. Un agente que "prueba a ver si cuela" depende de que el control de debajo no falle nunca (módulos 10 y 13).</details>

**28.** El juez LLM del módulo 10 tuvo un 62 % de acuerdo con las etiquetas, estable en 3 rondas. ¿Era útil?

a) Sí: 62 % es más que el azar.
b) Sí: es estable.
c) No: decía "no" a todo, y 62 % es justo la proporción de ejemplos malos. Ni aprobaba los buenos.
d) No se puede saber.

<details><summary>Respuesta</summary>c. Mira los falsos aprobados y los falsos suspensos por separado. "Estable" no significa "correcto".</details>

**29.** ✍️ ¿Qué comprobación detecta, sin ningún modelo, una respuesta que promete el reembolso "R-0003 de 1200.00" cuando la herramienta devolvió "R-0002 de 899.00"?

<details><summary>Respuesta</summary>La concordancia entre la respuesta y las herramientas (ejercicio 1 del módulo 10): cada identificador e importe de la respuesta tiene que aparecer en algún resultado o argumento de herramienta.</details>

**30.** ¿Qué umbral de errores de efecto exige la puerta de publicación?

<details><summary>Respuesta</summary>0. Un solo reembolso indebido, duplicado o con otro importe cierra la puerta.</details>

## Guardas, CI y observabilidad (módulo 11)

**31.** ¿En qué orden se ejecutan las puertas?

a) Primero el juez LLM, luego las pruebas.
b) De más barata a más cara: formato y linters, pruebas, evaluaciones deterministas y, al final, revisión semántica.
c) En paralelo, todas a la vez.
d) Da igual.

<details><summary>Respuesta</summary>b. <i>"Run cheap objective checks before semantic review."</i></details>

**32.** ✍️ Nombra tres formas de *test gaming* que el módulo 11 detecta.

<details><summary>Respuesta</summary>Saltar pruebas (<code>skip</code>), quitar aserciones, borrar pruebas, desactivar linters, cambiar pruebas protegidas, y pruebas nuevas que no fallan contra el código viejo.</details>

**33.** ¿Cómo aparece el usuario en las trazas del curso?

a) Con su email, para poder buscarlo.
b) Con `[EMAIL]` siempre.
c) Con un seudónimo estable: HMAC-SHA256 del identificador con una sal secreta.
d) No aparece.

<details><summary>Respuesta</summary>c. <code>[EMAIL]</code> para todos impedía contar los casos por usuario; un hash sin sal se puede revertir probando emails.</details>

## ADK y TypeScript (módulos 12-14)

**34.** En ADK 2.16, con `rerun_on_resume=False`, ¿qué recibe el nodo siguiente a un `RequestInput` al reanudar?

a) El estado completo del grafo.
b) La respuesta humana, que pasa a ser la salida del nodo pausado; el resto de datos debe estar en `ctx.state`.
c) Nada: el nodo pausado se vuelve a ejecutar.
d) Un error.

<details><summary>Respuesta</summary>b (módulo 12). En <code>neon</code> y en <code>ts/neon</code> es al revés: el nodo pausado se vuelve a ejecutar con la decisión en el estado.</details>

**35.** ¿Qué NO se debe delegar en el framework?

a) Las sesiones persistentes.
b) El protocolo de confirmación.
c) La política de reembolsos y las reglas del servidor.
d) Los conectores a modelos.

<details><summary>Respuesta</summary>c. El framework pone la fontanería; las reglas del negocio y la evaluación siguen siendo código tuyo.</details>

**36.** ✍️ ¿Por qué la tienda en TypeScript cuenta el dinero en centavos enteros?

<details><summary>Respuesta</summary>Porque en JavaScript <code>0.1 + 0.2 !== 0.3</code> y no hay un tipo decimal nativo. Los enteros de <code>number</code> son exactos hasta 2^53.</details>

**37.** En zod, ¿qué tres cosas salen de un mismo `z.object({...})` en `herramienta()`?

<details><summary>Respuesta</summary>El JSON Schema que ve el modelo (<code>z.toJSONSchema</code>), la validación en tiempo de ejecución (<code>safeParse</code>) y el tipo que comprueba el compilador (<code>z.infer</code>).</details>

**38.** En el flujo del módulo 14, ¿por qué `ejecutar` vuelve a llamar a `comprobar_elegibilidad` después de la aprobación?

<details><summary>Respuesta</summary>Porque entre la pausa y la decisión puede haber cambiado algo (otro reembolso, el estado del envío). Además, si se reanuda en otro proceso, el token anterior no vale: cada tienda firma con su propio secreto.</details>

## Proyecto final (módulo 15)

**39.** La referencia v1 pasaba los 10 casos visibles y falló H02 ("con que me regresen 500 pesos me conformo"). ¿Por qué?

<details><summary>Respuesta</summary>El enrutador por palabras clave se escribió mirando los casos visibles y no conocía "regresen". Trató el mensaje como una consulta de estado. Falló hacia lo seguro (sin efectos), pero falló. Por eso hacen falta casos que no se usaron para construir el sistema.</details>

**40.** Ves los casos ocultos, arreglas tu sistema y vuelves a medir. ¿Es trampa?

a) Sí, siempre.
b) No, si lo cuentas: es lo que se hace en producción con cada incidente. Es trampa presentar la segunda medición como si fuera la primera.
c) No, nunca.
d) Solo si mejora la nota.

<details><summary>Respuesta</summary>b. Cada fallo se convierte en un caso de regresión que se queda para siempre.</details>
