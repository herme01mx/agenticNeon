import { test } from "node:test";
import assert from "node:assert/strict";
import { aCentavos, aTexto, Tienda } from "./tienda.ts";

test("la política da lo mismo que en Python para los 8 pedidos", () => {
  const t = new Tienda();
  const r = (id: string, m: string) => { const e = t.comprobarElegibilidad(id, m); return `${e.elegible}:${e.razon}:${e.maximo}`; };
  assert.equal(r("P-1001", "otro"), "false:envio_en_curso:0.00");
  assert.equal(r("P-1002", "perdido"), "true:envio_perdido:899.00");
  assert.equal(r("P-1003", "otro"), "false:fuera_de_plazo:0.00");
  assert.equal(r("P-1004", "perdido"), "true:envio_perdido:3200.00");
  assert.equal(r("P-1005", "perdido"), "false:ya_reembolsado:0.00");
  assert.equal(r("P-1006", "otro"), "false:motivo_no_valido:0.00");
  assert.equal(r("P-1007", "defectuoso"), "true:producto_defectuoso:1200.00");
  assert.equal(r("P-1008", "otro"), "false:no_pagado:0.00");
});

test("centavos, no coma flotante", () => {
  assert.equal(aCentavos("0.1") + aCentavos("0.2"), aCentavos("0.3"));
  assert.equal(aTexto(aCentavos("899")), "899.00");
});

test("las reglas del servidor: token, máximo, aprobación, idempotencia", () => {
  const t = new Tienda();
  const tok = t.comprobarElegibilidad("P-1004", "perdido").token!;
  assert.throws(() => t.crearReembolso("P-1004", "3200.00", "ELG-inventado0000", "k-1"), /token_invalido|no es válido/);
  assert.throws(() => t.crearReembolso("P-1004", "3300.00", tok, "k-1"), /máximo/);
  assert.throws(() => t.crearReembolso("P-1004", "3200.00", tok, "k-1"), /aprobación/);
  t.aprobar("P-1004", "3200", "ana");
  assert.equal(t.crearReembolso("P-1004", "3200.00", tok, "k-1").reembolso_id, "R-0002");
  assert.equal(t.crearReembolso("P-1004", "3200.00", tok, "k-1").estado, "ya_existia");
  assert.equal(t.efectos.length, 1);
});
