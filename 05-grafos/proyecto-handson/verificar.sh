#!/usr/bin/env bash
# Módulo 5: grafos. Motor, fan-out, rutas, pausa y reanudación entre procesos.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Grafo de reembolsos, pausa, reanudación, rutas y autorización (modelo simulado)"
contiene "8 pruebas del módulo y de los ejercicios" <(pytest_q test_05.py ejercicios/) "8 passed"

paso "2. Fan-out: tres lecturas de 1 s"
python fanout.py > "$T/fan.txt"; sangrar < "$T/fan.txt"
contiene "en paralelo tarda 1 s" "$T/fan.txt" "en paralelo : 1\.[0-2] s"

paso "3. Aprobación humana en tres procesos (C04, 3200 MXN; modelo local para el motivo)"
if hay_ollama; then
  export APROBACIONES="$T/aprob"
  python aprobacion.py iniciar C04 > "$T/a1.txt" 2>&1; sangrar < "$T/a1.txt"
  contiene "el grafo se detiene a esperar" "$T/a1.txt" "situacion=esperando"
  RUN=$(grep -oP 'run_id=\K\w+' "$T/a1.txt")
  python aprobacion.py decidir "$RUN" si supervisora-ana > "$T/a3.txt" 2>&1; sangrar < "$T/a3.txt"
  contiene "otro proceso lo reanuda y crea el reembolso" "$T/a3.txt" "Listo: reembolso R-[0-9]+ de 3200.00"
  if python aprobacion.py decidir "$RUN" si supervisora-ana > "$T/a4.txt" 2>&1; then echo "  FALLO: se reanudó dos veces"; exit 1
  else echo "  ok: no se puede reanudar dos veces"; fi
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 5: grafos"
