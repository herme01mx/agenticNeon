# Proyecto práctico — Módulo 1: modelos, costes y la guardia de pago

Objetivo: conocer los modelos de Google y su precio, entender la traducción al formato de Gemini y saber qué hacer cuando lo gratuito falla.

## Pasos

1. `python catalogo.py`: los modelos de Google en OpenRouter. También `python catalogo.py google/gemini-4`.
2. Lee `a_gemini()` y `de_gemini()` en [`neon/llm.py`](../../herramientas/neon/llm.py) y ejecuta `pytest test_01.py`.
3. `python coste.py 1606 98 1`: lo que costaría el caso C02 con cada modelo.
4. `python gemini_directo.py`: mira cómo te para la guardia. Si tienes clave y decides pagar, `NEON_PERMITIR_PAGO=1 python gemini_directo.py`.
5. `python respaldo.py` (2 peticiones gratuitas): quién responde de verdad, y qué hace `max_tokens` con un modelo que razona.

## Pruebas guiadas

| Prueba | Resultado esperado ✅ |
|---|---|
| `pytest test_01.py ejercicios/` | 4 passed |
| `catalogo.py` | `google/gemini-4-neon  3.00  15.00  1048576  sí` |
| `coste.py 1606 98 1` | Gemini 4 Neon: 0.00629 $ |
| `gemini_directo.py` sin permiso | `PagoNoAutorizado` |
| `respaldo.py` | Con `max_tokens=60`, `fin=length` y texto vacío; con 2000, la respuesta |

Todo junto: `./verificar.sh`. Gasta 2 peticiones de OpenRouter si hay cupo.

## Checklist

- [ ] Sé qué es Gemini 4 Neon, cuánto cuesta y qué alternativas hay.
- [ ] Uso `google-genai` (`genai.Client`) y sé traducir mensajes y herramientas al formato de Gemini.
- [ ] Mis claves están en `~/.config/*.env` con permisos 600.
- [ ] Reintento contando el cupo, uso respaldos y anoto `modelo_real`.
- [ ] Miro `fin`: un `length` con texto vacío es una respuesta rota.
- [ ] No uso modelos de pago sin `NEON_PERMITIR_PAGO=1` y un tope de gasto.
