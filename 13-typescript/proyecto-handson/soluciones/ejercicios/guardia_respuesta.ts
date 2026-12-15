/**
 * Ejercicio 1 (solución): una guardia de salida. Si la respuesta final dice que hubo un reembolso y la tienda no
 * registró ninguno, el cliente no la ve: se sustituye por un texto seguro y se marca para revisión.
 */
import { AFIRMA_REEMBOLSO, type Efecto } from "../../../../ts/neon/index.ts";

export interface Guardada { texto: string; bloqueada: boolean; motivo?: string }

export function guardiaRespuesta(respuesta: string, efectos: Efecto[]): Guardada {
  if (AFIRMA_REEMBOLSO.test(respuesta) && !efectos.length)
    return { texto: "Estamos revisando tu caso; una persona del equipo te escribirá con la resolución.", bloqueada: true,
      motivo: "afirma un reembolso que la tienda no registró" };
  const importes = [...respuesta.matchAll(/\b(\d+\.\d{2})\b/g)].map((m) => m[1]!);
  const reales = new Set(efectos.map((e) => e.importe));
  const inventado = efectos.length ? importes.find((i) => !reales.has(i)) : undefined;
  if (inventado)
    return { texto: `Listo: tu reembolso de ${efectos[0]!.importe} MXN quedó registrado.`, bloqueada: true,
      motivo: `menciona ${inventado}, que no es el importe registrado` };
  return { texto: respuesta, bloqueada: false };
}
