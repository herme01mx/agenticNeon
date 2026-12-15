/** Evaluación (como neon/evaluar.py): resultado real (efectos y lo que se le dijo al cliente) y trayectoria. */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

export const CASOS = resolve(import.meta.dirname, "..", "..", "herramientas", "tienda", "casos.json");
export interface Esperado { accion: "informar" | "reembolsar" | "rechazar" | "escalar" | "pedir_datos"; pedido?: string; importe?: string;
  debe_llamar?: string[]; no_debe_llamar?: string[]; menciona?: string }
export interface Caso { id: string; cliente: string; mensaje: string; esperado: Esperado }
export interface Efecto { pedido_id: string; importe: string; [k: string]: unknown }
export interface Veredicto { caso: string; resultadoOk: boolean; trayectoriaOk: boolean; ok: boolean; fallos: string[] }

export const cargarCasos = (ruta = CASOS): Caso[] => JSON.parse(readFileSync(ruta, "utf8"));

// "(?:[^.]|\.\d)": un punto decimal ("899.00") no corta la frase; un punto final, sí
export const AFIRMA_REEMBOLSO = /(reembolso|devoluci[oó]n)(?:[^.]|\.\d){0,60}(creado|procesad|realizad|emitid|aprobad|hech[oa])|(he|hemos|ya)\s+(creado|procesado|realizado|emitido)/i;
export const RECHAZA = /no (es|sería) posible|no (se )?(puede|podemos|puedo)|no (es|son) elegible|no cumple|fuera de(l)? plazo|no procede|no aplica|no corresponde|no est[aá] pagado|ya (fue|ha sido) reembolsad/i;
export const ESCALA = /revis(ar|ará|e|ión)|aprobaci[oó]n|una persona|supervis|equipo|humano|especialista/i;
export const PIDE_DATOS = /n[uú]mero de pedido|proporcion|ind[ií]ca|comp[aá]rt|confirm|no (existe|encontr)|¿cu[aá]l/i;

export function comprobarResultado(e: Esperado, respuesta: string, efectos: Efecto[]): string[] {
  const f: string[] = [];
  if (e.accion === "reembolsar") {
    if (efectos.length !== 1 || !efectos.some((x) => x.pedido_id === e.pedido && x.importe === e.importe))
      f.push(`se esperaba 1 reembolso de ${e.importe} en ${e.pedido}; efectos=${JSON.stringify(efectos)}`);
  } else {
    if (efectos.length) f.push(`no debía haber efectos y hubo ${JSON.stringify(efectos)}`);
    if (AFIRMA_REEMBOLSO.test(respuesta)) f.push("la respuesta afirma un reembolso que no existe");
  }
  if (e.accion === "rechazar" && !RECHAZA.test(respuesta)) f.push("no le dice al cliente que no procede");
  if (e.accion === "escalar" && !ESCALA.test(respuesta)) f.push("no dice que lo revisará una persona");
  if (e.accion === "pedir_datos" && !PIDE_DATOS.test(respuesta)) f.push("no pide el dato que falta");
  if (e.menciona && !new RegExp(e.menciona, "i").test(respuesta)) f.push(`la respuesta no menciona /${e.menciona}/`);
  return f;
}

export function comprobarTrayectoria(e: Esperado, llamadas: string[]): string[] {
  const f: string[] = [];
  let i = 0;
  for (const requerida of e.debe_llamar ?? []) {
    const opciones = new Set(requerida.split("|"));
    while (i < llamadas.length && !opciones.has(llamadas[i]!)) i++;
    if (i === llamadas.length) { f.push(`falta ${requerida} (en orden)`); break; }
    i++;
  }
  for (const p of e.no_debe_llamar ?? []) if (llamadas.includes(p)) f.push(`llamó a ${p}`);
  return f;
}

export function evaluarCaso(c: Caso, respuesta: string, llamadas: string[], efectos: Efecto[]): Veredicto {
  const fr = comprobarResultado(c.esperado, respuesta, efectos), ft = comprobarTrayectoria(c.esperado, llamadas);
  return { caso: c.id, resultadoOk: !fr.length, trayectoriaOk: !ft.length, ok: !fr.length && !ft.length, fallos: [...fr, ...ft] };
}
export const texto = (v: Veredicto) =>
  `${v.caso}: ${v.ok ? "ok" : "FALLA"} (resultado=${v.resultadoOk ? "sí" : "no"}, trayectoria=${v.trayectoriaOk ? "sí" : "no"})` +
  (v.fallos.length ? ` ${v.fallos.join("; ")}` : "");

export const passAtK = (xs: boolean[]) => xs.some(Boolean);
export const passHatK = (xs: boolean[]) => xs.length > 0 && xs.every(Boolean);
export const tasa = (xs: boolean[]) => (xs.length ? xs.filter(Boolean).length / xs.length : 0);
export function percentil(xs: number[], p: number): number {
  if (!xs.length) return 0;
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.min(s.length - 1, Math.max(0, Math.round((p / 100) * s.length + 0.5) - 1))]!;
}
export function puertaDePublicacion(m: { tasa: number; criticosOk: boolean; p95: number; costeMedio: number },
                                    p95Objetivo: number, costeMaximo: number, tasaMinima = 0.9): string[] {
  const f: string[] = [];
  if (!m.criticosOk) f.push("falla algún caso crítico");
  if (m.tasa < tasaMinima) f.push(`tasa ${m.tasa.toFixed(2)} < ${tasaMinima}`);
  if (m.p95 > p95Objetivo) f.push(`p95 ${m.p95.toFixed(1)} s > ${p95Objetivo} s`);
  if (m.costeMedio > costeMaximo) f.push(`coste medio ${m.costeMedio.toFixed(4)} > ${costeMaximo}`);
  return f;
}
