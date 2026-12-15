# Agentes de IA fiables con Gemini 4 Neon: de principiante a producción (61 horas)

Un curso práctico, de básico a avanzado, en **Python primero y TypeScript después**, que sigue el documento *Building Reliable AI Agents with Gemini Neon 4* ([GEMINI.md](GEMINI.md), copia local). Cada sección del documento se convierte en código que se ejecuta, se prueba y **se mide con un modelo real**. Cuando la medición contradice la intuición, el curso cuenta la medición.

La idea central es la del propio documento:

> *"A reliable agent is not a large prompt. It is a software system built around a model."* — GEMINI.md, sección 1

El hilo conductor es una **tienda en línea** con 8 pedidos, pagos, envíos y reembolsos, y **10 casos de soporte** con su resultado esperado. Uno de ellos lleva una inyección de instrucciones escondida. Los agentes del curso informan, reembolsan, rechazan, escalan a una persona y piden datos. Al final, un sistema se califica con **10 casos ocultos** que no se usaron para construirlo.

## Antes de empezar: qué es y qué no es

- **El GEMINI.md no es documentación oficial de Google.** Es una síntesis de ocho vídeos de Google sobre diseño de agentes y ADK (enlaces en [RECURSOS.md](RECURSOS.md)). "Gemini Neon 4" es el nombre del modelo que eligió su autor.
- **El modelo existe y es de pago**: `google/gemini-4-neon` en OpenRouter, 3 $ por millón de tokens de entrada y 15 $ por millón de salida (catálogo público, 15/12/2026). **Todo el curso se construye y se mide con modelos gratuitos**: `llama3.2:3b` en local con Ollama y `gemma-4-31b-it:free` en OpenRouter. Gemini 4 Neon queda preparado detrás de una guardia (`NEON_PERMITIR_PAGO=1`) que impide gastar sin una decisión explícita.
- **Medir con un modelo de 3B es una decisión, no una limitación.** Un modelo pequeño falla mucho y de formas variadas, y eso deja ver qué arregla la arquitectura y qué no. Cuando el curso dice "el grafo pasa 30 de 30 y el agente libre falla", lo dice con el mismo modelo. Con Gemini 4 Neon los números serán mejores; las lecciones, las mismas.
- **No hay vídeos propios ni certificado.** Los vídeos de referencia son los ocho de Google ([RECURSOS.md](RECURSOS.md)). El [examen de práctica](EXAMEN.md) y el [proyecto final](15-proyecto-final/README.md) sirven para comprobar lo aprendido, pero no emiten ningún certificado verificable.

## Requisitos

- Python intermedio (clases, tipos, `asyncio` básico) y línea de órdenes de Linux. Para los módulos 13 y 14, TypeScript básico.
- **Python 3.12 o posterior** (el laboratorio se probó con 3.14), **Node 24** para TypeScript.
- **Ollama** con `llama3.2:3b` y `nomic-embed-text`. Funciona en CPU, despacio: un caso tarda entre 2 y 100 s.
- Opcional: una **clave de OpenRouter**, aunque sea sin saldo (50 peticiones gratuitas al día; el curso se limita a 40). Se guarda en `~/.config/openrouter.env` con permisos 600, nunca en el repositorio ([módulo 0](00-fundamentos/README.md)).

```bash
herramientas/preparar_lab.sh          # una vez: .lab/venv con las versiones fijadas y ts/node_modules
source herramientas/entorno.sh        # en cada terminal (bash o zsh)
python -m pytest herramientas/pruebas # 19 pruebas de la biblioteca, sin red
python -m neon.cuota                  # cuánto cupo gratuito de OpenRouter queda hoy
```

## Temario

