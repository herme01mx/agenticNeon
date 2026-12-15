#!/usr/bin/env bash
# Módulo 8: contexto y skills. Tres etapas, revisor y mapa (sin red); tamaño del contexto y activación con el modelo local.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Catálogo, tres etapas, lectura acotada, revisor de skills y mapa (sin red)"
contiene "7 pruebas del módulo y de los ejercicios" <(pytest_q test_08.py ejercicios/) "7 passed"

paso "2. Cuánto ocupa cada estrategia"
if hay_ollama; then python contexto.py > "$T/c.txt" 2>&1; else python contexto.py --estimar > "$T/c.txt" 2>&1; fi
sangrar < "$T/c.txt"
contiene "el catálogo es más corto que el manual" "$T/c.txt" "el catálogo ocupa el [0-9]{1,2}% del manual"

paso "3. La skill la elige el código (C02)"
if hay_ollama; then
  python con_skills.py --por-codigo C02 > "$T/s.txt" 2>&1; sangrar < "$T/s.txt"
  contiene "se precarga la skill de reembolsos" "$T/s.txt" "activadas=\['reembolsos \(código\)'\]"
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 8: contexto y skills"
