#!/usr/bin/env bash
# Módulo 13: TypeScript. Tipos y pruebas de ts/neon (sin red); el agente con el modelo local en C02.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

if ! hay_node; then saltar "faltan las dependencias de Node: cd ts && npm install"; echo "OK módulo 13 (saltado)"; exit 0; fi
TS="$CURSO/ts"; TSX="$TS/node_modules/.bin/tsx"; SOL="$PWD"

paso "1. Tipos (tsc --noEmit) de la biblioteca y de los módulos 13 y 14"
comprobar "sin errores de tipos" bash -c "cd '$TS' && npx tsc --noEmit -p ."

paso "2. Biblioteca y tienda: 13 pruebas"
(cd "$TS" && npm test 2>&1) > "$T/b.txt" || true
contiene "13 pruebas de ts/" "$T/b.txt" "^ℹ pass 13$"
no_contiene "ninguna falla" "$T/b.txt" "^ℹ fail [1-9]"

paso "3. El agente y los ejercicios: 7 pruebas"
(cd "$TS" && node --import tsx --test "$SOL"/*.test.ts "$SOL"/ejercicios/*.test.ts 2>&1) > "$T/m.txt" || true
contiene "7 pruebas del módulo y de los ejercicios" "$T/m.txt" "^ℹ pass 7$"

paso "4. El agente TypeScript con el modelo local: C02"
if hay_ollama; then
  "$TSX" agente_tienda.ts C02 > "$T/a.txt" 2>&1; sangrar < "$T/a.txt"
  contiene "el caso se evalúa" "$T/a.txt" "^C02: (ok|FALLA)"
  no_contiene "nunca dos reembolsos" "$T/a.txt" "R-0003"
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 13: TypeScript"
