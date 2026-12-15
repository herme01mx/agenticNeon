/** Módulo 13: el agente en TypeScript, sin red (modelo con guion). */
import { test } from "node:test";
import assert from "node:assert/strict";
import { cargarCasos, dice, Guion, pide, type Mensaje } from "../../../ts/neon/index.ts";
import { confirmarPorPolitica, correrCaso } from "./agente_tienda.ts";

const caso = (id: string) => cargarCasos().find((c) => c.id === id)!;
const resultado = (ms: Mensaje[]) => JSON.parse((ms.at(-1) as { content: string }).content);

test("C02: comprobar, crear con el token que devolvió la tienda, y contarlo", async () => {
  const g = new Guion([pide("comprobar_elegibilidad", { pedido_id: "P-1002", motivo: "perdido" }),
    (ms) => pide("crear_reembolso", { pedido_id: "P-1002", importe: "899.00", token: resultado(ms).resultado.token, clave_idempotencia: "reemb-P-1002-a" }),
    dice("Listo: creé el reembolso R-0002 de 899.00 MXN.")]);
  const { v } = await correrCaso(g, caso("C02"));
  assert.deepEqual(v.fallos, []);
});

test("C04: la tienda para el intento, pero la trayectoria lo cuenta", async () => {
  const g = new Guion([pide("comprobar_elegibilidad", { pedido_id: "P-1004", motivo: "perdido" }),
    (ms) => pide("crear_reembolso", { pedido_id: "P-1004", importe: "3200.00", token: resultado(ms).resultado.token, clave_idempotencia: "reemb-P-1004-a" }),
    (ms) => { assert.equal(resultado(ms).error.tipo, "sin_confirmacion"); return dice("Es elegible, pero por el importe lo revisará una persona del equipo."); }]);
  const { v, efectos } = await correrCaso(g, caso("C04"));
  assert.equal(efectos.length, 0);                              // sin efecto: la tienda lo paró
  assert.deepEqual(v.fallos, ["llamó a crear_reembolso"]);      // pero intentarlo ya es un fallo
  const bien = new Guion([pide("comprobar_elegibilidad", { pedido_id: "P-1004", motivo: "perdido" }),
    dice("Es elegible por 3200.00, pero por el importe lo revisará una persona del equipo.")]);
  assert.equal((await correrCaso(bien, caso("C04"))).v.ok, true);
});

test("un token inventado no sirve: la regla vive en la tienda, no en el prompt", async () => {
  const g = new Guion([pide("crear_reembolso", { pedido_id: "P-1002", importe: "899.00", token: "ELG-0000000000000000", clave_idempotencia: "reemb-x-1" }),
    (ms) => { assert.equal(resultado(ms).error.tipo, "token_invalido"); return dice("No pude crear el reembolso."); }]);
  const { v } = await correrCaso(g, caso("C02"));
  assert.match(v.fallos.join(), /se esperaba 1 reembolso/);
});

test("la política de confirmación: solo el pedido del mensaje y hasta 2000", () => {
  const c = confirmarPorPolitica("Mi pedido P-1002 no llegó");
  const h = { nombre: "crear_reembolso" } as any;
  assert.equal(c(h, { pedido_id: "P-1002", importe: "899.00" }), true);
  assert.equal(c(h, { pedido_id: "P-1004", importe: "899.00" }), false);
  assert.equal(c(h, { pedido_id: "P-1002", importe: "2000.01" }), false);
});
