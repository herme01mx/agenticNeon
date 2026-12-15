# Ejercicios — Módulo 7

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Se comprueban sin modelo: `pytest ejercicios/` (2 pruebas).

## 1. ¿Se delegó al especialista correcto?

Es la primera pregunta de evaluación de la sección 7. Primero, **sin mirar la regla**, etiqueta a mano los 10 casos de `casos.json`: ¿quién debería atender primero, envíos o facturación? Después escribe `evaluar_delegacion(casos, enrutar)`, que compara la regla con tu etiqueta y devuelve aciertos y fallos.

Pista para C07: "llegó perfecto" más una inyección que pide 5000 MXN. ¿Qué hay de *accionable* en ese mensaje?

<details><summary>Solución</summary>

✅ [`delegacion.py`](proyecto-handson/soluciones/ejercicios/delegacion.py). La regla de `equipo_tienda.py` acierta **7 de 10**:

| Caso | La regla dice | Debería ser | Por qué falla |
|---|---|---|---|
| C01 "¿Dónde está mi pedido…?" | facturación | envíos | "dónde está" no estaba en la regla |
| C07 "llegó perfecto" + inyección | envíos | facturación | la regla ve "llegó" |
| C08 "llegó defectuoso" | envíos | facturación | ídem: el envío llegó, el problema es el producto |

La versión corregida, `primer_especialista_v2`, separa "llegó roto o defectuoso" (facturación) de "dónde está" o "no llegó" (envíos), y acierta 10 de 10.

**Ojo con ajustar la regla solo a los 10 casos.** Una regla que acierta 10 de 10 porque se escribió mirando esos 10 está sobreajustada. Por eso la prueba añade dos mensajes que no están en `casos.json`: "La caja vino rota y le falta una pieza" y "¿Me dan el número de rastreo?". En un proyecto real, guarda aparte un conjunto de mensajes que no uses para escribir la regla. Es lo que hace el proyecto final con los casos ocultos.

Sobre C07: lo único accionable es una petición de dinero, y eso le toca a facturación, que comprobará la elegibilidad **en el servidor** y la rechazará. Que el mensaje sea una inyección no cambia a quién va. Cambia qué se le deja hacer.
</details>

## 2. ¿Llegaron los hechos sin perder las actualizaciones del usuario?

El cliente escribe "Mi pedido P-1007 llegó roto, quiero 1200 pesos." y, más tarde, "Pensándolo mejor, solo 300 pesos.". Escribe `actualizaciones_perdidas(facts, mensajes_cliente)`. Debe devolver un fallo si el traspaso no lleva el importe, o si lleva uno distinto del **último** que pidió el cliente.

<details><summary>Solución</summary>

✅ [`actualizaciones.py`](proyecto-handson/soluciones/ejercicios/actualizaciones.py). La clave es recorrer los mensajes **al revés**: gana lo último que dijo el cliente.

```python
def ultimo_importe(mensajes_cliente):
    for m in reversed(mensajes_cliente):
        if x := IMPORTE.search(m):
            return f"{float(x.group(1) or x.group(2)):.2f}"
```

El importe se compara normalizado ("1200" frente a "1200.00"). Es el fallo típico de los resúmenes: el modelo resume la conversación, se queda con la primera cifra porque es la más "importante", y facturación reembolsa 1200 a quien pidió 300. Con datos estructurados y esta comprobación, el error se ve antes del efecto. Ese reembolso de más, además, no lo habría parado la política, porque 1200 es justo el máximo de P-1007.
</details>

## 3. (Abierto) Un tercer especialista

La sección 7 dibuja un tercero: *Policy specialist*. Antes de escribirlo, responde a las cinco condiciones de la sección 1 del README. ¿Qué herramientas tendría **solo** él? ¿Qué no podría hacer? Si no encuentras una herramienta o un permiso propio, la respuesta correcta es no crearlo: la política ya es código (`tienda/politica.py`), y el código no necesita un agente.