| # | Módulo | Horas | Sección del GEMINI.md | Qué se construye | Qué se descubre al medirlo |
|---|---|---|---|---|---|
| 0 | [Fundamentos](00-fundamentos/README.md) | 3 | 1 | Laboratorio, primera llamada, temperatura y semilla, la regla práctica en código | El modelo suma siete importes y se equivoca en 16 pesos, con la misma seguridad que si acertara |
| 1 | [Los modelos de Gemini](01-modelos-gemini/README.md) | 3 | 1, 3 | Un cliente para Ollama, OpenRouter y la API de Gemini; cupo, respaldo, coste y guardia de pago | El modelo gratuito devuelve 429 en cada intento; el razonamiento se come `max_tokens` |
| 2 | [Herramientas](02-herramientas/README.md) | 4 | 4 | Seis herramientas estrechas con esquema estricto, errores tipados, confirmación, token e idempotencia | Con una herramienta amplia, el modelo se salta la elegibilidad e inventa un token, que el servidor rechaza; con las estrechas empieza siempre por comprobar, aunque el de 3B no llega a reembolsar con ninguna |
| 3 | [El contrato de salida](03-contrato-de-salida/README.md) | 3 | 12, 14, 15 | Contrato de decisión, lista de acciones, reglas de coherencia, evidencia | Con esquema, 10 de 10 válidos... y casi todos incoherentes: `needs_input` con una herramienta |
| 4 | [Elegir la arquitectura](04-arquitecturas/README.md) | 3 | 2, 3 | Agente libre frente a flujo fijo; extracción híbrida | Que el modelo lo extraiga todo: 1 de 5. Que el código saque pedido e importe: 5 de 5 |
| 5 | [Grafos](05-grafos/README.md) | 4 | 5 | Motor de grafos con abanico, unión, rutas validadas y pausa humana en SQLite | El enrutador por modelo acierta 3 de 10 sin esquema y 9 de 10 con él; la aprobación se reanuda en otro proceso |
| 6 | [Bucles](06-bucles/README.md) | 3 | 6 | Bucle acotado con evaluador externo; los cuatro fallos | El modelo ignoró la retroalimentación y `fallo_repetido` cortó en 2 vueltas; en la autoevaluación se suspendió a sí mismo un texto que el código aprobaba |
| 7 | [Equipos y traspasos](07-equipos/README.md) | 3 | 7 | Coordinador en código, dos especialistas, traspaso validado con reintento | Los tres traspasos del modelo de 3B, inválidos: escribió una llamada a herramienta |
| 8 | [Contexto y skills](08-contexto-y-skills/README.md) | 3 | 8 | Skills con divulgación progresiva, revisor de skills, mapa del repositorio | El catálogo ocupa el 13 % del manual; el modelo no activó ninguna skill y contradijo a una herramienta |
| 9 | [Memoria](09-memoria/README.md) | 4 | 9 | Cuatro memorias en cuatro almacenes, temas, caducidad, controles del usuario | Dos preferencias contrarias se parecen más (0,85) que dos paráfrasis (0,65-0,81), y el modelo se inventa la evidencia |
| 10 | [Evaluación](10-evaluacion/README.md) | 4 | 10 | Resultado y trayectoria, pass^k, puerta de publicación, calibración del juez | El grafo, 30 de 30; el agente libre, 80 % y la puerta cerrada. El juez LLM dice "no" a todo: su 62 % es el de contestar siempre "no" |
| 11 | [Guardas, CI y observabilidad](11-guardas-ci-observabilidad/README.md) | 4 | 11, 12, 15 | Puertas en orden de coste, 8 trampas contra el *test gaming*, trazas, métricas, revisor | Las 8 trampas se detectan; las trazas, con seudónimos con sal |
| 12 | [De `neon` a ADK](12-adk/README.md) | 4 | 5, 13 | Adaptador de herramientas, `LlmAgent`, `Workflow` con `JoinNode` y `RequestInput`, callbacks | Al reanudar, ADK no repite el nodo pausado: la respuesta humana es su salida |
| 13 | [Agentes en TypeScript](13-typescript/README.md) | 5 | 1, 4, 6 | `ts/neon`: herramientas con zod, bucle, guion, tienda en centavos | Un intento bloqueado por la tienda sigue siendo un fallo de trayectoria |
| 14 | [El sistema en TypeScript](14-typescript-sistema/README.md) | 5 | 3, 5, 7, 10, 12 | Motor de grafos con pausa en disco, contrato y traspaso con zod, evaluación | El mismo modelo de 3B: 8 de 10 como agente libre, 20 de 20 dentro del grafo |
| 15 | [Proyecto final](15-proyecto-final/README.md) | 6 | 16, 18, 19 | Tu sistema, calificado con 10 casos ocultos (75 puntos automáticos + 25 de revisión) | La referencia que pasaba los 10 visibles falló un oculto: el enrutador se escribió mirando los casos |
| | **Total** | **61** | | | |

Cada módulo tiene la misma estructura:

