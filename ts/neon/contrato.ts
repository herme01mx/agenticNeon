/** El contrato de salida (GEMINI.md, sección 12) y el traspaso entre especialistas (sección 7), con zod. */
import { z } from "zod";

export class ContratoInvalido extends Error {}

export const NextAction = z.strictObject({
  type: z.enum(["tool", "response", "handoff"]),
  name: z.string(),
  arguments: z.record(z.string(), z.unknown()).default({}),
});
export const Decision = z.strictObject({
  status: z.enum(["continue", "done", "needs_input", "blocked"]),
  reasoning_summary: z.string(),
  facts_used: z.array(z.string()).default([]),
  next_action: NextAction.nullable().default(null),
  uncertainties: z.array(z.string()).default([]),
  success_evidence: z.array(z.string()).default([]),
});
export type Decision = z.infer<typeof Decision>;

export const Traspaso = z.strictObject({
  task_id: z.string(),
  from: z.string(),
  to: z.string(),
  status: z.enum(["completed", "blocked", "needs_input"]),
  facts: z.record(z.string(), z.unknown()).default({}),
  evidence: z.array(z.string()).default([]),
  uncertainties: z.array(z.string()).default([]),
  requested_next_action: z.string().nullable().default(null),
});
export type Traspaso = z.infer<typeof Traspaso>;

/** El primer objeto JSON del texto, aunque venga entre ```json ... ``` o con prosa alrededor. */
export function extraerJson(texto: string): Record<string, unknown> {
  let t = texto.trim();
  const m = /```(?:json)?\s*(\{.*?\})\s*```/s.exec(t);
  if (m) t = m[1]!;
  else {
    const i = t.indexOf("{"), j = t.lastIndexOf("}");
    if (i === -1 || j <= i) throw new ContratoInvalido("la respuesta no contiene ningún objeto JSON");
    t = t.slice(i, j + 1);
  }
  let d: unknown;
  try { d = JSON.parse(t); } catch (e) { throw new ContratoInvalido(`JSON inválido: ${(e as Error).message}`); }
  if (typeof d !== "object" || d === null || Array.isArray(d)) throw new ContratoInvalido("el JSON no es un objeto");
  return d as Record<string, unknown>;
}

export const errores = (e: z.ZodError) => e.issues.map((i) => `${i.path.join(".") || "(raíz)"}: ${i.message}`).join("; ");

export function validarConEsquema<T extends z.ZodType>(esquema: T, texto: string): z.infer<T> {
  const r = esquema.safeParse(extraerJson(texto));
  if (!r.success) throw new ContratoInvalido(errores(r.error));
  return r.data;
}

/** Valida el contrato y que la acción esté en la lista permitida, por tipo: {tool: [...], handoff: [...]}. */
export function validarDecision(texto: string, acciones: { tool?: string[]; handoff?: string[] }): Decision {
  const d = validarConEsquema(Decision, texto);
  if (d.status === "continue" && !d.next_action) throw new ContratoInvalido("status=continue exige next_action");
  const a = d.next_action;
  if (a && a.type !== "response" && !(acciones[a.type] ?? []).includes(a.name))
    throw new ContratoInvalido(`acción no permitida: ${a.type} "${a.name}"; permitidas: [${(acciones[a.type] ?? []).join(", ")}]`);
  return d;
}

/** Las reglas de coherencia que el módulo 3 descubrió observando al modelo. Devuelve los fallos (vacío = coherente). */
export function coherencia(d: Decision): string[] {
  const f: string[] = [];
  const a = d.next_action;
  const actua = a && (a.type === "tool" || a.type === "handoff");
  if (actua && d.status !== "continue") f.push(`status=${d.status} con una acción ${a.type} '${a.name}': para actuar usa status=continue`);
  if (d.status === "continue" && !actua) f.push("status=continue exige una herramienta o un traspaso en next_action");
  if (d.status !== "continue") {
    const t = a?.type === "response" ? a.arguments["texto"] : undefined;
    if (typeof t !== "string" || !t.trim())
      f.push(`status=${d.status} termina el turno: next_action debe ser una respuesta con arguments.texto no vacío`);
  }
  if ((d.status === "needs_input" || d.status === "blocked") && !d.uncertainties.length)
    f.push(`status=${d.status} exige decir en uncertainties qué falta o qué bloquea`);
  return f;
}
