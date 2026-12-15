"""Un cliente para todos los modelos del curso, con la misma interfaz.

    modelo = crear("ollama:llama3.2:3b")                      # local y gratis
    modelo = crear("openrouter:google/gemma-4-31b-it:free")    # gratis, con cupo diario
    modelo = crear("openrouter:google/gemini-4-neon")          # de pago: exige NEON_PERMITIR_PAGO=1
    modelo = crear("gemini:gemini-4-neon")                     # API de Gemini directa (google-genai)
    r = modelo.responder([{"role": "user", "content": "hola"}])

Los mensajes usan el formato de Chat Completions (role, content, tool_calls, tool_call_id), que es el que
entienden Ollama y OpenRouter. Para Gemini se traducen con a_gemini() y de_gemini(), que se prueban sin red.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol


class PagoNoAutorizado(RuntimeError):
    """Se intentó usar un modelo de pago sin NEON_PERMITIR_PAGO=1."""


@dataclass
class Llamada:
    id: str
    nombre: str
    args: dict[str, Any]


@dataclass
class Respuesta:
    texto: str = ""
    llamadas: list[Llamada] = field(default_factory=list)
    entrada: int = 0          # tokens de entrada
    salida: int = 0           # tokens de salida (incluido el razonamiento, si el modelo razona)
    coste: float = 0.0        # en dólares, si el proveedor lo informa
    modelo: str = ""
    segundos: float = 0.0
    fin: str = "stop"         # stop | tool_calls | length
    modelo_real: str = ""     # el que respondió de verdad (con respaldo, puede no ser el pedido)

    def como_mensaje(self) -> dict:
        """El mensaje de asistente que hay que añadir al historial antes de los resultados de las herramientas."""
        m: dict[str, Any] = {"role": "assistant", "content": self.texto or ""}
        if self.llamadas:
            m["tool_calls"] = [{"id": c.id, "type": "function",
                                "function": {"name": c.nombre, "arguments": json.dumps(c.args, ensure_ascii=False)}}
                               for c in self.llamadas]
        return m


class Modelo(Protocol):
    nombre: str

    def responder(self, mensajes: list[dict], herramientas: list[dict] | None = None,
                  esquema: dict | None = None, temperatura: float = 0.0, semilla: int | None = 7,
                  max_tokens: int | None = None) -> Respuesta: ...


def es_de_pago(nombre: str) -> bool:
    proveedor, _, modelo = nombre.partition(":")
    return proveedor == "gemini" or (proveedor == "openrouter" and not modelo.endswith(":free"))


def crear(nombre: str) -> Modelo:
    proveedor, _, modelo = nombre.partition(":")
    if es_de_pago(nombre) and os.environ.get("NEON_PERMITIR_PAGO") != "1":
        raise PagoNoAutorizado(
            f"{nombre} puede costar dinero. Si lo decides tú, ejecuta con NEON_PERMITIR_PAGO=1 "
            "(y pon un tope de gasto en la cuenta del proveedor).")
    if proveedor == "ollama":
        return ChatCompletions(nombre, modelo, os.environ.get("OLLAMA_URL", "http://localhost:11434/v1"), "ollama")
    if proveedor == "openrouter":
        clave = os.environ.get("OPENROUTER_API_KEY")
        if not clave:
            raise RuntimeError("falta OPENROUTER_API_KEY (~/.config/openrouter.env, ver el módulo 1)")
        return ChatCompletions(nombre, modelo, "https://openrouter.ai/api/v1", clave)
    if proveedor == "gemini":
        return GeminiDirecto(nombre, modelo)
    raise ValueError(f"proveedor desconocido: {proveedor!r} (ollama, openrouter o gemini)")


# --- Ollama y OpenRouter: la API de Chat Completions -------------------------------------------------------------

class ChatCompletions:
    def __init__(self, nombre: str, modelo: str, url: str, clave: str):
        from openai import OpenAI
        self.nombre, self.modelo = nombre, modelo
        self.openrouter = "openrouter.ai" in url
        # Sin reintentos ocultos: en OpenRouter cada intento gasta cupo, así que se reintenta aquí y se cuenta
        self.cliente = OpenAI(base_url=url, api_key=clave, timeout=600, max_retries=0 if self.openrouter else 2)
        # Respaldo de OpenRouter: si el primero falla (429, caído), prueba el siguiente en el mismo intento
        self.respaldo = [m for m in os.environ.get("MODELO_RESPALDO", "").split(",") if m] if self.openrouter else []

    def responder(self, mensajes, herramientas=None, esquema=None, temperatura=0.0, semilla=7, max_tokens=None):
        args: dict[str, Any] = {"model": self.modelo, "messages": mensajes, "temperature": temperatura}
        if self.respaldo:
            args["extra_body"] = {"models": [self.modelo, *self.respaldo]}
        if semilla is not None:
            args["seed"] = semilla
        if max_tokens:
            args["max_tokens"] = max_tokens
        if herramientas:
            args["tools"] = [{"type": "function", "function": {
                "name": h["name"], "description": h["description"], "parameters": h["parameters"]}}
                for h in herramientas]
        if esquema:
            args["response_format"] = {"type": "json_schema",
                                       "json_schema": {"name": "salida", "schema": esquema, "strict": True}}
        t = time.monotonic()
        r = self._crear(args)
        eleccion = r.choices[0]
        llamadas = []
        for c in eleccion.message.tool_calls or []:
            try:
                a = json.loads(c.function.arguments or "{}")
            except json.JSONDecodeError:
                a = {"__json_invalido__": c.function.arguments}
            llamadas.append(Llamada(c.id, c.function.name, a if isinstance(a, dict) else {"__no_es_objeto__": a}))
        uso = r.usage
        coste = (uso.model_extra or {}).get("cost") if uso is not None else None
        return Respuesta(texto=eleccion.message.content or "", llamadas=llamadas,
                         entrada=getattr(uso, "prompt_tokens", 0) or 0, salida=getattr(uso, "completion_tokens", 0) or 0,
                         coste=float(coste or 0.0), modelo=self.nombre, segundos=time.monotonic() - t,
                         fin=eleccion.finish_reason or "stop", modelo_real=r.model)

    def _crear(self, args: dict, intentos: int = 3):
        from openai import APIStatusError, RateLimitError
        for i in range(intentos):
            if self.openrouter:
                from neon import cuota
                cuota.gastar()
            try:
                return self.cliente.chat.completions.create(**args)
            except (RateLimitError, APIStatusError) as e:
                if not self.openrouter or e.status_code not in (429, 502, 503) or i == intentos - 1:
                    raise
                espera = 5 * 2 ** i
                print(f"    (OpenRouter respondió {e.status_code}; reintento {i + 2} de {intentos} en {espera} s)",
                      flush=True)
                time.sleep(espera)


# --- Gemini directo: google-genai --------------------------------------------------------------------------------

def a_gemini(mensajes: list[dict], herramientas: list[dict] | None = None, esquema: dict | None = None,
             temperatura: float = 0.0, semilla: int | None = 7, max_tokens: int | None = None):
    """Traduce mensajes de Chat Completions a (contents, config) de google-genai."""
    from google.genai import types
    sistema, contents = [], []
    nombres = {}  # tool_call_id -> nombre de la herramienta: Gemini lo pide en la respuesta de función
    for m in mensajes:
        if m["role"] == "system":
            sistema.append(m["content"])
        elif m["role"] == "user":
            contents.append(types.Content(role="user", parts=[types.Part(text=m["content"])]))
        elif m["role"] == "assistant":
            partes = [types.Part(text=m["content"])] if m.get("content") else []
            for c in m.get("tool_calls") or []:
                nombres[c["id"]] = c["function"]["name"]
                partes.append(types.Part(function_call=types.FunctionCall(
                    id=c["id"], name=c["function"]["name"], args=json.loads(c["function"]["arguments"]))))
            contents.append(types.Content(role="model", parts=partes))
        elif m["role"] == "tool":
            try:
                valor = json.loads(m["content"])
            except json.JSONDecodeError:
                valor = m["content"]
            respuesta = types.Part(function_response=types.FunctionResponse(
                id=m["tool_call_id"], name=nombres.get(m["tool_call_id"], "desconocida"), response={"result": valor}))
            # Varias respuestas seguidas van en el mismo turno de usuario, como las pide Gemini
            if contents and contents[-1].role == "user" and contents[-1].parts[0].function_response:
                contents[-1].parts.append(respuesta)
            else:
                contents.append(types.Content(role="user", parts=[respuesta]))
    config = types.GenerateContentConfig(
        system_instruction="\n\n".join(sistema) or None, temperature=temperatura, seed=semilla,
        max_output_tokens=max_tokens,
        tools=[types.Tool(function_declarations=[types.FunctionDeclaration(
            name=h["name"], description=h["description"], parameters_json_schema=h["parameters"])
            for h in herramientas])] if herramientas else None,
        response_mime_type="application/json" if esquema else None,
        response_json_schema=esquema)
    return contents, config


def de_gemini(r, nombre: str = "gemini", segundos: float = 0.0) -> Respuesta:
    """Traduce una GenerateContentResponse a Respuesta."""
    llamadas = [Llamada(c.id or f"llamada-{i}", c.name, dict(c.args or {})) for i, c in enumerate(r.function_calls or [])]
    texto = "".join(p.text for p in (r.candidates[0].content.parts or []) if p.text and not p.thought) \
        if r.candidates and r.candidates[0].content else ""
    u = r.usage_metadata
    salida = ((u.candidates_token_count or 0) + (u.thoughts_token_count or 0)) if u else 0
    return Respuesta(texto=texto, llamadas=llamadas, entrada=(u.prompt_token_count or 0) if u else 0, salida=salida,
                     modelo=nombre, segundos=segundos, fin="tool_calls" if llamadas else "stop")


class GeminiDirecto:
    def __init__(self, nombre: str, modelo: str):
        from google import genai
        clave = os.environ.get("GEMINI_API_KEY")
        if not clave:
            raise RuntimeError("falta GEMINI_API_KEY (~/.config/gemini.env, ver el módulo 1)")
        self.nombre, self.modelo = nombre, modelo
        self.cliente = genai.Client(api_key=clave)

    def responder(self, mensajes, herramientas=None, esquema=None, temperatura=0.0, semilla=7, max_tokens=None):
        contents, config = a_gemini(mensajes, herramientas, esquema, temperatura, semilla, max_tokens)
        t = time.monotonic()
        r = self.cliente.models.generate_content(model=self.modelo, contents=contents, config=config)
        return de_gemini(r, self.nombre, time.monotonic() - t)
