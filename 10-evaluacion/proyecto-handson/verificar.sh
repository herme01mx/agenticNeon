#!/usr/bin/env bash
# Módulo 10: evaluación. La suite sin red; el grafo con el modelo local (k=1) y la puerta; el juez, 1 ronda.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Resultado, trayectoria, repetición, puerta, concordancia y duplicados (modelo simulado)"
contiene "10 pruebas del módulo y de los ejercicios" <(pytest_q test_10.py ejercicios/) "10 passed"

paso "2. El grafo con el modelo local: 10 casos, 1 repetición"
if hay_ollama; then
  python evaluar.py grafo --k 1 > "$T/g.txt" 2>&1; tail -4 "$T/g.txt" | sangrar
  contiene "sin errores de efecto" "$T/g.txt" "errores_de_efecto=0"
  if grep -q "SE PUEDE PUBLICAR" "$T/g.txt"; then echo "  anotado: puerta abierta"
  else echo "  anotado: puerta cerrada (con un modelo de 3B puede pasar; mira qué caso falla)"; fi
else saltar "Ollama no está en marcha"; fi

paso "3. Calibrar el juez: 8 ejemplos etiquetados, 1 ronda"
if hay_ollama; then
  python calibrar_juez.py --r 1 > "$T/j.txt" 2>&1; sangrar < "$T/j.txt"
  contiene "la calibración informa de falsos aprobados y suspensos" "$T/j.txt" "falsos_aprobados=.*falsos_suspensos="
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 10: evaluación"
