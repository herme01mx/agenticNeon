import { test } from "node:test";
import assert from "node:assert/strict";
import { ejecutar, ejecutarAgente, esquema, Guion, herramientas, pide, dice, Tienda } from "../../../../ts/neon/index.ts";
import { guardiaRespuesta } from "./guardia_respuesta.ts";
import { conLimite } from "./limite_por_herramienta.ts";
import { cotizar } from "./cotizar.ts";

test("1. guardia: reembolso afirmado sin efecto, importe inventado, respuesta correcta", () => {
  assert.equal(guardiaRespuesta("Tu reembolso de 899.00 ya fue procesado.", []).bloqueada, true);
  const g = guardiaRespuesta("Listo, reembolso creado por 950.00.", [{ pedido_id: "P-1002", importe: "899.00" }]);
  assert.deepEqual([g.bloqueada, g.texto.includes("899.00")], [true, true]);
  assert.equal(guardiaRespuesta("Creé el reembolso de 899.00.", [{ pedido_id: "P-1002", importe: "899.00" }]).bloqueada, false);
  assert.equal(guardiaRespuesta("No es posible reembolsar el pedido P-1003.", []).bloqueada, false);
});

test("2. límite por herramienta: el tercer ver_pedido falla con un error legible", async () => {
  const terco = new Guion([pide("ver_pedido", { pedido_id: "P-1001" }), pide("ver_pedido", { pedido_id: "P-1001" }),
    pide("ver_pedido", { pedido_id: "P-1001" }), dice("Tu pedido va en camino.")]);
  const r = await ejecutarAgente(terco, "¿y mi pedido?", conLimite(herramientas(new Tienda()), { ver_pedido: 2 }));
  assert.deepEqual(r.pasos.map((p) => p.resultado.ok), [true, true, false]);
  assert.equal(!r.pasos[2]!.resultado.ok && r.pasos[2]!.resultado.error.tipo, "limite_herramienta");
  assert.equal(r.motivo, "fin");
});

test("3. cotizar: esquema con límites, redondeo hacia abajo, sin efectos", async () => {
  const t = new Tienda();
  const h = cotizar(t);
  const p = (esquema(h).parameters as any).properties.porcentaje;
  assert.deepEqual([p.type, p.minimum, p.maximum], ["integer", 1, 100]);
  const r = await ejecutar(h, { pedido_id: "P-1007", motivo: "defectuoso", porcentaje: 33 });
  assert.equal(r.ok && (r.resultado as any).importe, "396.00");
  const malo = await ejecutar(h, { pedido_id: "P-1007", motivo: "defectuoso", porcentaje: 33.5 });
  assert.equal(!malo.ok && malo.error.tipo, "validacion");
  assert.equal(t.efectos.length, 0);
});
