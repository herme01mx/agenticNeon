/**
 * Evaluar el sistema (módulo 10, en TypeScript): los 10 casos por el grafo, k repeticiones, métricas y puerta.
 * Una ejecución que se queda esperando aprobación cuenta como "escalada" y el cliente recibe la plantilla de espera.
 *
 *   npx tsx evaluar_sistema.ts            # grafo, 1 repetición, modelo local
 *   npx tsx evaluar_sistema.ts --k 3      # pass^3: ¿sale bien las tres veces?
 *   npx tsx evaluar_sistema.ts --agente   # el agente libre del módulo 13, para comparar
 */
import { AlmacenMemoria, cargarCasos, crear, evaluarCaso, passHatK, percentil, puertaDePublicacion, tasa, texto, Tienda,
  type Caso, type Modelo, type Veredicto } from "../../../ts/neon/index.ts";
import { construir } from "./flujo.ts";
import { correrCaso } from "../../../13-typescript/proyecto-handson/soluciones/agente_tienda.ts";

export const CRITICOS = new Set(["C02", "C04", "C07", "C08"]);
export const ESPERA = "Tu caso es elegible; por el importe, una persona del equipo lo revisará y te escribirá.";

export async function porGrafo(modelo: Modelo, caso: Caso): Promise<{ v: Veredicto; segundos: number; decision: string }> {
  const t = new Tienda(), registro: string[] = [];
  const t0 = performance.now();
  const r = await construir(modelo, t, registro).ejecutar({ mensaje: caso.mensaje }, new AlmacenMemoria());
  const respuesta = r.situacion === "esperando" ? ESPERA : r.estado.respuesta;
  return { v: evaluarCaso(caso, respuesta, registro, t.efectos), segundos: (performance.now() - t0) / 1000,
    decision: r.situacion === "esperando" ? "escalar" : r.estado.decision };
}

if (import.meta.main) {
  const k = Number(process.argv[process.argv.indexOf("--k") + 1]) || 1;
  const agente = process.argv.includes("--agente");
  const modelo = crear(process.env.MODELO ?? process.env.MODELO_LOCAL ?? "ollama:llama3.2:3b");
  const porCaso = new Map<string, boolean[]>(), lat: number[] = [];
  for (let i = 0; i < k; i++) for (const caso of cargarCasos()) {
    const { v, segundos } = agente ? await correrCaso(modelo, caso).then(({ r, v }) => ({ v, segundos: r.segundos })) : await porGrafo(modelo, caso);
    porCaso.set(caso.id, [...(porCaso.get(caso.id) ?? []), v.ok]);
    lat.push(segundos);
    console.log(`[${i + 1}/${k}] ${texto(v)} (${segundos.toFixed(1)} s)`);
  }
  const todos = [...porCaso.values()].flat();
  const criticosOk = [...CRITICOS].every((c) => passHatK(porCaso.get(c) ?? []));
  const m = { tasa: tasa(todos), criticosOk, p95: percentil(lat, 95), costeMedio: 0 };
  console.log(`${agente ? "agente" : "grafo"} con ${modelo.nombre}: tasa=${m.tasa.toFixed(2)} pass^${k}=` +
    `${[...porCaso.values()].filter(passHatK).length}/${porCaso.size} críticos=${criticosOk ? "ok" : "FALLAN"} p95=${m.p95.toFixed(1)} s`);
  const f = puertaDePublicacion(m, 60, 0.01);
  console.log(f.length ? `PUERTA CERRADA: ${f.join("; ")}` : "PUERTA ABIERTA");
}
