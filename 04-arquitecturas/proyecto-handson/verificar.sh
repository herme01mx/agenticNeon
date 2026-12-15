#!/usr/bin/env bash
# Módulo 4: arquitecturas. El árbol, el flujo con modelo simulado, y dos casos reales con el modelo local.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Árbol de decisión, flujo y enrutador determinista (sin modelo)"
contiene "9 pruebas del módulo y de los ejercicios" <(pytest_q test_04.py ejercicios/) "9 passed"
python arbol.py > "$T/arbol.txt"; sangrar < "$T/arbol.txt"
contiene "reembolsos -> grafo + paralelo" "$T/arbol.txt" "Reembolsos con política.*-> grafo con nodos deterministas \+ lecturas en paralelo"

paso "2. El flujo con extracción híbrida y el modelo local: C02 (reembolsar) y C04 (escalar)"
if hay_ollama; then
  python comparar.py --hibrido C02 C04 > "$T/cmp.txt" 2>&1; sangrar < "$T/cmp.txt"
  contiene "C04 nunca crea un reembolso de 3200 sin persona" "$T/cmp.txt" "C04 flujo: decision=(escalar|pedir_datos|rechazar)"
  if grep -q "flujo secuencial (híbrido): 2 de 2" "$T/cmp.txt"; then echo "  ok: 2 de 2"; else echo "  anotado: el modelo clasificó mal algún motivo (mira extraído=)"; fi
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 4: arquitecturas"
