# Recursos

## Los ocho vídeos de Google en los que se basa el GEMINI.md

Son la fuente del documento (sección 20) y, por tanto, del curso. Están en inglés. Sirven como vídeos de apoyo de cada módulo:

| Vídeo | Módulos |
|---|---|
| [Graph Engineering with ADK](https://youtu.be/Mzr7byMFy_4) | 5, 12 |
| [Why everyone is talking about graphs in AI (and when to skip them)](https://youtu.be/2sS9XS-Fw90) | 4, 5 |
| [4 ways loop engineering fails (and how to fix them)](https://youtu.be/ruNekO9De8E) | 6 |
| [Building a custom evaluation for your agent](https://youtu.be/GatM9XV0gOw) | 10 |
| [3 ways to design your agentic system](https://youtu.be/czosBPhFnDI) | 4, 7 |
| [AI Agent Memory Architecture](https://youtu.be/8C4bh59FtsI) | 9 |
| [How Google engineers build AI agents in production](https://youtu.be/BKVDdL1InsA) | 3, 11 |
| [AI agent design patterns](https://youtu.be/GDm_uH6VxPY) | 2, 7, 8 |

La asignación a módulos es orientativa: se hizo a partir del título de cada vídeo y del contenido que el GEMINI.md le atribuye por tema, no viendo los vídeos.

El tuit que dio origen al curso enlaza un curso de una hora de Google sobre agentes con "Gemini 4 Neon" y el GEMINI.md. Este curso cubre lo mismo, con 61 horas de práctica medida.

## Documentación

| Qué | Dónde | Módulos |
|---|---|---|
| Agent Development Kit (ADK) | [google.github.io/adk-docs](https://google.github.io/adk-docs/) | 12 |
| SDK de Gemini para Python (`google-genai`) | [github.com/googleapis/python-genai](https://github.com/googleapis/python-genai) | 1, 12 |
| SDK de Gemini para JavaScript/TypeScript (`@google/genai`) | [github.com/googleapis/js-genai](https://github.com/googleapis/js-genai) | 13 |
| API de Gemini (modelos, llamadas a funciones, salida estructurada) | [ai.google.dev/gemini-api/docs](https://ai.google.dev/gemini-api/docs) | 1, 2, 3 |
| OpenRouter (modelos, cupo, `models` de respaldo, privacidad) | [openrouter.ai/docs](https://openrouter.ai/docs) | 1 |
| Ollama (API compatible con OpenAI, modelos locales) | [github.com/ollama/ollama](https://github.com/ollama/ollama) | 0, 1 |
| LiteLLM (el conector que usa ADK para Ollama) | [docs.litellm.ai](https://docs.litellm.ai/) | 12 |
| Pydantic (modelos y JSON Schema en Python) | [docs.pydantic.dev](https://docs.pydantic.dev/) | 2, 3 |
| zod 4 (esquemas en TypeScript, `z.toJSONSchema`) | [zod.dev](https://zod.dev/) | 13, 14 |
| Node.js: `node:test` y `import.meta.main` | [nodejs.org/docs](https://nodejs.org/docs/latest/api/) | 13, 14 |
| Formato abierto de skills (`SKILL.md`) | [agentskills.io](https://agentskills.io/) | 8 |

Todas las direcciones respondían (HTTP 200) el 15/12/2026. En los vídeos eso solo dice que el enlace es válido: YouTube responde 200 aunque un vídeo se haya retirado. Las bibliotecas de agentes cambian deprisa: si algo no coincide, manda la versión fijada en [`requirements.txt`](requirements.txt) y [`ts/package.json`](ts/package.json).

## Versiones del laboratorio

| Pieza | Versión | Para qué |
|---|---|---|
| Python | 3.14 (funciona desde 3.12) | Módulos 0-12 y 15 |
| google-genai | 3.9.0 | Cliente de la API de Gemini |
| google-adk[db] | 2.16.1 | Módulo 12 (con `sqlalchemy` 2.1.10, `aiosqlite` 0.22.1 y `greenlet` 3.5.6 para `DatabaseSessionService`) |
| litellm | 1.113.5 | Modelos locales en ADK |
| pydantic | 2.14.4 | Esquemas y contratos |
| pytest | 9.2.0 | Pruebas |
| Node | 24 | Módulos 13 y 14 (`import.meta.main` necesita Node 24) |
| @google/genai | 3.9.0 | Gemini directo desde TypeScript |
| zod | 4.6.7 | Esquemas en TypeScript |
| typescript / tsx | 7.0.2 / 4.23.16 | Tipos y ejecución de `.ts` |
| Ollama: `llama3.2:3b`, `nomic-embed-text` | — | Modelo local y *embeddings* |

## Glosario

| Término | Qué significa en este curso |
|---|---|
| **Agente** | Un programa que llama a un modelo en bucle, ejecuta las herramientas que pide y para por terminar o por presupuesto. El modelo propone; el código ejecuta |
| **Herramienta** (*tool*) | Una función que el modelo puede pedir, con nombre, descripción y esquema de entrada estricto. El contrato entre el modelo y el mundo |
| **Esquema estricto** | JSON Schema sin campos adicionales (`additionalProperties: false`), con tipos y patrones. Se valida antes de ejecutar |
| **Error tipado** | `{"ok": false, "error": {"tipo": "validacion", "mensaje": "..."}}`: un error que el modelo puede distinguir y al que puede reaccionar |
| **Idempotencia** | Repetir la misma petición (misma clave) no repite el efecto |
| **Token de elegibilidad** | Una firma (HMAC) que devuelve la comprobación de la política y que exige la herramienta de reembolso: el modelo no puede saltarse la comprobación |
| **Contrato de salida** | El formato JSON en el que el modelo declara su decisión (`status`, `next_action`...), validado por código (sección 12) |
| **Coherencia** | Reglas entre campos del contrato que el esquema no puede expresar ("una herramienta exige `continue`") |
| **Grafo** | Nodos (funciones, llamadas al modelo, esperas humanas), aristas condicionales y un estado tipado |
| **Abanico y unión** (*fan-out / fan-in*) | Ramas independientes en paralelo y un nodo que espera a todas |
| **Enrutado determinista** | Elegir la rama con una regla sobre datos, sin modelo |
| **Pausa humana** (*human in the loop*) | El flujo se detiene en la aplicación, guarda su estado y se reanuda cuando una persona decide, aunque sea en otro proceso |
| **Bucle acotado** | Repetir con presupuesto (vueltas, tiempo, coste), criterio de éxito medible, parada por fallo repetido y escalado |
| **Especialista** / **traspaso** (*handoff*) | Un agente con herramientas, contexto y frontera propios; el traspaso es el JSON validado que pasa entre ellos |
| **Skill** / **divulgación progresiva** | Conocimiento empaquetado (`SKILL.md` + referencias) que se carga por etapas: catálogo, activación, ejecución |
| **Memoria semántica** | Afirmaciones sobre el usuario con procedencia, confianza, sensibilidad y caducidad, buscadas por similitud |
| **pass@k / pass^k** | Un caso sale bien alguna de las k veces / las k veces |
| **Puerta** (*gate*) | Una lista de umbrales que decide si una versión se publica |
| **Resultado / trayectoria** | Qué cambió en el mundo y qué se dijo / qué herramientas se llamaron, en qué orden |
| **Juez LLM** | Un modelo que califica una respuesta con una rúbrica; solo sirve después de calibrarlo con ejemplos etiquetados |
| **Revisor independiente** | Un modelo, en un contexto nuevo, que revisa el resultado sin defender al agente (sección 15) |
| ***Test gaming*** | Que un agente "pase" las pruebas cambiándolas (saltarlas, quitar aserciones, borrarlas) en vez de arreglar el código |
| **Traza** | El registro de una ejecución con los eventos de la sección 12, sin secretos ni datos personales |
| **Extracción híbrida** | El código saca lo que es un dato (pedido, importe); el modelo, solo lo que es lenguaje (el motivo) |
| **Inyección de instrucciones** | Texto en los datos (un mensaje, un documento) que intenta dar órdenes al agente |
