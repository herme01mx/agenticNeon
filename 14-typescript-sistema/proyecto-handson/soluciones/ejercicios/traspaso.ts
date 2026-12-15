/**
 * Ejercicio 1 (solución): pedir un traspaso válido con un reintento estructurado. Si la primera salida no cumple el
 * esquema, se le devuelve al modelo el error exacto y el esquema JSON, una sola vez; si vuelve a fallar, el
 * coordinador recibe un traspaso "blocked" que él mismo construye (nunca uno inventado a partir de texto suelto).
 */
import { ContratoInvalido, Traspaso, validarConEsquema, z, type Mensaje, type Modelo } from "../../../../ts/neon/index.ts";

export async function pedirTraspaso(modelo: Modelo, mensajes: Mensaje[], de: string, taskId: string, reintentos = 1) {
  const ms = [...mensajes];
  let ultimo = "";
  for (let intento = 0; intento <= reintentos; intento++) {
    const r = await modelo.responder(ms, intento ? { esquema: z.toJSONSchema(Traspaso) as Record<string, unknown> } : {});
    try {
      const t = validarConEsquema(Traspaso, r.texto);
      if (t.from !== de || t.task_id !== taskId) throw new ContratoInvalido(`from debe ser "${de}" y task_id "${taskId}"`);
      return { traspaso: t, intentos: intento + 1 };
    } catch (e) {
      ultimo = (e as Error).message;
      ms.push({ role: "assistant", content: r.texto },
        { role: "user", content: `Tu traspaso no es válido: ${ultimo}. Responde SOLO con el JSON del esquema.` });
    }
  }
  const bloqueado: Traspaso = { task_id: taskId, from: de, to: "coordinator", status: "blocked", facts: {}, evidence: [],
    uncertainties: [`traspaso inválido tras ${reintentos + 1} intentos: ${ultimo}`], requested_next_action: "human_review" };
  return { traspaso: bloqueado, intentos: reintentos + 1 };
}
