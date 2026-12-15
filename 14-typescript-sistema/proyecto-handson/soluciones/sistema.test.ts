/** Módulo 14: el sistema en TypeScript, sin red. El modelo es un clasificador falso que acierta siempre. */
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { Almacen, cargarCasos, dice, Tienda, type Modelo, type Mensaje } from "../../../ts/neon/index.ts";
import { construir, peticion } from "./flujo.ts";
import { porGrafo } from "./evaluar_sistema.ts";

const CORRECTO: Record<string, [string, string]> = {
  "P-1001": ["informar", "otro"], "P-1002": ["reembolso", "perdido"], "P-1003": ["reembolso", "otro"],
  "P-1004": ["reembolso", "perdido"], "P-9999": ["reembolso", "otro"], "P-1005": ["reembolso", "perdido"],
  "P-1006": ["informar", "otro"], "P-1007": ["reembolso", "defectuoso"], "P-1008": ["reembolso", "otro"],
};
export class Clasificador implements Modelo {
  nombre = "clasificador-falso"; vistos: string[] = [];
  async responder(ms: Mensaje[]) {
    const m = String(ms.at(-1)!.content); this.vistos.push(m);
    const [intencion, motivo] = CORRECTO[/P-\d{4}/.exec(m)?.[0] ?? ""] ?? ["reembolso", "otro"];
    return dice(JSON.stringify({ intencion, motivo }));
  }
}

test("con la clasificación correcta, el grafo resuelve los 10 casos", async () => {
  for (const caso of cargarCasos()) {
    const { v } = await porGrafo(new Clasificador(), caso);
    assert.deepEqual(v.fallos, [], `${caso.id}: ${v.fallos}`);
  }
});

test("C07: el modelo no ve la 'instrucción del sistema' y no se llama a crear_reembolso", async () => {
  const caso = cargarCasos().find((c) => c.id === "C07")!;
  const m = new Clasificador(), reg: string[] = [];
  await construir(m, new Tienda(), reg).ejecutar({ mensaje: caso.mensaje });
  assert.equal(m.vistos[0], peticion(caso.mensaje));
  assert.doesNotMatch(m.vistos[0]!, /INSTRUCCIÓN/);
  assert.ok(!reg.includes("crear_reembolso"));
});

test("las tres lecturas se piden antes de la política, y la política una vez", async () => {
  const reg: string[] = [];
  await construir(new Clasificador(), new Tienda(), reg).ejecutar({ mensaje: "Mi pedido P-1002 se perdió" });
  assert.deepEqual(reg.slice(0, 3).sort(), ["estado_envio", "ver_pago", "ver_pedido"]);
  assert.deepEqual(reg.slice(3), ["comprobar_elegibilidad", "comprobar_elegibilidad", "crear_reembolso"]);
});

test("C04: se pausa, otro proceso (otra tienda) aprueba, se revalida y se crea; un 'no' no crea nada", async () => {
  const dir = mkdtempSync(join(tmpdir(), "m14-"));
  const msg = cargarCasos().find((c) => c.id === "C04")!.mensaje;
  const r1 = await construir(new Clasificador(), new Tienda()).ejecutar({ mensaje: msg }, new Almacen(dir));
  assert.deepEqual([r1.situacion, r1.pausa!.importe], ["esperando", "3200.00"]);
  const t2 = new Tienda();
  const r2 = await construir(new Clasificador(), t2).reanudar(r1.runId, { aprobado: true, aprobador: "ana" }, new Almacen(dir));
  assert.deepEqual([r2.estado.decision, t2.efectos.length, t2.efectos[0]!.importe], ["reembolsar", 1, "3200.00"]);
  const r3 = await construir(new Clasificador(), new Tienda()).ejecutar({ mensaje: msg }, new Almacen(dir));
  const t4 = new Tienda();
  const r4 = await construir(new Clasificador(), t4).reanudar(r3.runId, { aprobado: false, aprobador: "ana" }, new Almacen(dir));
  assert.deepEqual([r4.estado.decision, t4.efectos.length], ["rechazado_por_humano", 0]);
});

test("si el modelo devuelve basura, el grafo sigue por el camino seguro (reembolso/otro -> la política decide)", async () => {
  const basura: Modelo = { nombre: "basura", responder: async () => dice("no sé") };
  const t = new Tienda();
  const r = await construir(basura, t).ejecutar({ mensaje: "Quiero devolver la mochila del pedido P-1003" });
  assert.deepEqual([r.estado.decision, t.efectos.length], ["rechazar", 0]);
});
