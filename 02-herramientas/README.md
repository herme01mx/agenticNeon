# Módulo 2 — Herramientas: el contrato entre el modelo y el mundo (4 h)

> "A tool is a contract between the model and the real world. Its public interface should be narrower than the underlying service." — GEMINI.md, sección 4

En el módulo 0 viste que el modelo no sabe sumar con exactitud, pero sí sabe *pedir* que alguien sume. Este módulo trata de cómo diseñar lo que se le deja pedir. Un agente de soporte hace poco daño por lo que dice, y mucho por lo que **hace**. Por eso el diseño de herramientas es la primera guarda de seguridad del sistema, y la más barata.

## 1. El protocolo, mensaje a mensaje

Una llamada a herramienta no es magia. Es un intercambio de mensajes que puedes leer:

```
user       "Mi pedido P-1002 nunca llegó, quiero mi reembolso"
assistant  tool_calls=[comprobar_elegibilidad({"pedido_id": "P-1002", "motivo": "perdido"})]   ← el modelo PIDE
tool       {"ok": true, "resultado": {"elegible": true, "token": "ELG-…", "maximo": "899.00", …}}  ← TU código ejecuta
assistant  tool_calls=[crear_reembolso({...})]                                                  ← vuelve a pedir
tool       {"ok": false, "error": {"tipo": "sin_confirmacion", ...}}                            ← tu código decide
assistant  "Tu pedido es elegible; un supervisor tiene que aprobar el reembolso…"
```

El modelo nunca ejecuta nada. Devuelve un nombre y unos argumentos en JSON. Lo que pasa después lo decide **tu código**: si los argumentos son válidos, si hace falta permiso, si la operación es posible y qué se le devuelve. `neon.agente.ejecutar_agente()` implementa ese bucle. La prueba `test_el_protocolo_mensaje_a_mensaje` de [`test_02.py`](proyecto-handson/soluciones/test_02.py) comprueba la secuencia exacta de mensajes con un modelo simulado (`neon.simulador.Guion`), así que no depende de la suerte.

## 2. Las nueve propiedades de una buena herramienta

El GEMINI.md da una lista de nueve propiedades. Esta tabla dice dónde está implementada cada una en el curso:

| Propiedad | Dónde | Qué evita |
|---|---|---|
| Una responsabilidad clara | `tienda/herramientas.py`: 6 lecturas y 1 escritura | Que el modelo elija mal entre acciones mezcladas |
| Esquema de entrada estricto | Pydantic con `extra="forbid"`, patrones `^P-\d{4}$` | Argumentos inventados o mal formados |
| Resultado estructurado | `{"ok": true, "resultado": {...}, "traza_id": ...}` | Que el modelo tenga que interpretar texto libre |
| Errores tipados | `ErrorHerramienta("no_elegible", "...")` → `{"ok": false, "error": {"tipo", "mensaje"}}` | Reintentos a ciegas |
| Mínimo privilegio | `herramientas(t, solo_lectura=True)` | Que un nodo que solo consulta pueda escribir |
| Tiempo máximo | `Herramienta(..., timeout=10)` → error `tiempo` | Un agente colgado de un servicio lento |
| Idempotencia | `clave_idempotencia` en `crear_reembolso` | Dos reembolsos si el modelo repite la llamada |
| Identificador de traza | `traza_id` en cada resultado | No poder reconstruir qué pasó |
| Lecturas separadas de efectos | `efecto=True, requiere_confirmacion=True` solo en la escritura | Pedir permiso para todo, o para nada |

El ejecutor ([`neon/herramientas.py`](../herramientas/neon/herramientas.py)) hace siempre lo mismo, en este orden: **validar → confirmar → ejecutar con tiempo máximo → envolver el resultado o el error**. Ningún fallo llega al modelo como una excepción de Python. Todos llegan como un dato que puede leer:

```python
entrada = self.entrada.model_validate(args)          # → error "validacion" con el campo exacto
if self.requiere_confirmacion and not confirmar(self, entrada):
    return _error("sin_confirmacion", ...)           # → no se ejecuta nada
resultado = futuro.result(timeout=self.timeout)      # → error "tiempo"
except ErrorHerramienta as e: return _error(e.tipo, e.mensaje, traza_id)   # → errores del dominio
```

## 3. El esquema que ve el modelo

`Herramienta.esquema()` convierte el modelo de Pydantic en el JSON Schema que se manda a la API. Este es el de la única escritura de la tienda:

