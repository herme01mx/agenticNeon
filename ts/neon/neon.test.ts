import { test } from "node:test";
import assert from "node:assert/strict";
import { z } from "zod";
import { ejecutarAgente, llamadas, presupuesto } from "./agente.ts";
import { ejecutar, esquema, herramienta, ErrorHerramienta } from "./herramientas.ts";
import { aGemini, crear, fechaLocal, PagoNoAutorizado } from "./llm.ts";
import { dice, Guion, pide } from "./simulador.ts";
import { herramientas, Tienda } from "../tienda/tienda.ts";

test("esquema estricto y errores tipados", async () => {
  const h = herramientas(new Tienda()).find((x) => x.nombre === "crear_reembolso")!;
  const s = esquema(h).parameters as any;
  assert.equal(s.additionalProperties, false);
  assert.deepEqual(s.required, ["pedido_id", "importe", "token", "clave_idempotencia"]);
  const r = await ejecutar(h, { pedido_id: "1002", importe: "899", token: "x", clave_idempotencia: "k-123456" }, () => true);
  assert.equal(!r.ok && r.error.tipo, "validacion");
  const sin = await ejecutar(h, { pedido_id: "P-1002", importe: "899", token: "x", clave_idempotencia: "k-123456" });
  assert.equal(!sin.ok && sin.error.tipo, "sin_confirmacion");
});

test("tiempo máximo", async () => {
  const lenta = herramienta({ nombre: "lenta", descripcion: "x", entrada: z.object({}), timeoutMs: 50,
    funcion: () => new Promise((ok) => setTimeout(ok, 500)) });
  const r = await ejecutar(lenta, {});
  assert.equal(!r.ok && r.error.tipo, "tiempo");
  const falla = herramienta({ nombre: "f", descripcion: "x", entrada: z.object({}), funcion: () => { throw new ErrorHerramienta("no_elegible", "no"); } });
  assert.equal(((await ejecutar(falla, {})) as any).error.tipo, "no_elegible");
});

test("el agente: camino feliz con confirmación", async () => {
  const t = new Tienda();
  const g = new Guion([pide("comprobar_elegibilidad", { pedido_id: "P-1002", motivo: "perdido" }),
    (ms) => pide("crear_reembolso", { pedido_id: "P-1002", importe: "899.00", clave_idempotencia: "reemb-P-1002",
      token: JSON.parse((ms.at(-1) as any).content).resultado.token }),
    dice("Reembolso R-0002 de 899.00 creado.")]);
  const r = await ejecutarAgente(g, "P-1002 perdido", herramientas(t), { confirmar: () => true });
  assert.equal(r.motivo, "fin");
  assert.deepEqual(llamadas(r), ["comprobar_elegibilidad", "crear_reembolso"]);
  assert.equal(t.efectos[0]!.importe, "899.00");
});

test("el agente: límites", async () => {
  const terco = new Guion([pide("ver_pedido", { pedido_id: "P-9999" })], true);
  assert.equal((await ejecutarAgente(terco, "x", herramientas(new Tienda()))).motivo, "fallos_repetidos");
  const caro = new Guion([dice("x", 0.06)].map(() => ({ ...pide("ver_pedido", { pedido_id: "P-1001" }), coste: 0.03 })), true);
  assert.equal((await ejecutarAgente(caro, "x", herramientas(new Tienda()), { presupuesto: presupuesto({ maxCoste: 0.05 }) })).motivo, "max_coste");
});

test("la guardia de pago y la traducción a Gemini", () => {
  delete process.env.NEON_PERMITIR_PAGO;
  assert.throws(() => crear("openrouter:google/gemini-4-neon"), PagoNoAutorizado);
  assert.throws(() => crear("gemini:gemini-4-neon"), PagoNoAutorizado);
  const { contents } = aGemini([{ role: "user", content: "x" },
    { role: "assistant", content: null, tool_calls: [
      { id: "a", type: "function", function: { name: "ver_pago", arguments: "{}" } },
      { id: "b", type: "function", function: { name: "estado_envio", arguments: "{}" } }] },
    { role: "tool", tool_call_id: "a", content: "{\"ok\":true}" }, { role: "tool", tool_call_id: "b", content: "{\"ok\":true}" }]);
  assert.deepEqual(contents.map((c) => c.role), ["user", "model", "user"]);
  assert.deepEqual(contents[2].parts.map((p: any) => p.functionResponse.name), ["ver_pago", "estado_envio"]);
});

test("el cupo se anota con la fecha local, como en Python", () => {
  assert.equal(fechaLocal(new Date(2026, 11, 15, 23, 30)), "2026-12-15");   // en UTC-6 ya sería el 16 en UTC
});
