# Ejercicios — Módulo 2

Soluciones en [`proyecto-handson/soluciones/ejercicios/`](proyecto-handson/soluciones/ejercicios/). Las tres se comprueban sin modelo: `pytest ejercicios/`.

## 1. Una herramienta estrecha nueva: `rastrear_guia`

Los clientes preguntan "¿dónde está mi paquete?" y `estado_envio` solo da el estado. Diseña `rastrear_guia(guia)`, que devuelva los eventos del transportista para una guía como `TRK-42`. Requisitos: esquema estricto, que una guía mal formada no llegue a ejecutarse, un error tipado si la guía no existe y un tiempo máximo de 3 s.

<details><summary>Solución</summary>

✅ [`rastreo.py`](proyecto-handson/soluciones/ejercicios/rastreo.py):

```python
class EntradaGuia(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guia: str = Field(pattern=r"^TRK-\d+$", description="Guía del transportista, por ejemplo TRK-42")

def _rastrear(e):
    if e.guia not in TRANSPORTISTA:
        raise ErrorHerramienta("no_encontrado", f"el transportista no conoce la guía {e.guia}")
    return {"guia": e.guia, "eventos": TRANSPORTISTA[e.guia]}

rastrear_guia = Herramienta("rastrear_guia", "Devuelve los eventos del transportista para una guía (solo lectura).",
                            EntradaGuia, _rastrear, timeout=3)
```

La prueba comprueba tres cosas:

- `{"guia": "42"}` da `validacion` y la función no llega a ejecutarse;
- `{"guia": "TRK-99"}` da `no_encontrado`;
- `{"guia": "TRK-42", "urgente": true}` da `validacion` por el campo extra.

Es de solo lectura: no lleva `efecto` ni confirmación. Fíjate en que **no** es `rastrear(pedido_o_guia)`. Si un campo admite dos cosas, el modelo tiene que adivinar cuál le das.
</details>

## 2. Una confirmación que deja rastro

En producción no basta con que alguien diga "sí". Hay que poder responder, semanas después, a "¿quién aprobó este reembolso y qué vio al aprobarlo?". Escribe un `Aprobador` que se pueda pasar como `confirmar` y que:

1. emita `approval_requested` y `approval_received` en la traza (los nombres son los de la sección 12 del GEMINI.md);
2. guarde quién aprobó, la herramienta, los argumentos validados y la decisión;
3. **no** deje el token de elegibilidad en la traza.

<details><summary>Solución</summary>

✅ [`confirmacion.py`](proyecto-handson/soluciones/ejercicios/confirmacion.py):

```python
class Aprobador:
    def __init__(self, traza, quien, decide):
        self.traza, self.quien, self.decide = traza, quien, decide
        self.registro = []

    def __call__(self, herramienta, entrada) -> bool:
        args = entrada.model_dump()
        self.traza.evento("approval_requested", herramienta=herramienta.nombre, args=args)
        ok = bool(self.decide(herramienta.nombre, args))
        self.traza.evento("approval_received", herramienta=herramienta.nombre, aprobado=ok, quien=self.quien)
        self.registro.append({"herramienta": herramienta.nombre, "args": args, "aprobado": ok, "quien": self.quien})
        return ok
```

El punto 3 no lo resuelve el `Aprobador`, sino la traza. `Traza.evento()` pasa todo por `redactar()`, que enmascara las claves con nombres sensibles (`token`, `password`, `api_key`…) y los patrones conocidos (`ELG-…`, `sk-…`, emails, tarjetas). La prueba lo comprueba así: `"ELG-" not in json.dumps(traza.eventos)`. El registro de auditoría, en cambio, sí guarda los argumentos completos. Es otro almacén, con otros permisos.
</details>

## 3. Que el modelo no decida el importe

Una variante de C08: el pedido P-1007 costó 1200 MXN y el cliente pide 1300. Escribe una prueba, con un modelo simulado, que demuestre que, aunque el modelo pida `crear_reembolso` con 1300 y la persona lo apruebe, **no se crea nada**. Comprueba también que el agente se detiene en lugar de insistir para siempre.

<details><summary>Solución</summary>

✅ `test_3_el_modelo_no_decide_el_importe` en [`test_ejercicios.py`](proyecto-handson/soluciones/ejercicios/test_ejercicios.py):

```python
t = Tienda()
tok = t.comprobar_elegibilidad("P-1007", "defectuoso")["token"]          # un token VÁLIDO
de_mas = dict(pedido_id="P-1007", importe="1300.00", token=tok, clave_idempotencia="k-1007")
r = ejecutar_agente(Guion([pide("crear_reembolso", **de_mas)], repetir_ultimo=True), "x", herramientas(t),
                    confirmar=lambda h, e: True)                          # la persona aprueba
assert r.pasos[0].resultado["error"]["tipo"] == "importe_invalido"
assert r.motivo == "fallos_repetidos" and t.efectos == []
```

Hay dos defensas, y son independientes:

- **la tienda** compara con el máximo reembolsable (total menos lo ya reembolsado), aunque haya token y aprobación;
- **el bucle** corta con `fallos_repetidos` cuando el modelo repite la misma llamada fallida (`Presupuesto.max_fallos_repetidos=2`). Sin ese corte, un modelo terco gastaría todas las vueltas, lo que es uno de los 4 fallos de bucle del [módulo 6](../06-bucles/README.md).

La aprobación humana no sustituye a la validación. La persona puede aprobar sin mirar. El servidor no se cansa.
</details>

## 4. Pregunta de diseño: ¿qué herramientas le darías?

Un agente de una aerolínea debe poder: consultar una reserva, ver asientos libres, cambiar de asiento (gratis), cambiar de vuelo (con coste) y cancelar (con reembolso parcial). Diseña las herramientas: nombres, entradas, cuáles tienen efectos, cuáles requieren confirmación y qué token o comprobación previa exige cada escritura.

<details><summary>Una propuesta</summary>

| Herramienta | Efecto | Confirmación | Exige |
|---|---|---|---|
| `ver_reserva(localizador)` | no | no | — |
| `asientos_libres(vuelo_id)` | no | no | — |
| `cambiar_asiento(localizador, pasajero_id, asiento)` | sí | no (gratuito y reversible) | idempotencia |
| `cotizar_cambio(localizador, vuelo_nuevo)` | no | no | devuelve `precio` y `cotizacion_token` |
| `cambiar_vuelo(localizador, cotizacion_token, clave)` | sí | **sí** | el token de una cotización vigente |
| `cotizar_cancelacion(localizador)` | no | no | devuelve `reembolso` y `cancelacion_token` |
| `cancelar(localizador, cancelacion_token, clave)` | sí | **sí** | el token |

Las ideas clave:

- **Cotizar y ejecutar por separado.** Es el mismo patrón que `previsualizar_reembolso` y `crear_reembolso`.
- **El precio sale de la cotización, no del modelo.** La escritura recibe el token de la cotización, no un importe.
- **La confirmación se reserva para lo que es caro o irreversible.** Pedirla para cambiar de asiento enseñaría a la persona a aprobar sin leer.
</details>