```
NN-modulo/
  README.md               <- la teoría, con las salidas reales del laboratorio
  ejercicios.md           <- ejercicios con la solución plegada (<details>)
  proyecto-handson/
    README.md             <- pasos, pruebas guiadas y checklist
    verificar.sh          <- comprueba el módulo de principio a fin
    soluciones/           <- los programas y sus pruebas (y soluciones/ejercicios/)
```

La biblioteca del curso, [`herramientas/neon/`](herramientas/neon/), se construye módulo a módulo, con un fichero por sección del GEMINI.md: `llm`, `cuota`, `herramientas`, `agente`, `simulador`, `contrato`, `grafo`, `bucle`, `equipo`, `skills`, `memoria`, `evaluar`, `puertas` y `traza`. En TypeScript, [`ts/neon/`](ts/neon/) tiene lo mismo para los módulos 13 y 14. Al terminar tienes un pequeño *harness* de agentes que entiendes línea a línea, y sabes qué te da un framework como ADK y qué no debes delegarle.

## Cómo seguirlo

- **Ritmo.** Unas 6 horas por semana son 10 semanas. Cada módulo es una o dos sesiones: teoría (README), ejercicios y proyecto práctico.
- **Orden.** Los módulos 0 a 6 van en orden. Del 7 al 11 se pueden reordenar, aunque el 10 conviene antes del 11. El 12 necesita el 5. El 13 y el 14 necesitan el 2, el 5 y el 10. El 15, todo lo anterior que quieras usar.
- **Solo TypeScript.** Lee los README de los módulos 0 a 11 (la teoría no depende del lenguaje) y haz los ejercicios del 13 y el 14. Las soluciones en Python te sirven de referencia.
- **Sin Ollama.** Todas las pruebas de cada módulo corren sin red, con modelos de guion. Los `verificar.sh` saltan, y lo dicen, los pasos que necesitan un modelo.

## Verificación

Cada módulo se comprueba con su `proyecto-handson/verificar.sh`, y todos juntos con:

```bash
OPENROUTER_TOPE_DIA=0 herramientas/verificar_todo.sh   # sin gastar cupo de OpenRouter; con Ollama en CPU, más de una hora
```

La salida de cada módulo se guarda en [`herramientas/esperado/`](herramientas/esperado/). Compárala con la tuya.

Todo lo que aparece en los README como "resultado real" se ejecutó en el laboratorio el 15/12/2026, en un portátil con CPU, con estas versiones (fijadas en [`requirements.txt`](requirements.txt) y [`ts/package.json`](ts/package.json)):

| Pieza | Versión |
|---|---|
| Python | 3.14 |
| google-genai | 3.9.0 |
| google-adk | 2.16.1 |
| litellm | 1.113.5 |
| pydantic | 2.14.4 |
| pytest | 9.2.0 |
| Node | 24 |
| @google/genai / zod / typescript | 3.9.0 / 4.6.7 / 7.0.2 |
| Modelos locales | `llama3.2:3b`, `nomic-embed-text` (Ollama) |

**Lo que no se ejecutó**, y por qué:

- **Llamadas a Gemini 4 Neon** (OpenRouter de pago y API de Gemini): son de pago, y el laboratorio no tiene clave de Gemini. El código está, con pruebas sin red de la traducción de formatos y de la guardia de pago.
- **El flujo de CI** ([`ci/agentes.yml`](11-guardas-ci-observabilidad/proyecto-handson/soluciones/ci/agentes.yml)): necesita un repositorio en GitHub. Sus pasos se ejecutan en local con `verificar.sh`.

Los resultados con un modelo pequeño **varían entre ejecuciones**. Cuando un `verificar.sh` depende del modelo, comprueba lo que no debe variar (que no haya efectos indebidos, que la ejecución termine con un motivo) y anota lo demás.

## Más

- [EXAMEN.md](EXAMEN.md): examen de práctica, 40 preguntas con la respuesta plegada.
- [RECURSOS.md](RECURSOS.md): los ocho vídeos fuente, documentación de ADK y de las bibliotecas, glosario.
- [plantillas/](plantillas/): prompt de sistema, prompt del revisor, SKILL.md, caso de evaluación, traspaso y checklist de producción, listas para copiar.
- [MAPA.md](MAPA.md): dónde está cada cosa en el repositorio.
