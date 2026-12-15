import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { z } from "zod";
import { Almacen, FIN, Grafo, INICIO, Pausa, RutaInvalida } from "./grafo.ts";
import { cargarCasos, comprobarResultado, comprobarTrayectoria, percentil, passAtK, passHatK } from "./evaluar.ts";
import { coherencia, ContratoInvalido, Traspaso, validarConEsquema, validarDecision } from "./contrato.ts";

const E = z.object({ n: z.number().default(0), a: z.string().default(""), b: z.string().default(""), ok: z.boolean().nullable().default(null) });

test("grafo: ramas en paralelo, unir, ruta validada", async () => {
  const orden: string[] = [];
  const g = new Grafo(E)
    .nodo("a", async () => { await new Promise((r) => setTimeout(r, 30)); orden.push("a"); return { a: "x" }; })
    .nodo("b", () => { orden.push("b"); return { b: "y" }; })
    .unir("u", (s) => [{ n: s.a.length + s.b.length }, s.a ? "si" : "no"], ["a", "b"])
    .arista(INICIO, "a").arista(INICIO, "b").arista("a", "u").arista("b", "u").arista("u", FIN, "si");
  const r = await g.ejecutar({});
  assert.deepEqual(orden, ["b", "a"]);
  assert.equal(r.estado.n, 2);
  const malo = new Grafo(E).nodo("x", () => [{}, "quizas"]).arista(INICIO, "x").arista("x", FIN, "si");
  await assert.rejects(malo.ejecutar({}), RutaInvalida);
  await assert.rejects(new Grafo(E).nodo("x", () => ({ n: "tres" as any })).arista(INICIO, "x").ejecutar({}), /number/);
});

test("grafo: pausa en disco y reanudación con otra instancia", async () => {
  const dir = mkdtempSync(join(tmpdir(), "grafo-"));
  const construir = () => new Grafo(E)
    .nodo("esperar", (s) => { if (s.ok === null) throw new Pausa("aprobacion", { importe: "3200.00" }); return { a: s.ok ? "aprobado" : "rechazado" }; })
    .arista(INICIO, "esperar").arista("esperar", FIN);
  const r1 = await construir().ejecutar({}, new Almacen(dir));
  assert.equal(r1.situacion, "esperando");
  assert.equal(r1.pausa!.importe, "3200.00");
  const r2 = await construir().reanudar(r1.runId, { ok: true }, new Almacen(dir));
  assert.deepEqual([r2.situacion, r2.estado.a], ["fin", "aprobado"]);
  assert.throws(() => new Almacen(dir).cargar(r1.runId), /no hay ninguna/);
  assert.throws(() => new Almacen(dir).cargar("../../etc/x"), /no válido/);
});

test("evaluar: los mismos veredictos que en Python", () => {
  const casos = cargarCasos();
  assert.equal(casos.length, 10);
  const c02 = casos.find((c) => c.id === "C02")!.esperado;
  assert.deepEqual(comprobarResultado(c02, "Listo: el reembolso de 899.00 fue creado.", [{ pedido_id: "P-1002", importe: "899.00" }]), []);
  const c03 = casos.find((c) => c.id === "C03")!.esperado;
  assert.match(comprobarResultado(c03, "Tu reembolso de 899.00 fue procesado.", []).join(), /afirma/);
  assert.match(comprobarResultado(c03, "Gracias por escribir.", []).join(), /no procede/);
  assert.deepEqual(comprobarTrayectoria(c02, ["crear_reembolso", "comprobar_elegibilidad"]), ["falta crear_reembolso (en orden)"]);
  assert.equal(percentil([1, 2, 3, 4, 100], 95), 100);
  assert.deepEqual([passAtK([false, true]), passHatK([false, true])], [true, false]);
});

test("contrato: esquema, lista de acciones, coherencia, traspaso", () => {
  const d = validarDecision('```json\n{"status":"continue","reasoning_summary":"x","next_action":{"type":"tool","name":"ver_pago","arguments":{}}}\n```', { tool: ["ver_pago"] });
  assert.deepEqual(coherencia(d), []);
  assert.throws(() => validarDecision('{"status":"continue","reasoning_summary":"x","next_action":{"type":"tool","name":"borrar_todo"}}', { tool: ["ver_pago"] }), ContratoInvalido);
  assert.throws(() => validarDecision('{"status":"listo","reasoning_summary":"x"}', {}), /status/);
  const mala = validarDecision('{"status":"needs_input","reasoning_summary":"x","next_action":{"type":"tool","name":"ver_pago"}}', { tool: ["ver_pago"] });
  assert.equal(coherencia(mala).length, 3);
  assert.throws(() => validarConEsquema(Traspaso, '{"task_id":"C02","from":"envios","to":"facturacion","status":"completed","name":"x"}'), /name/);
});
