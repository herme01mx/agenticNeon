# Ejercicios — Módulo 5

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo: `pytest ejercicios/` (3 pruebas).

## 1. El grafo mínimo

Construye con `neon.grafo` el grafo mínimo de la sección 5 para la pregunta "¿dónde está mi pedido?":

- `load_facts` (código) carga `estado_envio`;
- `razonar` (modelo) redacta la respuesta usando solo esos hechos;
- `validar` (código) comprueba que la respuesta nombra el pedido y su estado real. Si no, la sustituye por una plantilla segura.

Pruébalo con un `Guion` que responda bien y con otro que se invente que el pedido ya se entregó.

<details><summary>Solución</summary>

✅ [`minimo.py`](proyecto-handson/soluciones/ejercicios/minimo.py):

```python
def validar(e: Estado):
    estado = e.hechos["estado"].replace("_", " ")
    ok = e.pedido_id in e.borrador and sin_tildes(estado) in sin_tildes(e.borrador)
    plantilla = f"Tu pedido {e.pedido_id} está {estado}."
    return {"valida": ok, "respuesta": e.borrador if ok else plantilla}
```

Un detalle que la prueba encontró: la tienda guarda `en_transito`, sin tilde, y el modelo escribe "en tránsito". La primera versión de `validar` rechazaba una respuesta correcta. Normalizar el texto (minúsculas, sin tildes) antes de comparar es parte de escribir un validador. Un validador que rechaza lo correcto es tan inútil como uno que lo acepta todo, y se nota menos.

La respuesta inventada ("ya fue entregado") no nombra el pedido ni el estado real, así que se sustituye por la plantilla. El cliente nunca la ve.
</details>

## 2. Una ruta que no existe

El GEMINI.md pide validar la ruta elegida contra una lista permitida. Construye un grafo con un nodo `riesgo` que devuelva la ruta `alto` o, por un fallo, `reembolsar_ya`, que no tiene arista. Comprueba que el grafo **no ejecuta nada** tras la ruta inválida.

<details><summary>Solución</summary>

✅ `test_2_una_ruta_que_no_existe_no_se_ejecuta`: `pytest.raises(RutaInvalida, match="reembolsar_ya")`.

El motor busca la ruta entre las aristas que salen del nodo (`_siguientes`). Si no está, lanza el error antes de añadir ningún nodo a la frontera. La lista permitida no es una lista aparte que haya que mantener: **son las aristas del grafo**. Si un enrutador basado en el modelo inventa una ruta, el grafo se detiene en vez de improvisar.
</details>

## 3. Quién puede aprobar

El motor acepta cualquier `reanudar()`. Escribe `reanudar_autorizado(grafo, run_id, evento, almacen, aprobadores)` con dos reglas:

- solo aprueba alguien de la lista `aprobadores`;
- nadie aprueba su propio caso (el aprobador no puede ser el cliente).

Un intento no autorizado **no debe consumir** la pausa: tiene que poder aprobarla después alguien que sí puede.

<details><summary>Solución</summary>

✅ [`autorizar.py`](proyecto-handson/soluciones/ejercicios/autorizar.py):

```python
if quien not in aprobadores:
    raise NoAutorizado(f"{quien!r} no está en la lista de aprobadores")
estado = json.loads(almacen.cargar(run_id)[0])     # leer sin consumir la pausa
if quien == estado.get("cliente"):
    raise NoAutorizado("nadie aprueba su propio reembolso")
return await grafo.reanudar(run_id, evento, almacen, traza)
```

El orden importa. Todas las comprobaciones van **antes** de `reanudar()`, porque `reanudar()` borra la pausa del almacén. Si comprobaras después, un intento no autorizado dejaría el caso sin pausa y sin aprobar: perdido. La prueba lo verifica con dos intentos fallidos y uno bueno, que completa el camino.

En producción, `quien` no lo escribe quien llama. Sale de la sesión autenticada, igual que en cualquier otra acción del servidor.
</details>

## 4. Diseño: una aprobación que caduca

Una aprobación pendiente no puede esperar para siempre. Diseña, sin programarlo, cómo hacer que una pausa caduque a las 48 h: qué guardas, quién lo comprueba y qué le pasa al cliente.

<details><summary>Una propuesta</summary>

- **Guardar** `desde` (la hora de la pausa) en los datos de `Pausa`. Se guarda en el JSON de la columna `pausa`.
- **Comprobar** con un proceso periódico (por ejemplo, un `cron` cada hora) que recorre las ejecuciones pendientes y, para las que tienen más de 48 h, llama a `reanudar(run_id, {"aprobado": False, "aprobador": "sistema:caducada"})`. Así se reutiliza el camino del "no", con su respuesta y su traza.
- **Al cliente**: "Tu solicitud no se pudo revisar a tiempo. La hemos pasado a un agente, que te escribirá". Es mejor que un silencio.
- **Medir** cuántas caducan (métrica `approval_expired`, en el [módulo 11](../11-guardas-ci-observabilidad/README.md)). Si caducan muchas, falta gente o el umbral es demasiado bajo.
</details>
