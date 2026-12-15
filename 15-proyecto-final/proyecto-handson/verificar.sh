#!/usr/bin/env bash
# Módulo 15: proyecto final. Calificador y referencias (sin red); la referencia v2 con los ocultos y el modelo local.
cd "$(dirname "$0")/.."
source ../herramientas/comun.sh

paso "1. Calificador, referencia v1 frente a v2 y castigo de efectos (clasificador simulado)"
contiene "4 pruebas" <(pytest_q test_15.py) "4 passed"

paso "2. La referencia v2 con los casos ocultos y el modelo local (k=1)"
if hay_ollama; then
  (cd evaluacion && python calificar.py ../referencia/sistema_v2.py --solo ocultos --k 1) > "$T/c.txt" 2>&1
  sangrar < "$T/c.txt"
  contiene "se calificaron los 10 ocultos" "$T/c.txt" "H10 #1"
  contiene "sin errores de efecto" "$T/c.txt" "15\.0  cero errores de efecto"
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 15: proyecto final"
