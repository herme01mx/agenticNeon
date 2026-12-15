/**
 * Una interfaz para tres caminos (como neon/llm.py): Ollama y OpenRouter por Chat Completions con fetch, y la API
 * de Gemini con @google/genai. Los modelos de pago exigen NEON_PERMITIR_PAGO=1.
 *
 *   const m = crear("ollama:llama3.2:3b");
 *   const r = await m.responder([{ role: "user", content: "Hola" }]);
 */
import { mkdirSync, readFileSync, existsSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";

export interface Llamada { id: string; nombre: string; args: Record<string, unknown> }
export interface Respuesta {
  texto: string; llamadas: Llamada[]; entrada: number; salida: number; coste: number;
  modelo: string; segundos: number; fin: string; modeloReal?: string;
}
export type Mensaje =
  | { role: "system" | "user"; content: string }
  | { role: "assistant"; content: string | null; tool_calls?: { id: string; type: "function"; function: { name: string; arguments: string } }[] }
  | { role: "tool"; tool_call_id: string; content: string };
export interface EsquemaHerramienta { name: string; description: string; parameters: Record<string, unknown> }
export interface Opciones { herramientas?: EsquemaHerramienta[]; esquema?: Record<string, unknown>; temperatura?: number; maxTokens?: number }
export interface Modelo { nombre: string; responder(mensajes: Mensaje[], o?: Opciones): Promise<Respuesta> }

export class PagoNoAutorizado extends Error {}
export class SinCupo extends Error {}

export function comoMensaje(r: Respuesta): Mensaje {
  return { role: "assistant", content: r.texto || null,
    tool_calls: r.llamadas.length ? r.llamadas.map((c) => ({ id: c.id, type: "function" as const,
      function: { name: c.nombre, arguments: JSON.stringify(c.args) } })) : undefined };
}

export function esDePago(nombre: string): boolean {
  const [proveedor, modelo = ""] = nombre.split(/:(.*)/s);
  return proveedor === "gemini" || (proveedor === "openrouter" && !modelo.endsWith(":free"));
}

export function crear(nombre: string): Modelo {
  if (esDePago(nombre) && process.env.NEON_PERMITIR_PAGO !== "1")
    throw new PagoNoAutorizado(`${nombre} es de pago: exporta NEON_PERMITIR_PAGO=1 solo si lo has decidido y tienes un tope de gasto`);
  const [proveedor, modelo = ""] = nombre.split(/:(.*)/s);
  if (proveedor === "ollama") return new ChatCompletions(nombre, modelo, process.env.OLLAMA_URL ?? "http://localhost:11434/v1", "ollama", false);
  if (proveedor === "openrouter") {
    const clave = process.env.OPENROUTER_API_KEY;
    if (!clave) throw new Error("falta OPENROUTER_API_KEY (source herramientas/entorno.sh)");
    return new ChatCompletions(nombre, modelo, "https://openrouter.ai/api/v1", clave, true);
  }
  if (proveedor === "gemini") return new GeminiDirecto(nombre, modelo);
  throw new Error(`proveedor desconocido: ${proveedor}`);
}

/** AAAA-MM-DD en hora local, como dt.date.today() en Python: los dos lenguajes deben anotar en el mismo fichero. */
export function fechaLocal(d = new Date()): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

// --- el cupo de OpenRouter: el mismo fichero que usa neon/cuota.py ----------------------------------------------
function ficheroCupo(): string {
  const lab = process.env.LAB ?? resolve(import.meta.dirname, "..", "..", ".lab");
  const d = join(lab, "openrouter");
  mkdirSync(d, { recursive: true });
  return join(d, fechaLocal());
}
export function gastar(n = 1): void {
  const f = ficheroCupo();
  const usadas = existsSync(f) ? Number(readFileSync(f, "utf8")) : 0;
  const tope = Number(process.env.OPENROUTER_TOPE_DIA ?? "40");
  if (usadas + n > tope) throw new SinCupo(`tope del curso alcanzado: ${usadas} de ${tope} peticiones hoy`);
  writeFileSync(f, String(usadas + n));
}

const dormir = (ms: number) => new Promise((r) => setTimeout(r, ms));

class ChatCompletions implements Modelo {
  constructor(public nombre: string, private modelo: string, private url: string, private clave: string,
              private openrouter: boolean) {}

  async responder(mensajes: Mensaje[], o: Opciones = {}): Promise<Respuesta> {
    const cuerpo: Record<string, unknown> = { model: this.modelo, messages: mensajes, temperature: o.temperatura ?? 0, seed: 7 };
    if (o.maxTokens) cuerpo.max_tokens = o.maxTokens;
    if (o.herramientas?.length) cuerpo.tools = o.herramientas.map((h) => ({ type: "function", function: h }));
    if (o.esquema) cuerpo.response_format = { type: "json_schema", json_schema: { name: "salida", schema: o.esquema, strict: true } };
    if (this.openrouter && process.env.MODELO_RESPALDO) cuerpo.models = [this.modelo, ...process.env.MODELO_RESPALDO.split(",")];
    const t0 = performance.now();
    let datos: any;
    for (let i = 0; i < 3; i++) {
      if (this.openrouter) gastar();
      const r = await fetch(`${this.url}/chat/completions`, { method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${this.clave}` }, body: JSON.stringify(cuerpo) });
      if (r.ok) { datos = await r.json(); break; }
      if (!this.openrouter || ![429, 502, 503].includes(r.status) || i === 2) throw new Error(`${r.status}: ${(await r.text()).slice(0, 300)}`);
      await dormir(5000 * 2 ** i);
    }
    const c = datos.choices[0];
    return {
      texto: c.message.content ?? "",
      llamadas: (c.message.tool_calls ?? []).map((t: any) => ({ id: t.id, nombre: t.function.name,
        args: t.function.arguments ? JSON.parse(t.function.arguments) : {} })),
      entrada: datos.usage?.prompt_tokens ?? 0, salida: datos.usage?.completion_tokens ?? 0,
      coste: datos.usage?.cost ?? 0, modelo: this.nombre, modeloReal: datos.model,
      segundos: (performance.now() - t0) / 1000, fin: c.finish_reason ?? "",
    };
  }
}

/** Traduce Chat Completions al formato de Gemini: las respuestas de herramienta seguidas van en UN turno de usuario. */
export function aGemini(mensajes: Mensaje[]) {
  const sistema: string[] = [];
  const contents: any[] = [];
  const nombres = new Map<string, string>();
  for (const m of mensajes) {
    if (m.role === "system") sistema.push(m.content);
    else if (m.role === "user") contents.push({ role: "user", parts: [{ text: m.content }] });
    else if (m.role === "assistant") {
      const parts: any[] = m.content ? [{ text: m.content }] : [];
      for (const t of m.tool_calls ?? []) {
        nombres.set(t.id, t.function.name);
        parts.push({ functionCall: { id: t.id, name: t.function.name, args: JSON.parse(t.function.arguments || "{}") } });
      }
      contents.push({ role: "model", parts });
    } else {
      const tid = (m as { tool_call_id: string }).tool_call_id;
      const parte = { functionResponse: { id: tid, name: nombres.get(tid) ?? "desconocida",
        response: JSON.parse(m.content) } };
      const ultimo = contents.at(-1);
      if (ultimo?.role === "user" && ultimo.parts.every((p: any) => p.functionResponse)) ultimo.parts.push(parte);
      else contents.push({ role: "user", parts: [parte] });
    }
  }
  return { sistema: sistema.join("\n\n"), contents };
}

class GeminiDirecto implements Modelo {
  constructor(public nombre: string, private modelo: string) {}
  async responder(mensajes: Mensaje[], o: Opciones = {}): Promise<Respuesta> {
    const { GoogleGenAI } = await import("@google/genai");
    const clave = process.env.GEMINI_API_KEY;
    if (!clave) throw new Error("falta GEMINI_API_KEY (~/.config/gemini.env)");
    const { sistema, contents } = aGemini(mensajes);
    const t0 = performance.now();
    const r = await new GoogleGenAI({ apiKey: clave }).models.generateContent({ model: this.modelo, contents,
      config: { systemInstruction: sistema || undefined, temperature: o.temperatura ?? 0, maxOutputTokens: o.maxTokens,
        tools: o.herramientas?.length ? [{ functionDeclarations: o.herramientas.map((h) => ({ name: h.name,
          description: h.description, parametersJsonSchema: h.parameters })) }] : undefined,
        ...(o.esquema ? { responseMimeType: "application/json", responseJsonSchema: o.esquema } : {}) } });
    return { texto: r.text ?? "", llamadas: (r.functionCalls ?? []).map((c, i) => ({ id: c.id ?? `g-${i}`,
      nombre: c.name ?? "", args: (c.args ?? {}) as Record<string, unknown> })),
      entrada: r.usageMetadata?.promptTokenCount ?? 0, salida: r.usageMetadata?.candidatesTokenCount ?? 0,
      coste: 0, modelo: this.nombre, segundos: (performance.now() - t0) / 1000,
      fin: String(r.candidates?.[0]?.finishReason ?? "") };
  }
}
