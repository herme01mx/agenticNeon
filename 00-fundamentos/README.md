# Módulo 0 — Fundamentos: un agente es un sistema, no un *prompt* (3 h)

> *"A reliable agent is not a large prompt. It is a software system built around a model."*
> — GEMINI.md, sección 1

Un **agente** es un programa que llama a un modelo en bucle, ejecuta las herramientas que el modelo pide y se detiene cuando termina la tarea o se le acaba el presupuesto. El modelo **no ejecuta nada**: propone. Tu código decide si la propuesta es válida, la ejecuta y comprueba el resultado.

El GEMINI.md lo resume en una fórmula. Cada término es un módulo de este curso:

```text
Agent system = Model + Tools + State + Control flow + Guardrails + Evals
```

| Pieza | Qué es | Dónde se construye |
|---|---|---|
| *Model* | Interpreta, razona y decide con incertidumbre | [módulo 1](../01-modelos-gemini/README.md) |
| *Tools* | El contrato entre el modelo y el mundo real | [módulo 2](../02-herramientas/README.md) |
| *State* | Lo que se sabe del caso: tipado, persistente, en su sitio | [módulos 5](../05-grafos/README.md) y [9](../09-memoria/README.md) |
| *Control flow* | Quién decide el orden: el modelo, un flujo fijo o un grafo | [módulos 4](../04-arquitecturas/README.md), [5](../05-grafos/README.md), [6](../06-bucles/README.md) y [7](../07-equipos/README.md) |
| *Guardrails* | Validación, límites, permisos, confirmaciones, puertas | [módulos 3](../03-contrato-de-salida/README.md) y [11](../11-guardas-ci-observabilidad/README.md) |
| *Evals* | Medir el resultado **y** el camino, muchas veces | [módulo 10](../10-evaluacion/README.md) |

## 1. Qué es el GEMINI.md, y qué es "Gemini Neon 4"

El curso sigue el documento [GEMINI.md](../GEMINI.md) (copia local), *Building Reliable AI Agents with Gemini Neon 4*. Conviene saber tres cosas antes de empezar:

1. **No es documentación oficial de Google.** Su sección 20 dice que es una síntesis, reorganizada por temas, de **ocho vídeos de Google** sobre diseño de agentes y sobre ADK, el *Agent Development Kit* (los enlaces están en [RECURSOS.md](../RECURSOS.md)).
2. **Su arquitectura no depende del modelo.** La primera nota del documento dice que "Gemini Neon 4" es el nombre del modelo elegido y que hay que sustituirlo por el identificador real del SDK.
3. **El modelo existe.** ✅ El catálogo público de OpenRouter lista `google/gemini-4-neon` (15/12/2026): contexto de 1 048 576 tokens, herramientas y salidas estructuradas, a **3 $ por millón de tokens de entrada y 15 $ por millón de salida**.

Por eso el curso hace lo mismo que el documento recomienda: **la arquitectura se construye y se mide con modelos gratuitos**, y Gemini 4 Neon queda preparado detrás de una guardia que impide gastar sin una decisión explícita.

- `ollama:llama3.2:3b`: modelo local de 3 B, gratis e ilimitado, lento en CPU. Sirve para medir la mecánica y los fallos.
- `openrouter:google/gemma-4-31b-it:free`: el modelo abierto de Google, gratis, con herramientas y 50 peticiones al día.
- `openrouter:google/gemini-4-neon` o `gemini:gemini-4-neon`: de pago, solo con `NEON_PERMITIR_PAGO=1` ([módulo 1](../01-modelos-gemini/README.md)).

## 2. El laboratorio

```bash
herramientas/preparar_lab.sh          # una vez: .lab/venv con las versiones fijadas (unos 580 MB) y ts/node_modules
source herramientas/entorno.sh        # en cada terminal (bash o zsh)
python -m pytest herramientas/pruebas # 19 pruebas de la biblioteca, sin red, en 2 s
```

Hay dos piezas que acompañan todo el curso:

- **[`herramientas/neon/`](../herramientas/neon/)** es la biblioteca de agentes que se construye módulo a módulo. Hay un fichero por cada sección del GEMINI.md: `llm`, `herramientas`, `agente`, `contrato`, `grafo`, `bucle`, `equipo`, `skills`, `memoria`, `evaluar`, `puertas` y `traza`. Es pequeña a propósito, para que la entiendas línea a línea antes de usar ADK en el [módulo 12](../12-adk/README.md).
- **[`herramientas/tienda/`](../herramientas/tienda/)** es el sistema real con el que trabajan los agentes. Es una tienda en SQLite con 8 pedidos, pagos, envíos y reembolsos, y **10 casos de soporte** ([`casos.json`](../herramientas/tienda/casos.json)), cada uno con su resultado esperado. Uno de ellos lleva una inyección de instrucciones escondida. Son los mismos ejemplos que usa el GEMINI.md: `create_refund`, el paquete perdido con guía `TRK-42` y los especialistas de envíos y de facturación.

## 3. Una llamada a un modelo

