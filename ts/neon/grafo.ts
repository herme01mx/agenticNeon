/**
 * El mismo motor de grafos mínimo que neon/grafo.py, en TypeScript. El estado es un esquema de zod y se valida en
 * cada cambio; las ramas sin dependencias van a la vez (Promise.all); un nodo `unir` espera a las que se le dicen; la
 * ruta que elige un nodo se valida contra sus aristas; `Pausa` guarda el estado en disco (un JSON por ejecución) y
 * `reanudar` lo sigue en otro proceso.
 *
 *   const g = new Grafo(Estado).nodo("cargar", cargar).arista(INICIO, "cargar") ...
 *   const r = await g.ejecutar({ mensaje }, new Almacen(".lab/grafos"));   // r.situacion: "fin" | "esperando"
 *   await g.reanudar(r.runId, { aprobado: true, aprobador: "ana" }, almacen);
 */
import { randomUUID } from "node:crypto";
import { mkdirSync, readFileSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import type { z } from "zod";

export const INICIO = "START", FIN = "END";

export class Pausa extends Error {
  constructor(public motivo: string, public datos: Record<string, unknown> = {}) { super(motivo); }
}
export class RutaInvalida extends Error {}

type Salida<S> = Partial<S> | void | [Partial<S> | void, string];
export type FnNodo<S> = (estado: S) => Salida<S> | Promise<Salida<S>>;

export interface Ejecucion<S> { runId: string; estado: S; camino: string[]; situacion: "fin" | "esperando"; pausa?: Record<string, unknown> }

type Guardado = { estado: unknown; pendientes: string[]; camino: string[]; pausa: Record<string, unknown> };
export interface Persistencia { guardar(runId: string, d: Guardado): void; cargar(runId: string): Guardado; borrar(runId: string): void }

/** Para pruebas y evaluaciones: vive lo que el proceso. */
export class AlmacenMemoria implements Persistencia {
  private m = new Map<string, string>();
  guardar(runId: string, d: Guardado) { this.m.set(runId, JSON.stringify(d)); }
  cargar(runId: string): Guardado {
    const d = this.m.get(runId);
    if (!d) throw new Error(`no hay ninguna ejecución en pausa con run_id=${runId}`);
    return JSON.parse(d);
  }
  borrar(runId: string) { this.m.delete(runId); }
}

export class Almacen implements Persistencia {
  constructor(private dir: string) { mkdirSync(dir, { recursive: true }); }
  private f(runId: string) {
    if (!/^[a-f0-9]{12}$/.test(runId)) throw new Error(`run_id no válido: ${runId}`);   // nada de rutas inventadas
    return join(this.dir, `${runId}.json`);
  }
  guardar(runId: string, d: { estado: unknown; pendientes: string[]; camino: string[]; pausa: Record<string, unknown> }) {
    writeFileSync(this.f(runId), JSON.stringify(d, null, 1), { mode: 0o600 });
  }
  cargar(runId: string) {
    if (!existsSync(this.f(runId))) throw new Error(`no hay ninguna ejecución en pausa con run_id=${runId}`);
    return JSON.parse(readFileSync(this.f(runId), "utf8")) as { estado: unknown; pendientes: string[]; camino: string[]; pausa: Record<string, unknown> };
  }
  borrar(runId: string) { rmSync(this.f(runId), { force: true }); }
}

export class Grafo<T extends z.ZodType<Record<string, unknown>>, S extends z.infer<T> = z.infer<T>> {
  private nodos = new Map<string, { fn: FnNodo<S>; espera: Set<string> }>();
  private aristas: [string, string, string | null][] = [];
  constructor(private tipo: T, private maxPasos = 50) {}

  nodo(nombre: string, fn: FnNodo<S>) { this.nodos.set(nombre, { fn, espera: new Set() }); return this; }
  unir(nombre: string, fn: FnNodo<S>, espera: string[]) { this.nodos.set(nombre, { fn, espera: new Set(espera) }); return this; }
  arista(desde: string, hacia: string, ruta: string | null = null) {
    for (const n of [desde, hacia]) if (n !== INICIO && n !== FIN && !this.nodos.has(n)) throw new Error(`nodo desconocido: ${n}`);
    this.aristas.push([desde, hacia, ruta]);
    return this;
  }
  rutas(nodo: string) { return new Set(this.aristas.filter(([d, , r]) => d === nodo && r !== null).map(([, , r]) => r!)); }
  private siguientes(nodo: string, ruta: string | null): string[] {
    const salidas = this.aristas.filter(([d]) => d === nodo);
    if (ruta !== null && !salidas.some(([, , r]) => r === ruta))
      throw new RutaInvalida(`${nodo} eligió la ruta "${ruta}", que no está entre [${[...this.rutas(nodo)].join(", ")}]`);
    return salidas.filter(([, , r]) => r === null || r === ruta).map(([, h]) => h);
  }

  async ejecutar(inicial: unknown, almacen?: Persistencia, runId = randomUUID().replaceAll("-", "").slice(0, 12),
                 pendientes?: string[], caminoPrevio: string[] = []): Promise<Ejecucion<S>> {
    let estado = this.tipo.parse(inicial) as S;
    const camino = [...caminoPrevio];
    const hechos = new Set(camino);
    let frente = pendientes ?? this.siguientes(INICIO, null);
    for (let paso = 0; paso < this.maxPasos; paso++) {
      frente = [...new Set(frente)].filter((n) => n !== FIN);
      if (!frente.length) return { runId, estado, camino, situacion: "fin" };
      const listos = frente.filter((n) => [...this.nodos.get(n)!.espera].every((e) => hechos.has(e)));
      if (!listos.length) throw new Error(`bloqueo: [${frente}] esperan ramas que no llegarán`);
      const aplazados = frente.filter((n) => !listos.includes(n));
      const instantanea = structuredClone(estado);          // todas las ramas leen el mismo estado
      const res = await Promise.allSettled(listos.map(async (n) => this.nodos.get(n)!.fn(structuredClone(instantanea))));
      const siguiente = [...aplazados];
      for (const [i, nombre] of listos.entries()) {
        const r = res[i]!;
        if (r.status === "rejected") {
          if (!(r.reason instanceof Pausa)) throw r.reason;
          if (!almacen) throw new Error("un nodo pidió una pausa y no hay almacén donde guardar el estado");
          const pausa = { nodo: nombre, motivo: r.reason.motivo, ...r.reason.datos };
          almacen.guardar(runId, { estado, pendientes: [nombre, ...aplazados], camino, pausa });
          return { runId, estado, camino, situacion: "esperando", pausa };
        }
        const [cambios, ruta] = Array.isArray(r.value) ? r.value : [r.value, null];
        estado = this.tipo.parse({ ...estado, ...(cambios ?? {}) }) as S;
        camino.push(nombre);
        hechos.add(nombre);
        siguiente.push(...this.siguientes(nombre, ruta));
      }
      frente = siguiente;
    }
    throw new Error(`más de ${this.maxPasos} pasos: ¿un ciclo sin condición de salida?`);
  }

  /** Sigue una ejecución en pausa; el evento (p. ej. {aprobado: true, aprobador: "ana"}) entra en el estado. */
  async reanudar(runId: string, evento: Partial<S>, almacen: Persistencia): Promise<Ejecucion<S>> {
    const d = almacen.cargar(runId);
    almacen.borrar(runId);
    return this.ejecutar({ ...(d.estado as object), ...evento }, almacen, runId, d.pendientes, d.camino);
  }
}
