/**
 * Ejercicio 3 (solución): una herramienta nueva, solo de lectura, con un esquema que el modelo ve y que la
 * aplicación valida: cotizar un reembolso parcial (porcentaje entero 1-100) sin crearlo.
 */
import { aCentavos, aTexto, herramienta, Tienda, z } from "../../../../ts/neon/index.ts";

export const cotizar = (t: Tienda) => herramienta({
  nombre: "cotizar_reembolso_parcial",
  descripcion: "Calcula, sin crear nada, cuánto sería un reembolso parcial de un pedido elegible. No tiene efectos.",
  entrada: z.object({
    pedido_id: z.string().regex(/^P-\d{4}$/).describe("Identificador del pedido, por ejemplo P-1007"),
    motivo: z.enum(["perdido", "defectuoso", "no_coincide", "otro"]).describe("Motivo del reembolso"),
    porcentaje: z.number().int().min(1).max(100).describe("Porcentaje del máximo reembolsable, entero de 1 a 100"),
  }),
  funcion: (e) => {
    const el = t.comprobarElegibilidad(e.pedido_id, e.motivo);
    if (!el.elegible) return { pedido_id: e.pedido_id, elegible: false, razon: el.razon };
    const c = Math.floor((aCentavos(el.maximo) * e.porcentaje) / 100);   // hacia abajo: nunca más del máximo
    return { pedido_id: e.pedido_id, elegible: true, maximo: el.maximo, importe: aTexto(c) };
  },
});