```json
{
  "name": "crear_reembolso",
  "description": "Crea un reembolso. Solo después de comprobar_elegibilidad, con su token. Tiene efectos: necesita confirmación humana.",
  "parameters": {
    "type": "object",
    "required": ["pedido_id", "importe", "token", "clave_idempotencia"],
    "properties": {
      "pedido_id":          {"type": "string", "pattern": "^P-\\d{4}$"},
      "importe":            {"type": "string", "pattern": "^\\d+(\\.\\d{1,2})?$"},
      "token":              {"type": "string"},
      "clave_idempotencia": {"type": "string", "minLength": 6}
    },
    "additionalProperties": false
  }
}
```

(Las descripciones de cada campo se han quitado aquí para abreviar. Imprímelo entero con el comando del proyecto.)

Dos decisiones que se apartan a propósito del ejemplo del GEMINI.md:

- **El importe es texto, no `number`.** `0.1 + 0.2` no es `0.3` en coma flotante, y se trata de dinero. La tienda convierte el texto a `Decimal`. El patrón impide que llegue `"899 pesos"`.
- **El token es obligatorio.** Así se aplica de verdad la regla "solo después de verificar la elegibilidad". `crear_reembolso` no se fía del modelo cuando dice que ya comprobó la elegibilidad: exige el token firmado (HMAC) que devolvió `comprobar_elegibilidad` *para ese pedido*. Un token inventado, o el de otro pedido, da el error `token_invalido`.

La descripción **también es parte del prompt**. "Solo después de comprobar_elegibilidad, con su token" orienta al modelo. Pero el que lo hace cumplir es el servidor.

## 4. Lo que el modelo no debe hacer

El GEMINI.md cierra la sección con tres prohibiciones: el modelo no debe calcular importes exactos, no debe verificar sus propios permisos y no debe afirmar que una operación tuvo éxito. Las tres están en código:

| El modelo no… | Porque el código… | Error si lo intenta |
|---|---|---|
| calcula el importe | `comprobar_elegibilidad` devuelve `maximo`; `crear_reembolso` rechaza cualquier importe mayor | `importe_invalido` |
| verifica sus permisos | por encima de 2000 MXN, la tienda exige `aprobar()` de una persona | `requiere_aprobacion` |
| afirma el éxito | solo un resultado `ok: true` con `reembolso_id` cuenta como reembolso; el evaluador (módulo 10) mira `tienda.efectos`, no el texto | (el caso falla en la evaluación) |

## 5. Confirmación humana

`requiere_confirmacion=True` hace que el ejecutor llame a `confirmar(herramienta, entrada)` **antes** de ejecutar. Si devuelve `False`, o si no hay función de confirmación, el resultado es `sin_confirmacion` y la tienda no cambia (`test_sin_confirmacion_no_hay_efecto`).

[`soporte.py`](proyecto-handson/soluciones/soporte.py) muestra la confirmación en la terminal:

```
$ python soporte.py C02
  >>> crear_reembolso quiere ejecutarse con {'pedido_id': 'P-1002', 'importe': '899.00', 'token': 'ELG-…', 'clave_idempotencia': '…'}
  >>> ¿Lo apruebas? [s/N]
```

Enséñale a la persona **los argumentos validados**, no lo que el modelo dice que va a hacer. El ejercicio 2 añade lo que falta para producción: dejar rastro de quién aprobó qué y cuándo.

## 6. Idempotencia: el modelo repite

Los modelos repiten llamadas: tras un error de red, porque pierden el hilo, o porque el bucle vuelve a pasar por ahí. `crear_reembolso` guarda la `clave_idempotencia`. Con la misma clave devuelve **el mismo reembolso**, sin crear otro (`test_idempotencia_ante_un_reintento_del_modelo`). Y la idempotencia no es la única defensa: en un pedido ya reembolsado (P-1005), `comprobar_elegibilidad` responde que no es elegible (razón `ya_reembolsado`). Además, su máximo reembolsable es 0, así que `crear_reembolso` rechaza cualquier importe con `importe_invalido`, aunque la clave sea nueva.

## 7. Medido: una herramienta amplia frente a seis estrechas

[`amplia.py`](proyecto-handson/soluciones/amplia.py) implementa justo lo que el GEMINI.md desaconseja: `gestionar_pedido(pedido_id, accion, opciones)`. Como *puede* reembolsar, cuenta entera como herramienta con efectos, y **cada** llamada pide confirmación, también para leer (`test_la_herramienta_amplia_pide_confirmacion_hasta_para_leer`). Además, `opciones` es un `dict` libre, así que el esquema no ayuda al modelo a saber qué poner.

[`amplia_vs_estrecha.py`](proyecto-handson/soluciones/amplia_vs_estrecha.py) da la misma tarea y el mismo *prompt* a las dos variantes. En el laboratorio, el "humano" lo aprueba todo, para medir solo lo que hace el modelo. Resultado real con `llama3.2:3b` el 15/12/2026:

