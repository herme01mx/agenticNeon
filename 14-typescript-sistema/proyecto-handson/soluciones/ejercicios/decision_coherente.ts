/**
 * Ejercicio 2 (solución): un paso de "agente por contrato" (módulo 3) en TypeScript. Se valida el esquema, la lista de
 * acciones permitidas y las reglas de coherencia; cada rechazo vuelve al modelo con el motivo. Con N rechazos, blocked.
 */
import { coherencia, validarDecision, type Decision, type Mensaje, type Modelo } from "../../../../ts/neon/index.ts";

export async function decidir(modelo: Modelo, mensajes: Mensaje[], acciones: { tool?: string[]; handoff?: string[] }, max = 3):
  Promise<{ decision: Decision | null; rechazos: string[] }> {
  const ms = [...mensajes], rechazos: string[] = [];
  for (let i = 0; i < max; i++) {
    const r = await modelo.responder(ms);
    let motivo: string;
    try {
      const d = validarDecision(r.texto, acciones);
      const f = coherencia(d);
      if (!f.length) return { decision: d, rechazos };
      motivo = f.join("; ");
    } catch (e) { motivo = (e as Error).message; }
    rechazos.push(motivo);
    ms.push({ role: "assistant", content: r.texto }, { role: "user", content: `RECHAZADA: ${motivo}. Corrige y responde solo con el JSON.` });
  }
  return { decision: null, rechazos };
}
