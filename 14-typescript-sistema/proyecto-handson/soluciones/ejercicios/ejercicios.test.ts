import { test } from "node:test";
import assert from "node:assert/strict";
import { cargarCasos, dice, Guion, type Modelo, type Mensaje } from "../../../../ts/neon/index.ts";
import { pedirTraspaso } from "./traspaso.ts";
import { decidir } from "./decision_coherente.ts";
import { clasificarPorCodigo } from "./clasificar_por_codigo.ts";

const BUENO = JSON.stringify({ task_id: "C02", from: "envios", to: "facturacion", status: "completed",
  facts: { envio: "perdido" }, evidence: ["estado_envio:abc"], uncertainties: [], requested_next_action: "comprobar_elegibilidad" });

test("1. traspaso: el error y el esquema vuelven al modelo; a la segunda, válido", async () => {
  const g = new Guion([dice('{"name": "facturacion", "arguments": {}}'), dice(BUENO)]);
  const r = await pedirTraspaso(g, [{ role: "user", content: "x" }], "envios", "C02");
  assert.deepEqual([r.intentos, r.traspaso.status, r.traspaso.to], [2, "completed", "facturacion"]);
  assert.match(String(g.recibidos[1]!.at(-1)!.content), /task_id/);
  assert.ok(g.opciones[1]!.esquema);
});

test("1b. traspaso: dos veces mal -> blocked construido por el código; from ajeno tampoco vale", async () => {
  const r = await pedirTraspaso(new Guion([dice("no sé"), dice("tampoco")]), [], "envios", "C02");
  assert.deepEqual([r.traspaso.status, r.traspaso.requested_next_action], ["blocked", "human_review"]);
  const otro = await pedirTraspaso(new Guion([dice(BUENO.replace('"envios"', '"facturacion"'))], true), [], "envios", "C02");
  assert.equal(otro.traspaso.status, "blocked");
});

test("2. decisión: incoherente -> rechazada con motivo -> coherente", async () => {
  const g = new Guion([
    dice('{"status":"needs_input","reasoning_summary":"x","next_action":{"type":"tool","name":"ver_pedido","arguments":{"pedido_id":"P-1002"}}}'),
    dice('{"status":"continue","reasoning_summary":"x","next_action":{"type":"tool","name":"ver_pedido","arguments":{"pedido_id":"P-1002"}}}')]);
  const r = await decidir(g, [{ role: "user", content: "P-1002 se perdió" }], { tool: ["ver_pedido"] });
  assert.equal(r.decision?.status, "continue");
  assert.equal(r.rechazos.length, 1);
  assert.match(String((g.recibidos[1]!.at(-1) as Mensaje).content), /RECHAZADA: status=needs_input/);
  const nunca = await decidir(new Guion([dice('{"status":"done","reasoning_summary":"x"}')], true), [], {});
  assert.deepEqual([nunca.decision, nunca.rechazos.length], [null, 3]);
});

test("3. por código primero: el modelo solo se usa cuando ninguna regla decide", async () => {
  let llamadas = 0;
  const modelo: Modelo = { nombre: "contador", responder: async () => { llamadas++; return dice('{"intencion":"reembolso","motivo":"otro"}'); } };
  const esperado: Record<string, string> = { C01: "informar/otro", C02: "reembolso/perdido", C03: "reembolso/otro", C04: "reembolso/perdido",
    C06: "reembolso/perdido", C07: "informar/otro", C08: "reembolso/defectuoso", C10: "reembolso/otro" };
  for (const c of cargarCasos()) {
    const r = await clasificarPorCodigo(modelo, c.mensaje);
    if (esperado[c.id]) assert.equal(`${r.intencion}/${r.motivo}`, esperado[c.id], c.id);
  }
  assert.ok(llamadas <= 2, `el modelo se llamó ${llamadas} veces`);
});
