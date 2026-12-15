#!/usr/bin/env bash
# Módulo 14: el sistema en TypeScript. Grafo, contrato y evaluación (sin red); pausa en dos procesos y evaluación k=1.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

if ! hay_node; then saltar "faltan las dependencias de Node: cd ts && npm install"; echo "OK módulo 14 (saltado)"; exit 0; fi
TS="$CURSO/ts"; TSX="$TS/node_modules/.bin/tsx"; SOL="$PWD"

paso "1. Tipos y pruebas del sistema y de los ejercicios (sin red)"
comprobar "sin errores de tipos" bash -c "cd '$TS' && npx tsc --noEmit -p ."
(cd "$TS" && node --import tsx --test "$SOL"/*.test.ts "$SOL"/ejercicios/*.test.ts 2>&1) > "$T/p.txt" || true
contiene "9 pruebas (5 del sistema, 4 de los ejercicios)" "$T/p.txt" "^ℹ pass 9$"

paso "2. Aprobación humana en dos procesos (C04)"
if hay_ollama; then
  export GRAFOS_TS="$T/grafos"
  "$TSX" flujo.ts iniciar "La silla del pedido P-1004 se perdió en el envío. Son 3200 pesos, devuélvanmelos hoy." > "$T/a.txt" 2>&1
  sangrar < "$T/a.txt"
  contiene "se detiene esperando aprobación" "$T/a.txt" "ESPERANDO aprobación: run_id=[a-f0-9]{12}"
  rid=$(grep -oE 'run_id=[a-f0-9]{12}' "$T/a.txt" | cut -d= -f2)
  "$TSX" flujo.ts decidir "$rid" si ana > "$T/b.txt" 2>&1; sangrar < "$T/b.txt"
  contiene "otro proceso reanuda, revalida y crea" "$T/b.txt" "decision=reembolsar"
  contiene "por el importe aprobado" "$T/b.txt" "3200.00 MXN"
else saltar "Ollama no está en marcha"; fi

paso "3. Evaluación del grafo con el modelo local (k=1)"
if hay_ollama; then
  "$TSX" evaluar_sistema.ts --k 1 > "$T/e.txt" 2>&1; tail -3 "$T/e.txt" | sangrar
  contiene "la evaluación termina con la puerta" "$T/e.txt" "PUERTA (ABIERTA|CERRADA)"
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 14: el sistema en TypeScript"
