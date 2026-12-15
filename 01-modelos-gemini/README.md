# Módulo 1 — Los modelos de Gemini y cómo llegar a ellos (3 h)

El GEMINI.md usa "Gemini Neon 4" como el componente que razona, y pide sustituirlo por el identificador real del SDK. Este módulo responde a tres preguntas prácticas: qué modelos hay, por qué camino se llega a ellos y cuánto cuestan. También explica cómo trabajar con ellos sin gastar dinero por accidente.

## 1. La familia, con precios

✅ [`catalogo.py`](proyecto-handson/soluciones/catalogo.py) lee el catálogo público de OpenRouter. Es un GET sin clave, así que no gasta cupo. Resultado del 15/12/2026, abreviado:

```
modelo                                   $/M entrada $/M salida  contexto  herramientas
google/gemini-3.5-flash-lite                    0.30       2.50   1048576  sí
google/gemini-3.8-flash                         0.83       4.12   1048576  sí
google/gemini-4-argon                           4.00      20.00   1048576  sí
google/gemini-4-carbon                          4.00      20.00   1048576  sí
google/gemini-4-hydrogen                        1.50       7.50   1048576  sí
google/gemini-4-neon                            3.00      15.00   1048576  sí
google/gemma-4-26b-a4b-it:free                  0.00       0.00    262144  sí
google/gemma-4-31b-it                           0.20       0.40    262144  sí
google/gemma-4-31b-it:free                      0.00       0.00    262144  sí
```

- **Gemini 4 Neon** es, según su propia descripción en el catálogo, un modelo "rápido, de precio medio, de la familia Gemini 4, pensado para programación y trabajo agéntico". La salida cuesta cinco veces más que la entrada.
- **Gemini 3.5 Flash Lite** se describe como adecuado "para subagentes que ejecutan tareas concretas dentro de flujos multiagente": cuesta diez veces menos.
- **Gemma 4** es la familia de modelos abiertos de Google: los pesos son públicos, se puede ejecutar en local y en OpenRouter tiene variantes `:free`. Es la que usa este curso para medir con un modelo grande sin pagar.

Que haya varios modelos importa para el diseño. En un sistema bien hecho, no todos los nodos necesitan el modelo caro: un enrutador o un especialista pueden usar uno barato, y el razonamiento difícil el bueno (módulos [5](../05-grafos/README.md) y [7](../07-equipos/README.md)).

## 2. Tres caminos

