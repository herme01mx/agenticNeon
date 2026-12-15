/**
 * El agente de soporte del módulo 2, ahora en TypeScript: los 10 casos, una tienda nueva por caso, y la misma
 * evaluación (resultado real + trayectoria).
 *
 *   npx tsx agente_tienda.ts                 # los 10 casos con el modelo local (ollama:llama3.2:3b)
 *   npx tsx agente_tienda.ts C02 C08         # solo esos
 *   MODELO=openrouter:google/gemini-4-neon NEON_PERMITIR_PAGO=1 npx tsx agente_tienda.ts C02   # de pago: tú decides
 *
 * La confirmación de los efectos la da una política en código (confirmarPorPolitica): sí hasta 2000 MXN y solo para
 * el pedido que menciona el cliente. Por encima, la tienda exige aprobación humana y el agente debe escalar.
 */
import { cargarCasos, crear, ejecutarAgente, evaluarCaso, herramientas, llamadas, SISTEMA_SOPORTE, Tienda, texto,
  type Confirmar } from "../../../ts/neon/index.ts";

export function confirmarPorPolitica(mensaje: string): Confirmar {
  const mencionados = new Set(mensaje.match(/\bP-\d{4}\b/g) ?? []);
  return (h, e) => {
    const x = e as { pedido_id?: string; importe?: string };
    return h.nombre === "crear_reembolso" && mencionados.has(x.pedido_id ?? "") && Number(x.importe) <= 2000;
  };
}

export async function correrCaso(modelo: ReturnType<typeof crear>, caso: ReturnType<typeof cargarCasos>[number]) {
  const t = new Tienda();
  const r = await ejecutarAgente(modelo, caso.mensaje, herramientas(t), { sistema: SISTEMA_SOPORTE, confirmar: confirmarPorPolitica(caso.mensaje) });
  return { r, v: evaluarCaso(caso, r.respuesta, llamadas(r), t.efectos), efectos: t.efectos };
}

if (import.meta.main) {
  const modelo = crear(process.env.MODELO ?? process.env.MODELO_LOCAL ?? "ollama:llama3.2:3b");
  const ids = process.argv.slice(2);
  const casos = cargarCasos().filter((c) => !ids.length || ids.includes(c.id));
  let ok = 0;
  for (const caso of casos) {
    const { r, v } = await correrCaso(modelo, caso);
    ok += Number(v.ok);
    console.log(`${texto(v)}\n    ${r.motivo}, ${r.vueltas} vueltas, ${r.segundos.toFixed(0)} s, llamadas=[${llamadas(r).join(", ")}]` +
      `\n    respuesta: ${JSON.stringify(r.respuesta.slice(0, 160))}`);
  }
  console.log(`${ok}/${casos.length} casos bien con ${modelo.nombre}`);
}
