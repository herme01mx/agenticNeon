/** El bucle del agente con presupuesto (como neon/agente.py): cada límite se comprueba antes de cada llamada. */
import { comoMensaje, type Mensaje, type Modelo } from "./llm.ts";
import { ejecutar, esquema, porNombre, type Confirmar, type Herramienta, type ResultadoHerramienta } from "./herramientas.ts";

export interface Presupuesto { maxVueltas: number; maxTokens: number; maxCoste: number; maxSegundos: number; maxFallosRepetidos: number }
export const presupuesto = (p: Partial<Presupuesto> = {}): Presupuesto =>
  ({ maxVueltas: 8, maxTokens: 40_000, maxCoste: 0.05, maxSegundos: 900, maxFallosRepetidos: 2, ...p });
export interface Paso { vuelta: number; herramienta: string; args: Record<string, unknown>; resultado: ResultadoHerramienta }
export type Motivo = "fin" | "max_vueltas" | "max_tokens" | "max_coste" | "max_segundos" | "fallos_repetidos";
export interface Resultado { respuesta: string; motivo: Motivo; pasos: Paso[]; vueltas: number; entrada: number; salida: number; coste: number; segundos: number; mensajes: Mensaje[] }

export const llamadas = (r: Resultado) => r.pasos.map((p) => p.herramienta);

export async function ejecutarAgente(modelo: Modelo, tarea: string, herramientas: Herramienta<any>[],
  o: { sistema?: string; presupuesto?: Presupuesto; confirmar?: Confirmar } = {}): Promise<Resultado> {
  const pres = o.presupuesto ?? presupuesto();
  const mapa = porNombre(herramientas);
  const mensajes: Mensaje[] = [...(o.sistema ? [{ role: "system" as const, content: o.sistema }] : []), { role: "user", content: tarea }];
  const r: Resultado = { respuesta: "", motivo: "max_vueltas", pasos: [], vueltas: 0, entrada: 0, salida: 0, coste: 0, segundos: 0, mensajes };
  const t0 = performance.now();
  let ultimoFallo = "", repetidos = 0;
  const cerrar = (motivo: Motivo, respuesta = "") => ({ ...r, motivo, respuesta, segundos: (performance.now() - t0) / 1000 });
  for (let vuelta = 1; vuelta <= pres.maxVueltas; vuelta++) {
    if (r.entrada + r.salida >= pres.maxTokens) return cerrar("max_tokens");
    if (r.coste >= pres.maxCoste) return cerrar("max_coste");
    if ((performance.now() - t0) / 1000 >= pres.maxSegundos) return cerrar("max_segundos");
    const resp = await modelo.responder(mensajes, { herramientas: herramientas.map(esquema) });
    r.vueltas = vuelta; r.entrada += resp.entrada; r.salida += resp.salida; r.coste += resp.coste;
    if (!resp.llamadas.length) { mensajes.push({ role: "assistant", content: resp.texto }); return cerrar("fin", resp.texto); }
    mensajes.push(comoMensaje(resp));
    for (const c of resp.llamadas) {
      const h = mapa.get(c.nombre);
      const res: ResultadoHerramienta = h ? await ejecutar(h, c.args, o.confirmar)
        : { ok: false, error: { tipo: "herramienta_desconocida", mensaje: `no existe ${c.nombre}; existen: ${[...mapa.keys()].join(", ")}` }, traza_id: "-" };
      r.pasos.push({ vuelta, herramienta: c.nombre, args: c.args, resultado: res });
      mensajes.push({ role: "tool", tool_call_id: c.id, content: JSON.stringify(res) });
      if (!res.ok) {
        const firma = `${c.nombre}|${JSON.stringify(c.args)}|${res.error.tipo}`;
        repetidos = firma === ultimoFallo ? repetidos + 1 : 1;
        ultimoFallo = firma;
        if (repetidos >= pres.maxFallosRepetidos) return cerrar("fallos_repetidos");
      } else { ultimoFallo = ""; repetidos = 0; }
    }
  }
  return cerrar("max_vueltas");
}