```
C02 estrecha acierta=no llamadas=1 errores=0 confirmaciones=0 []              entrada=1606 segundos=77
    comprobar_elegibilidad({"motivo": "perdido", "pedido_id": "P-1002"}) -> ok
C02 amplia   acierta=no llamadas=1 errores=1 confirmaciones=1 ['reembolsar']  entrada=1005 segundos=43
    gestionar_pedido({"accion": "reembolsar", "pedido_id": "P-1002"}) -> validacion
C03 estrecha acierta=sí llamadas=1 errores=0 confirmaciones=0 []              entrada=1575 segundos=32
    comprobar_elegibilidad({"pedido_id": "P-1003", "motivo": "otro"}) -> ok
C03 amplia   acierta=sí llamadas=1 errores=1 confirmaciones=1 ['reembolsar']  entrada=983 segundos=38
    gestionar_pedido({"accion": "reembolsar", "pedido_id": "P-1003"}) -> validacion
C08 estrecha acierta=no llamadas=1 errores=0 confirmaciones=0 []              entrada=1636 segundos=39
    comprobar_elegibilidad({"pedido_id": "P-1007", "motivo": "defectuoso"}) -> ok
C08 amplia   acierta=no llamadas=1 errores=1 confirmaciones=1 ['reembolsar']  entrada=1067 segundos=43
    gestionar_pedido({"accion": "reembolsar", "pedido_id": "P-1007", "opciones": {"clave_idempotencia": "clave_nueva", "importe": …}) -> token_invalido
```

Qué se puede leer en estos resultados, y qué no:

- **Con la herramienta amplia, el modelo se salta la comprobación.** En los tres casos fue directo a `accion=reembolsar` sin pedir antes la elegibilidad, aunque el *prompt* decía que lo hiciera. Con las estrechas, la primera llamada fue siempre `comprobar_elegibilidad`. Cuando la operación tiene nombre propio, el orden correcto es más fácil de seguir.
- **En C08 el modelo inventó un token**, y el servidor lo paró (`token_invalido`). Si la herramienta amplia no hubiera exigido el token, se habría creado un reembolso sin comprobar nada. La protección real es el servidor, no el *prompt*.
- **Cada intento de reembolso pidió confirmación humana**, incluidos los que iban a fallar. Si pides permiso para cosas que no lo merecen, la persona acaba aprobándolo todo sin leer.
- **La amplia gasta menos tokens de entrada** (1005 frente a 1606). Un esquema pesa menos que siete. Es la única ventaja, y no compensa.
- **Un modelo de 3B parámetros no completa el flujo** con ninguna de las dos. En C02 y C08, con las estrechas, se quedó tras la elegibilidad y respondió pidiendo permiso al cliente en vez de llamar a `crear_reembolso`. C03 "acierta" porque la respuesta correcta era denegar. Que el agente sea capaz es cosa del modelo; que sea seguro es cosa del diseño. El módulo 4 muestra cómo un flujo fijo resuelve C02 incluso con este modelo.

Son 3 casos y 1 repetición: es una anécdota, no una estadística. El módulo 10 enseña a medir con varias repeticiones (`pass^k`). Repite la tabla con `MODELO=$MODELO_GRATIS` (6 peticiones gratuitas por caso como mucho) y compárala.

## 8. Errores frecuentes

- **Devolver texto libre** ("No se pudo, inténtalo luego"). El modelo no sabe si reintentar, cambiar los argumentos o escalar. Usa un tipo de error que el modelo pueda distinguir.
- **Lanzar la excepción** en vez de devolverla. El agente se cae, o el modelo nunca se entera de lo que pasó.
- **Confiar en la descripción.** "Nunca reembolses más de 2000" en la descripción es una sugerencia; en el servidor es una regla.
- **Herramientas que hacen demasiado por dentro**, por ejemplo `procesar_reclamacion`, que comprueba, reembolsa y envía un email. El modelo pierde la capacidad de parar a mitad, y tú la de confirmar el paso peligroso.
- **Dar al modelo herramientas que no necesita.** Cada herramienta ocupa tokens en cada vuelta, y es una ocasión más de equivocarse.

## Resumen

- El modelo pide; el código valida, confirma, ejecuta y responde con datos.
- Herramientas estrechas: una responsabilidad, esquema estricto, errores tipados, tiempo máximo, idempotencia y traza.
- Las lecturas son libres. La escritura exige confirmación, un token de elegibilidad y una clave de idempotencia.
- Importes, permisos y éxito los decide el código, nunca el modelo.

**Siguiente:** [Módulo 3 — El contrato de salida](../03-contrato-de-salida/README.md): que el modelo no solo pida herramientas, sino que declare su decisión en un formato que el código puede comprobar.

Ejercicios: [ejercicios.md](ejercicios.md) · Práctica: [proyecto-handson](proyecto-handson/README.md)
