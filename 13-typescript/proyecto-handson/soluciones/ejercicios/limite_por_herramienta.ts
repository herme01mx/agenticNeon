/**
 * Ejercicio 2 (solución): un límite de llamadas POR herramienta, sin tocar el bucle. Se envuelve cada herramienta;
 * pasada la cuota, devuelve un error tipado que el modelo puede leer ("limite_herramienta").
 */
import { ErrorHerramienta, type Herramienta } from "../../../../ts/neon/index.ts";

export function conLimite(hs: Herramienta<any>[], limites: Record<string, number>, porDefecto = 3): Herramienta<any>[] {
  const usos = new Map<string, number>();
  return hs.map((h) => ({ ...h, funcion: (e: unknown) => {
    const n = (usos.get(h.nombre) ?? 0) + 1;
    usos.set(h.nombre, n);
    const max = limites[h.nombre] ?? porDefecto;
    if (n > max) throw new ErrorHerramienta("limite_herramienta", `${h.nombre} ya se usó ${max} veces en esta tarea; no la repitas`);
    return h.funcion(e);
  } }));
}
