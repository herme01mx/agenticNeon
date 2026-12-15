/** Un modelo falso con guion (como neon/simulador.py): respuestas fijadas de antemano, y anota lo que recibe. */
import type { Mensaje, Modelo, Opciones, Respuesta } from "./llm.ts";

let ids = 0;
export const pide = (nombre: string, args: Record<string, unknown> = {}): Respuesta =>
  ({ texto: "", llamadas: [{ id: `llamada-${++ids}`, nombre, args }], entrada: 100, salida: 20, coste: 0, modelo: "guion", segundos: 0, fin: "tool_calls" });
export const dice = (texto: string, coste = 0): Respuesta =>
  ({ texto, llamadas: [], entrada: 100, salida: 20, coste, modelo: "guion", segundos: 0, fin: "stop" });

export class Guion implements Modelo {
  nombre = "guion";
  recibidos: Mensaje[][] = [];
  opciones: Opciones[] = [];
  constructor(private pasos: (Respuesta | ((m: Mensaje[]) => Respuesta))[], private repetirUltimo = false) {}
  async responder(mensajes: Mensaje[], o: Opciones = {}): Promise<Respuesta> {
    this.recibidos.push(structuredClone(mensajes));
    this.opciones.push(o);
    let i = this.recibidos.length - 1;
    if (i >= this.pasos.length) {
      if (!this.repetirUltimo || !this.pasos.length) throw new Error(`el guion solo tiene ${this.pasos.length} pasos`);
      i = this.pasos.length - 1;
    }
    const p = this.pasos[i]!;
    return structuredClone(typeof p === "function" ? p(mensajes) : p);
  }
}