| Camino | Cómo | Cuándo |
|---|---|---|
| **API de Gemini directa** | SDK oficial `google-genai`, clave de [Google AI Studio](https://aistudio.google.com) | Producción con Google, funciones propias de Gemini (caché de contexto, búsqueda, *live*) |
| **OpenRouter** | API de Chat Completions, una clave para cientos de modelos | Comparar modelos, respaldos entre proveedores, modelos gratuitos |
| **Local** | Ollama | Gratis e ilimitado, datos que no salen de tu máquina, desarrollo |

`neon.llm.crear()` da la misma interfaz para los tres. El agente no sabe con qué modelo habla:

```python
crear("ollama:llama3.2:3b")
crear("openrouter:google/gemma-4-31b-it:free")
crear("openrouter:google/gemini-4-neon")     # PagoNoAutorizado sin NEON_PERMITIR_PAGO=1
crear("gemini:gemini-4-neon")                # API directa: también protegida
```

### La API directa con `google-genai`

El SDK actual es **`google-genai`** (versión 3.9.0). El antiguo `google-generativeai`, con `genai.GenerativeModel(...)`, es el que aparece en muchos tutoriales viejos, y **no** es el que usa ADK. Lo esencial:

```python
from google import genai
from google.genai import types

cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
r = cliente.models.generate_content(
    model="gemini-4-neon",
    contents=[types.Content(role="user", parts=[types.Part(text="¿Dónde está P-1001?")])],
    config=types.GenerateContentConfig(
        system_instruction="Eres soporte de una tienda...",
        tools=[types.Tool(function_declarations=[types.FunctionDeclaration(
            name="estado_envio", description="...", parameters_json_schema={...})])],
        temperature=0, seed=7))
r.function_calls          # [FunctionCall(id=..., name="estado_envio", args={"pedido_id": "P-1001"})]
r.usage_metadata          # prompt_token_count, candidates_token_count, thoughts_token_count
```

El formato de Gemini no es el de Chat Completions, y [`neon/llm.py`](../herramientas/neon/llm.py) traduce entre los dos con `a_gemini()` y `de_gemini()`:

| Chat Completions | Gemini |
|---|---|
| `{"role": "system"}` | `config.system_instruction` |
| `{"role": "assistant", "tool_calls": [...]}` | `Content(role="model", parts=[Part(function_call=...)])` |
| `{"role": "tool", "tool_call_id": ...}` | `Content(role="user", parts=[Part(function_response=FunctionResponse(id, name, response))])`. **Gemini pide el nombre**, así que hay que recordar qué herramienta pidió cada id |
| Varios mensajes `tool` seguidos | **Un solo** turno de usuario con varias `function_response` |
| `tools[].function.parameters` | `FunctionDeclaration(parameters_json_schema=...)`: JSON Schema estándar |
| `response_format: json_schema` | `response_mime_type="application/json"` y `response_json_schema` |
| Tokens de razonamiento (en la salida) | `thoughts_token_count`, aparte: **se suman** a la salida y también se pagan |

✅ Esta traducción se prueba sin red y sin clave ([`test_01.py`](proyecto-handson/soluciones/test_01.py) y [`test_neon.py`](../herramientas/pruebas/test_neon.py)). Se construyen respuestas de Gemini con los tipos del SDK y se comprueba el viaje de ida y vuelta.

**No verificado:** la llamada real a la API de Gemini ([`gemini_directo.py`](proyecto-handson/soluciones/gemini_directo.py)). El laboratorio no tiene clave de AI Studio. Sin `NEON_PERMITIR_PAGO=1`, termina así ✅:

```
neon.llm.PagoNoAutorizado: gemini:gemini-4-neon puede costar dinero. Si lo decides tú, ejecuta con NEON_PERMITIR_PAGO=1 (y pon un tope de gasto en la cuenta del proveedor).
```

### Las claves

Las claves viven en ficheros con permisos 600 y nunca en el código, en el historial de la shell ni en un fichero del curso:

```bash
umask 077; printf 'OPENROUTER_API_KEY=%s\n' "pega-aquí-la-clave" > ~/.config/openrouter.env
umask 077; printf 'GEMINI_API_KEY=%s\n' "pega-aquí-la-clave" > ~/.config/gemini.env
```

`herramientas/entorno.sh` las carga si existen. Una clave de OpenRouter de nivel gratuito, sin saldo, da **50 peticiones al día** a los modelos `:free`. El curso se pone su propio tope de 40 (`OPENROUTER_TOPE_DIA`) y cuenta cada intento en `.lab/openrouter/` ([`neon/cuota.py`](../herramientas/neon/cuota.py)):

```bash
python -m neon.cuota       # usadas hoy por el curso: 8; tope: 40; quedan: 32
```

## 3. Lo gratuito tiene letra pequeña

Durante la construcción del curso, `gemma-4-31b-it:free` devolvió 429 en cada intento. ✅ El detalle del error:

```json
{"code": 429, "metadata": {"raw": "google/gemma-4-31b-it:free is temporarily rate-limited upstream. Please retry shortly, or add your own provider key to use your own limits", "provider_name": "Google AI Studio", "limit_source": "upstream_provider_shared_pool"}}
```

El límite no era de la cuenta: era del **grupo compartido** de todos los usuarios gratuitos con el proveedor (Google AI Studio). De ahí salen cuatro lecciones, y cada una tiene su arreglo en `neon.llm`:

1. **Reintentos visibles.** El SDK de `openai` reintenta solo, y en OpenRouter cada intento gasta cupo. Para OpenRouter, `neon.llm` desactiva esos reintentos y reintenta él mismo (3 intentos, con espera de 5 y 10 s), contándolos.
2. **Respaldo entre modelos.** OpenRouter acepta una lista `models`: si el primero falla, prueba el siguiente **en la misma petición**. El curso usa `MODELO_RESPALDO="google/gemma-4-26b-a4b-it:free,nvidia/nemotron-3.5-lightning:free"`, y `Respuesta.modelo_real` dice quién respondió de verdad.
3. **El razonamiento se come `max_tokens`.** ✅ [`respaldo.py`](proyecto-handson/soluciones/respaldo.py) pregunta la capital de Jalisco:
   ```
   max_tokens=60: pedido=google/gemma-4-31b-it:free respondió=nvidia/nemotron-3.5-lightning:free salida=60 fin=length texto=''
   max_tokens=2000: pedido=google/gemma-4-31b-it:free respondió=nvidia/nemotron-3.5-lightning:free salida=174 fin=stop texto='Guadalajara'
   ```
   Con 60 tokens, el modelo razonó hasta agotarlos y **no llegó a responder**: texto vacío y `fin=length`. Con 2000, usó 174 tokens de salida para una palabra. Con un modelo que razona, un `max_tokens` bajo no ahorra: rompe la respuesta. Mira siempre `fin`.
4. **El respaldo cambia el modelo.** Una medida tomada con respaldo no es una medida de Gemma. El curso imprime siempre `modelo_real`.

Y una quinta, que el [curso de agentes anterior](../../cursoAgentesIA/01-openrouter/README.md) midió: los modelos gratuitos se pagan con datos. Algunos se niegan a responder si la cuenta prohíbe que se guarden los *prompts*. Por eso el curso solo envía a OpenRouter los datos inventados de la tienda.

## 4. Cuánto costaría

✅ [`coste.py`](proyecto-handson/soluciones/coste.py) aplica los precios del catálogo a tokens medidos. El caso C02 con `llama3.2:3b` gastó 1606 tokens de entrada y 98 de salida ([módulo 2](../02-herramientas/README.md)):

```
google/gemini-4-neon             $  0.00629  (1 × 1606 de entrada y 98 de salida)
google/gemini-3.5-flash-lite     $  0.00073  (1 × 1606 de entrada y 98 de salida)
```

Un sistema completo con 10 casos, unos 25 000 tokens de entrada y 2500 de salida por caso:

```
google/gemini-4-neon             $  1.12500  (10 × 25000 de entrada y 2500 de salida)
google/gemini-3.5-flash-lite     $  0.13750  (10 × 25000 de entrada y 2500 de salida)
```

Un céntimo por caso parece poco. Pero una evaluación seria repite cada caso varias veces, en cada cambio de *prompt* ([módulo 10](../10-evaluacion/README.md)), y un bucle sin presupuesto no tiene techo ([módulo 6](../06-bucles/README.md)). Por eso el presupuesto de coste es un límite del bucle (`Presupuesto.max_coste`) y no una esperanza.

## 5. La guardia de pago

`neon.llm.crear()` se niega a crear un modelo de pago sin `NEON_PERMITIR_PAGO=1`. Cuenta como de pago todo `openrouter:` sin `:free` y toda la API directa de Gemini. Es una guarda de la sección 3 del GEMINI.md ("*time, iteration, token, and cost budgets*") aplicada al propio laboratorio. Si decides usar Gemini 4 Neon:

1. pon un **tope de gasto** en la cuenta del proveedor (OpenRouter tiene límite por clave; Google Cloud tiene presupuestos y alertas);
2. ejecuta con `NEON_PERMITIR_PAGO=1 MODELO=openrouter:google/gemini-4-neon ...`;
3. mira el coste en la traza: `Resultado.coste` suma lo que informa OpenRouter.

## Para llevar

- "Gemini Neon 4" es `google/gemini-4-neon` en OpenRouter y `gemini-4-neon` con la API directa: 3 $ y 15 $ por millón.
- El SDK es `google-genai` (`genai.Client`), no el antiguo `google-generativeai`.
- El formato de Gemini no es el de Chat Completions: traduce y prueba la traducción sin red.
- Lo gratuito falla (429 compartidos): reintenta contando, usa respaldos y anota quién respondió.
- El razonamiento cuenta como salida y se come `max_tokens`.
- Nada de pago sin una decisión explícita y un tope de gasto.

Siguiente: [módulo 2, herramientas como contratos](../02-herramientas/README.md).
