#!/usr/bin/env bash
# Ejecuta los verificar.sh de los 16 módulos y guarda la salida de cada uno en herramientas/esperado/NN.txt.
# Con Ollama en CPU tarda bastante más de media hora. Para no gastar cupo de OpenRouter: OPENROUTER_TOPE_DIA=0.
set -uo pipefail
CURSO="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$CURSO/herramientas/esperado"
ok=0; fallos=()
inicio=$(date +%s)
for v in "$CURSO"/[0-9][0-9]-*/proyecto-handson/verificar.sh; do
  m=$(basename "$(dirname "$(dirname "$v")")"); n=${m%%-*}
  t0=$(date +%s)
  if bash "$v" > "$CURSO/herramientas/esperado/$n.txt" 2>&1; then ok=$((ok + 1)); r=OK; else fallos+=("$m"); r=FALLO; fi
  printf '%-32s %-6s %4ds\n' "$m" "$r" $(( $(date +%s) - t0 ))
done
total=$(( ${#fallos[@]} + ok ))
echo "== $ok de $total módulos OK en $(( ($(date +%s) - inicio) / 60 )) minutos"
[ ${#fallos[@]} -eq 0 ] || { echo "Fallaron: ${fallos[*]}"; exit 1; }
