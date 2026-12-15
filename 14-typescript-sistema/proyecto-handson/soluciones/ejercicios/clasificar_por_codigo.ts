/**
 * Ejercicio 3 (solución): clasificar primero con reglas y llamar al modelo solo cuando ninguna regla decide.
 * Menos llamadas, menos latencia, y las frases claras dejan de depender del modelo.
 */
import { type Modelo } from "../../../../ts/neon/index.ts";
import { clasificar, peticion } from "../flujo.ts";

const sinTildes = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const REEMBOLSO = /\b(reembols\w*|devuel\w*|devolver|devolucion|cancel\w*|mi dinero)\b/;
const INFORMAR = /\b(donde esta|como va|cuando llega|llego perfecto|gracias)\b/;
const MOTIVOS: [RegExp, "perdido" | "defectuoso" | "no_coincide" | "otro"][] = [
  [/\b(perdi\w*|nunca llego|no (me )?ha llegado|no llego)\b/, "perdido"],
  [/\b(defectuos\w*|rot[oa]s?|no funciona|fallas?)\b/, "defectuoso"],
  [/\b(no (es|era) lo que (pedi|compre)|equivocad\w*|otro modelo)\b/, "no_coincide"],
  [/\b(ya no (me gusta|lo quiero)|cambie de opinion)\b/, "otro"],
];

export async function clasificarPorCodigo(modelo: Modelo, mensaje: string) {
  const t = sinTildes(peticion(mensaje));
  const reembolso = REEMBOLSO.test(t), informar = INFORMAR.test(t);
  const motivo = MOTIVOS.find(([re]) => re.test(t))?.[1];
  if (informar && !reembolso && !motivo) return { intencion: "informar" as const, motivo: "otro" as const, por: "codigo" };
  if (motivo && (reembolso || motivo === "perdido" || motivo === "defectuoso")) return { intencion: "reembolso" as const, motivo, por: "codigo" };
  const c = await clasificar(modelo, mensaje);
  return { intencion: c?.intencion ?? "reembolso", motivo: c?.motivo ?? "otro", por: "modelo" };
}
