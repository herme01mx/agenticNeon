#!/usr/bin/env bash
# Módulo 9: memoria. Tipos, reglas de escritura, temas y ciclo de sesión (sin red); similitud real con nomic-embed-text.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Cuatro tipos, reglas de escritura, temas, caducidad, controles y extracción asíncrona (sin red)"
contiene "8 pruebas del módulo y de los ejercicios" <(pytest_q test_09.py ejercicios/) "8 passed"

paso "2. Lo que significa un coseno (nomic-embed-text)"
if hay_ollama && curl -sf "${OLLAMA_URL%/v1}/api/tags" | grep -q nomic-embed-text; then
  python similitud.py > "$T/s.txt" 2>&1; sangrar < "$T/s.txt"
  python - "$T/s.txt" <<'PY'
import re, sys
filas = [(float(m.group(1)), m.group(2)) for m in re.finditer(r"^\s+([0-9.]+)\s+(misma idea|parecidas, distinta)", open(sys.argv[1]).read(), re.M)]
misma = max(v for v, t in filas if t == "misma idea"); contraria = max(v for v, t in filas if t != "misma idea")
print(f"  {'ok' if contraria > misma else 'anotado'}: la pareja contraria más parecida ({contraria:.3f}) "
      f"{'supera' if contraria > misma else 'no supera'} a la paráfrasis más parecida ({misma:.3f})")
PY
else saltar "Ollama o nomic-embed-text no disponibles"; fi

echo "OK módulo 9: memoria"
