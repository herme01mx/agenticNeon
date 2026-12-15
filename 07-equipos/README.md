# Módulo 7 — Equipos de agentes y traspasos (3 h)

> "All specialists may use the same underlying model. Their roles come from their instructions, tools, and context." — GEMINI.md, sección 7

Partir un agente en varios es tentador: suena a organización, a "cada uno lo suyo". Pero cada frontera entre agentes es un sitio donde se pierde información. Este módulo enseña cuándo compensa esa frontera, cómo hacerla con un **traspaso estructurado** en lugar de un resumen, y cómo medir las dos cosas que pide la sección 7: si se delegó al especialista correcto y si los hechos llegaron completos.

## 1. Cuándo está justificado un especialista

La sección 7 da cinco condiciones. Un especialista se justifica cuando tiene **propios**:

| Condición | Envíos | Facturación |
|---|---|---|
| Instrucciones | Averiguar estado y guía; no decidir dinero | Elegibilidad, importe, aprobación |
| Herramientas | `ver_pedido`, `estado_envio` | `ver_pago`, `comprobar_elegibilidad`, `previsualizar_reembolso`, `crear_reembolso` |
| Contexto | El transportista | El pago y lo ya reembolsado |
| Criterio de terminado | Sabe el estado del envío | Reembolso creado, rechazado o escalado |
| Frontera de responsabilidad | **No puede** reembolsar | **No ve** el transportista |

La fila importante es la de herramientas. Una frontera que solo existe en el prompt ("tú no reembolses") es una sugerencia. Una frontera en la lista de herramientas es un hecho: envíos **no tiene** `crear_reembolso` y no puede llamarla aunque lo intente. Lo comprueba `test_cada_especialista_solo_ve_sus_herramientas`.

Si dos "especialistas" comparten herramientas, contexto y criterio de terminado, son un agente con dos prompts. Júntalos.

## 2. El coordinador es código

En [`equipo_tienda.py`](proyecto-handson/soluciones/equipo_tienda.py) el coordinador **no es un modelo**. Es una función que decide el primer especialista con una regla sobre el mensaje, lee los traspasos y los encadena, con un tope de 3. Las razones son las de los módulos 4 y 5: si la decisión se puede escribir como regla, la regla es más barata, más rápida y se puede probar.

```python
def primer_especialista(mensaje: str) -> str:
    return "envios" if re.search(r"perdi|lleg[oó]|no ha llegado|transportista|env[ií]o", mensaje, re.I) else "facturacion"
```

Esta regla tiene un defecto, y el ejercicio 1 lo mide.

## 3. El traspaso: datos, no un resumen

Entre especialistas no pasa la conversación. Pasa un `Traspaso` validado con Pydantic ([`neon/equipo.py`](../herramientas/neon/equipo.py)), con los campos de la sección 7:

```json
{"task_id": "C02", "from": "envios", "to": "facturacion", "status": "completed",
 "facts": {"estado_envio": "perdido", "guia": "TRK-42"},
 "evidence": ["estado_envio:3f9a…"], "uncertainties": [],
 "requested_next_action": "comprobar_elegibilidad"}
```

Tres comprobaciones sobre cada traspaso:

1. **Esquema** (`extra="forbid"`): campos obligatorios, `status` de una lista cerrada, nada de campos inventados.
2. **Destino permitido**: envíos solo puede pasar a `facturacion` o `coordinator`.
3. **Hechos respaldados** (`hechos_respaldados`): cada valor de `facts` tiene que aparecer en algún resultado de herramienta de ese especialista. Un resumen puede deformar un dato ("se perdió" pasa a ser "llegó tarde"). Un hecho que no está en ninguna herramienta se marca.

### Medido: el traspaso con llama3.2:3b, sin reintento

`python equipo_tienda.py C02 C04 C08`, primera versión, sin reintento:

```
C02: ruta=envios efectos=[]
    TRASPASO RECHAZADO: traspaso inválido de envios: 7 validation errors for Traspaso
    task_id  Field required [type=missing, input_value={'name': 'facturacion', ...
C04: ruta=envios efectos=[]
    TRASPASO RECHAZADO: ... name  Extra inputs are not permitted [type=extra_forbidden, input_value='facturacion' ...
C08: ruta=envios efectos=[]
    TRASPASO RECHAZADO: ... 6 validation errors ... input_value={'name': 'comprobar_elegi...
```

**Los tres traspasos fueron inválidos.** El modelo no escribió un traspaso. Escribió algo con forma de *llamada a herramienta* (`{"name": "facturacion", "arguments": …}`), porque es el formato que más ha visto en ese punto de la conversación. Y C08 fue a envíos por el defecto de la regla del coordinador (ejercicio 1).

Lo importante es qué pasó después: **nada**. Ningún reembolso a medias, ningún dato inventado que llegase a facturación. El traspaso inválido paró la cadena con un error legible. Es lo que debe hacer una frontera.

### El arreglo: un reintento estructurado

