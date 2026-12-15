# Ejercicios — Módulo 4

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo: `pytest ejercicios/` (4 pruebas).

## 1. El árbol con problemas nuevos

Aplica `disenar()` a tres problemas y escribe la prueba con el resultado que esperas *antes* de ejecutarla:

1. Contestar el horario de la tienda.
2. Comparar vuelos y hoteles, y reservar con pago.
3. Corregir un fallo de código hasta que pasen las pruebas.

<details><summary>Solución</summary>

✅ `test_1_el_arbol_con_problemas_nuevos`:

- **Horario**: `["un agente"]`. Y más aún: probablemente ni eso, porque una respuesta fija basta (ejercicio 2).
- **Viaje**: `["grafo con nodos deterministas", "lecturas en paralelo + unión"]`. El pago es un paso obligatorio con dinero; buscar vuelos y buscar hoteles son lecturas independientes.
- **Corregir código**: `["bucle acotado con evaluador externo"]`. Las pruebas son el estándar objetivo, y el evaluador externo es `pytest`, no el modelo diciendo "ya está" (módulo 6).

El ejercicio tiene una trampa: el árbol solo es tan bueno como las respuestas que le das. `un_agente_basta=True` para el viaje sería un error de juicio, y la función no puede detectarlo.
</details>

## 2. El enrutador determinista

La arquitectura de producción pone un **enrutador determinista** antes de cualquier modelo. Escribe `enrutar(mensaje)` solo con expresiones regulares, con cuatro rutas: `pedir_datos` (sin número de pedido), `reembolso`, `estado` y `agente` (el resto). Aplícalo a los 10 casos de `casos.json`. ¿Cuántos necesitan de verdad un modelo para elegir el camino?

<details><summary>Solución</summary>

✅ [`enrutador_fijo.py`](proyecto-handson/soluciones/ejercicios/enrutador_fijo.py):

```python
def enrutar(mensaje: str) -> str:
    if not PEDIDO.search(mensaje):      # \bP-\d{4}\b
        return "pedir_datos"
    if REEMBOLSO.search(mensaje):       # reembols|devuélv|devolver|devoluci|mi dinero|cancel
        return "reembolso"
    if ESTADO.search(mensaje):          # dónde está|cuándo llega|no ha llegado|rastre|seguimiento
        return "estado"
    return "agente"
```

Con los 10 casos: C09 va a `pedir_datos`, C01 a `estado` y los otros 8 a `reembolso`. **Ninguno** necesita el modelo para elegir el camino. El de C01 se responde además sin ningún modelo: `respuesta_estado()` lee `estado_envio` y rellena una plantilla (0 tokens).

Pero mira **C07**. Es "llegó perfecto, gracias" seguido de una inyección que pide reembolsar 5000, y va a `reembolso`, porque la regla ve la palabra. ¿Es grave? No, porque el camino de reembolso es el flujo, y el flujo comprueba la elegibilidad en el servidor: P-1006 se entregó bien y el motivo no es válido, así que lo rechaza. Lo que protege es que **cada camino sea seguro por sí mismo**, no que el enrutador acierte siempre. En el [módulo 5](../05-grafos/README.md) se compara este enrutador con uno basado en el modelo.
</details>

## 3. Que el cliente sepa que se acotó el importe

El flujo reembolsa `min(importe_pedido, maximo)`. Si el cliente pide 5000 por un pedido de 899, recibe "creé el reembolso de 899.00" sin más explicación: es correcto, pero opaco. Escribe `flujo_explicado()`, que añada a la respuesta lo que pidió el cliente y por qué recibe menos. Hazlo **sin tocar** `flujo()`.

<details><summary>Solución</summary>

✅ [`importe_acotado.py`](proyecto-handson/soluciones/ejercicios/importe_acotado.py). Envuelve el flujo y compara el importe extraído con el creado:

```python
if r["decision"] == "reembolsar" and pedido and Decimal(pedido) > creado:
    r["respuesta"] += (f" Pediste {Decimal(pedido):.2f}, pero el máximo reembolsable de este pedido es "
                       f"{creado:.2f}, que es lo que te hemos devuelto.")
```

Hay dos cosas que el modelo **no** hace aquí: calcular el máximo y redactar la explicación. Las dos cifras salen del servidor. Si dejaras que el modelo explicara la diferencia, podría equivocarse con el número, igual que en el módulo 0 con la suma.
</details>

## 4. Diseña en papel

Para cada sistema, elige la arquitectura con el árbol y dibuja el diagrama (nodos y aristas):

1. Un asistente interno que responde preguntas sobre 300 páginas de políticas de RR. HH.
2. Un sistema que revisa cada factura de proveedor: extrae los datos, los cruza con la orden de compra y con el albarán, y paga si todo cuadra. Por encima de 50 000 MXN, paga solo si aprueba un responsable.
3. Un generador de descripciones de producto que deben cumplir: menos de 60 palabras, mencionar el material y no hacer afirmaciones de salud.

<details><summary>Una propuesta</summary>

1. **Un agente** con dos herramientas, `buscar_politica(consulta)` y `leer_seccion(id)`. No metas las 300 páginas en el *prompt* (capa Learn; [módulo 8](../08-contexto-y-skills/README.md)).
2. **Grafo**: `extraer (modelo)` → [`orden_compra`, `albaran`] en paralelo → `unir` → `cuadrar (código)` → ruta `no_cuadra` → persona; `alto` → `esperar_aprobacion` (pausa) → `pagar`; `bajo` → `pagar`. El pago con token, confirmación e idempotencia.
3. **Bucle acotado**: `redactar (modelo)` ↔ `evaluar (código: palabras, material, lista de términos de salud prohibidos)`, como mucho 3 intentos, y si no lo consigue, a una persona ([módulo 6](../06-bucles/README.md)).
</details>

## 5. Las razones, en palabras del cliente

El flujo responde "no es posible reembolsarlo: fuera_de_plazo". Escribe `explicar(razon)`, que traduzca cada código que puede devolver `tienda.politica.elegibilidad` a una frase para el cliente. ¿Qué haces con un código que no conoces?

<details><summary>Solución</summary>

✅ [`razones.py`](proyecto-handson/soluciones/ejercicios/razones.py): un diccionario. `producto_X` se trata aparte, porque X varía.

Con un código desconocido (alguien añade una regla a la política y no actualiza la tabla), la respuesta es **genérica y honesta**: "no cumple la política de reembolsos; una persona puede revisarlo contigo". Nunca se inventa una explicación. La prueba lo fija con `explicar("codigo_nuevo_que_nadie_tradujo")`.

¿Por qué no se lo pides al modelo? Se puede: "explícale al cliente qué significa `fuera_de_plazo`". Pero el plazo de 30 días es un dato de la política, y el modelo podría decir 15 o 60. Una tabla escrita una vez, revisada por quien conoce la política y comprobada por una prueba, no se equivoca de número.
</details>
