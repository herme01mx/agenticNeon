#!/usr/bin/env bash
# Módulo 12: ADK. Adaptador, grafo, pausa y callbacks (sin red); una aprobación en dos procesos con el modelo local.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Adaptador, Workflow, JoinNode, RequestInput, confirmación, guardia y eventos (modelos de guion)"
contiene "9 pruebas del módulo y de los ejercicios" <(pytest_q test_12.py ejercicios/ 2>/dev/null) "9 passed"

paso "2. Aprobación humana en dos procesos (DatabaseSessionService)"
if hay_ollama; then
  export APROBACIONES="$T/aprob"
  python grafo_adk.py iniciar C04 > "$T/a.txt" 2>/dev/null; sangrar < "$T/a.txt"
  contiene "el proceso 1 se detiene esperando" "$T/a.txt" "^esperando: "
  pausa=$(sed -n 's/^esperando: //p' "$T/a.txt")
  python grafo_adk.py decidir "$pausa" si > "$T/b.txt" 2>/dev/null; sangrar < "$T/b.txt"
  contiene "el proceso 2 crea el reembolso aprobado" "$T/b.txt" '"decision": "reembolsar"'
  p1=$(grep -oE '^pid=[0-9]+' "$T/a.txt"); p2=$(grep -oE '^pid=[0-9]+' "$T/b.txt")
  if [[ -n "$p1" && "$p1" != "$p2" ]]; then echo "  ok: dos procesos distintos ($p1, $p2)"; else echo "  FALLO: mismo proceso"; exit 1; fi
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 12: ADK"