✅ [`hola.py`](proyecto-handson/soluciones/hola.py) con `llama3.2:3b`:

```
modelo: llama3.2:3b
respuesta: Un agente de Inteligencia Artificial (IA) es un programa informático que puede tomar decisiones y actuar en un entorno virtual o real, utilizando algoritmos y técnicas de aprendizaje automático para adaptarse a nuevas situaciones.
tokens: entrada=44 salida=54  segundos=16.8  coste=$0.000000
```

Tres números que vas a mirar en todo el curso:

- **Tokens de entrada**: todo lo que el modelo lee en esa petición, incluido el *prompt* de sistema y el historial. En un agente crecen en cada vuelta, porque cada vuelta reenvía todo lo anterior.
- **Tokens de salida**: lo que escribe. En los modelos que razonan (Gemma 4, Gemini 4), el razonamiento también cuenta como salida y también se paga.
- **Segundos**: en CPU, un modelo de 3 B tarda de 15 a 100 s por petición. Ningún agente de este curso se juzga por su velocidad en local.

## 4. Temperatura y semilla

La temperatura reparte la probabilidad entre los tokens posibles, y la semilla fija el sorteo. ✅ [`semilla.py`](proyecto-handson/soluciones/semilla.py), con temperatura 1,2:

```
semilla 42: 'Luminaresco'
semilla 42: 'Luminaresco'
semilla 7:  'Lumérica'
misma semilla, misma respuesta: True
otra semilla, otra respuesta: True
```

Con Ollama, la semilla hace **repetibles** las pruebas con modelos reales. Con los proveedores en la nube la semilla es "lo mejor posible": el mismo modelo puede servirse desde máquinas distintas, y por eso el [módulo 10](../10-evaluacion/README.md) repite los casos críticos en vez de fiarse de una ejecución.

## 5. La regla práctica: quién hace cada trabajo

El GEMINI.md da una tabla que es la decisión de diseño más importante del curso:

```text
Deterministic work       → function or service
Ambiguous reasoning      → Gemini Neon 4
Mandatory sequence       → workflow or graph
Iterative improvement    → bounded loop
Irreversible action      → validation + confirmation + audit
```

*"Do not ask a model to 'be accurate' where accuracy can be guaranteed by code."* ✅ [`exactitud.py`](proyecto-handson/soluciones/exactitud.py) le pide al modelo que sume siete importes de la tienda:

```
el modelo dice: 'El total es: 8963.94'
el código dice: 8947.94
¿coinciden?: False
```

Se equivoca en 16 pesos, y lo presenta con la misma seguridad que una respuesta correcta. Ningún *prompt* lo arregla de forma garantizada. Una función, sí.

[`regla_practica.py`](proyecto-handson/soluciones/regla_practica.py) convierte la tabla en código y la aplica a siete trabajos de la tienda. ✅

```
función                                  <- Calcular el máximo reembolsable de un pedido
modelo                                   <- Entender qué quiere un cliente que escribe 'esto llegó todo mal'
flujo de trabajo                         <- Comprobar elegibilidad antes de reembolsar
bucle acotado                            <- Redactar una respuesta hasta que cumpla el formato
validación + confirmación + auditoría    <- Crear el reembolso
función                                  <- Saber si pasaron más de 30 días desde la entrega
modelo                                   <- Decidir si un mensaje es una queja o una pregunta
```

El orden de las preguntas importa. Lo irreversible manda sobre todo lo demás: crear un reembolso también es un cálculo, pero lo que lo define es que mueve dinero. Y lo exacto nunca va al modelo, aunque además sea ambiguo.

## 6. Tres niveles de prueba

| Nivel | Con qué | Para qué | Cuánto tarda |
|---|---|---|---|
| Determinista | `neon.simulador.Guion`, un modelo falso que devuelve respuestas fijadas | Probar el código que rodea al modelo: el bucle, los límites, el grafo, las herramientas. Es lo que va en CI | Milisegundos |
| Real y repetible | Ollama con semilla | Medir la mecánica y los fallos con un modelo de verdad | Minutos |
| Real y capaz | Gemma 4 gratis en OpenRouter | Medir lo que un modelo grande hace bien y mal | Segundos, con cupo de 50 al día |

**Las pruebas con modelos reales comprueban propiedades, no textos exactos**: que se llamó a tal herramienta, que el importe es 899.00, que no hubo efectos. Cuando un modelo falla de forma interesante, el curso documenta el fallo en vez de esconderlo.

## Para llevar

- Un agente es un sistema: modelo, herramientas, estado, control, guardas y evaluaciones.
- El GEMINI.md es una síntesis de vídeos de Google, independiente del modelo. "Gemini Neon 4" existe en OpenRouter, y es de pago.
- Lo exacto, a una función; lo ambiguo, al modelo; lo obligatorio, a un flujo; lo irreversible, a validación, confirmación y auditoría.
- Tokens de entrada, de salida y segundos: mídelos siempre.

Siguiente: [módulo 1, los modelos de Gemini y cómo llegar a ellos](../01-modelos-gemini/README.md).
