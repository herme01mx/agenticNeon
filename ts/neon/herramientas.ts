/**
 * Herramientas con esquema estricto (zod), errores tipados, confirmación y tiempo máximo (como neon/herramientas.py).
 * El ejecutor siempre: validar → confirmar → ejecutar con timeout → envolver el resultado o el error.
 */
import { z } from "zod";
import { randomUUID } from "node:crypto";
import type { EsquemaHerramienta } from "./llm.ts";

export class ErrorHerramienta extends Error {
  constructor(public tipo: string, mensaje: string) { super(mensaje); }
}
export type ResultadoHerramienta =
  | { ok: true; resultado: unknown; traza_id: string }
  | { ok: false; error: { tipo: string; mensaje: string }; traza_id: string };
export type Confirmar = (h: Herramienta<any>, entrada: unknown) => boolean | Promise<boolean>;

export interface Herramienta<E extends z.ZodObject<any>> {
  nombre: string; descripcion: string; entrada: E;
  funcion: (e: z.infer<E>) => unknown | Promise<unknown>;
  efecto?: boolean; requiereConfirmacion?: boolean; timeoutMs?: number;
}

export function herramienta<E extends z.ZodObject<any>>(h: Herramienta<E>): Herramienta<E> {
  return { efecto: false, requiereConfirmacion: false, timeoutMs: 10_000, ...h, entrada: h.entrada.strict() as E };
}

export function esquema(h: Herramienta<any>): EsquemaHerramienta {
  const s = z.toJSONSchema(h.entrada) as Record<string, unknown>;
  delete s.$schema;
  return { name: h.nombre, description: h.descripcion, parameters: s };
}

const error = (tipo: string, mensaje: string, traza_id: string): ResultadoHerramienta => ({ ok: false, error: { tipo, mensaje }, traza_id });

export async function ejecutar(h: Herramienta<any>, args: unknown, confirmar?: Confirmar, trazaId?: string): Promise<ResultadoHerramienta> {
  const traza_id = trazaId ?? randomUUID().slice(0, 12);
  const v = h.entrada.safeParse(args);
  if (!v.success)
    return error("validacion", `argumentos incorrectos para ${h.nombre}: ` +
      v.error.issues.map((i: z.core.$ZodIssue) => `${i.path.join(".") || "(entrada)"}: ${i.message}`).join("; "), traza_id);
  if (h.requiereConfirmacion && !(confirmar && (await confirmar(h, v.data))))
    return error("sin_confirmacion", `${h.nombre} tiene efectos y necesita confirmación humana; no se ha ejecutado`, traza_id);
  let reloj: NodeJS.Timeout | undefined;
  try {
    const resultado = await Promise.race([
      Promise.resolve().then(() => h.funcion(v.data)),
      new Promise((_, no) => { reloj = setTimeout(() => no(new ErrorHerramienta("tiempo", `${h.nombre} superó ${h.timeoutMs} ms`)), h.timeoutMs); }),
    ]);
    return { ok: true, resultado, traza_id };
  } catch (e) {
    if (e instanceof ErrorHerramienta) return error(e.tipo, e.message, traza_id);
    return error("interno", `${(e as Error).name}: ${(e as Error).message}`, traza_id);
  } finally { clearTimeout(reloj); }
}

export const porNombre = (hs: Herramienta<any>[]) => new Map(hs.map((h) => [h.nombre, h]));