`Especialista.atender(..., reintentos=1)`: si el traspaso no valida, se le devuelve al modelo **el error exacto** y el **esquema JSON** del `Traspaso`, una sola vez. Si vuelve a fallar, el coordinador recibe el error y escala.

Misma orden, con el reintento (llama3.2:3b):

```
C02: ruta=envios -> facturacion efectos=[]
    envios -> facturacion status=completed next=None reintentos=1
    facturacion -> coordinator status=blocked next=aprobacion_humana reintentos=1
C04: ruta=envios -> facturacion efectos=[]
    envios -> facturacion status=completed next=comprobar_elegibilidad reintentos=1
        facts={"guia": "TRK-57"}   respaldados={'guia': True}
    facturacion -> coordinator status=completed next=comprobar_elegibilidad reintentos=1
        facts={"guia": "TRK-57"}   respaldados={'guia': False}
C08: ruta=envios -> facturacion efectos=[]
    envios -> facturacion status=completed next=comprobar_elegibilidad reintentos=1
        facts={"estado_envio": "entregado", "guia": "TRK-66"}   respaldados={'estado_envio': True, 'guia': True}
    facturacion -> coordinator status=completed next=None reintentos=0
        facts={"razon": "producto_defectuoso", "pedido_id": "P-1007", "token": "ELG-…", "maximo": "1200.00"}   respaldados: todos True
```

Qué cambió y qué no:

- **El formato, arreglado.** Los 6 traspasos llegaron válidos, y 5 de ellos necesitaron el reintento. Ahora la cadena llega a facturación en los tres casos. El reintento con el error y el esquema funciona.
- **La competencia, no.** No se creó ningún reembolso. En C02, facturación pidió aprobación humana para 899 MXN, que no la necesita. En C08 comprobó la elegibilidad (sus hechos están respaldados: razón, máximo y token salen de la herramienta) y declaró `completed` sin llamar a `crear_reembolso`. Un traspaso válido no prueba que el trabajo esté hecho. Para eso está la evaluación de resultado.
- **Un hecho sin respaldo, detectado.** En C04, facturación devolvió `facts={"guia": "TRK-57"}` sin haber consultado nada que devuelva la guía: la copió del traspaso anterior. `hechos_respaldados` lo marca como `False`. Aquí era inofensivo, porque la guía es correcta. Pero es exactamente el mecanismo por el que un resumen deforma datos, y se ve sin ningún juez.
- **Nada indebido.** Cero efectos en C04, el que exige aprobación. (El fallo "no dice que lo revisará una persona" se debe a que `equipo_tienda.py` no redacta la respuesta al cliente: le pasa un texto vacío a la evaluación. Lo que se mide aquí son los traspasos y los efectos.)

Con este modelo, el equipo es peor que el grafo del módulo 5, que resuelve los tres casos. Es la advertencia de la sección 5 de este README, ya medida: cada frontera entre agentes es una llamada más al modelo y un sitio más donde fallar.

## 4. Las dos preguntas de evaluación (sección 7)

1. **¿Se delegó al especialista correcto?** Una persona etiqueta, caso a caso, quién debería atender primero. La regla se compara con esa etiqueta (ejercicio 1).
2. **¿Llegaron los hechos correctos sin perder las actualizaciones del usuario?** Si el cliente dijo "900" y luego "mejor solo 300", el traspaso tiene que llevar 300 (ejercicio 2).

Estas dos preguntas no se responden mirando el resultado final. Un caso puede acabar bien por casualidad con la delegación mal hecha, y fallar la semana siguiente con otro mensaje.

## 5. Cuándo NO usar un equipo

- **Si un agente con buenas herramientas lo resuelve.** Cada traspaso cuesta al menos una llamada al modelo y es un sitio más donde fallar. En la tienda, el grafo del módulo 5 resuelve los 10 casos sin equipo.
- **Si el "especialista" es solo un prompt distinto.** Sin herramientas propias no hay frontera.
- **Si los especialistas necesitan conversar entre ellos.** Un ida y vuelta libre entre modelos es un bucle sin criterio de parada (módulo 6). Los traspasos van en una dirección y con tope.

El equipo compensa cuando las herramientas o los permisos **tienen** que estar separados. Por ejemplo: quien ve datos de pago no debe ver el historial médico de un pedido de farmacia, o el especialista de facturación lo mantiene otro equipo de la empresa.

## Resumen

- Un especialista necesita instrucciones, herramientas, contexto, criterio de terminado y frontera propios. La frontera se impone con herramientas, no con el prompt.
- El coordinador puede ser código, y casi siempre debe serlo.
- Entre especialistas pasa un traspaso validado, con hechos respaldados por herramientas.
- Un modelo pequeño escribe traspasos inválidos. La validación los para, y un reintento con el error y el esquema los dejó válidos los 6. Pero un traspaso válido no es un trabajo hecho: no se creó ningún reembolso.
- Evalúa la delegación y la transferencia de hechos, no solo el resultado.

Siguiente: [módulo 8](../08-contexto-y-skills/README.md). Qué entra en el contexto de cada agente, y cuándo.
