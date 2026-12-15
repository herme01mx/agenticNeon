#!/usr/bin/env bash
# Módulo 6: bucles. El bucle acotado y sus fallos (simulado), la cuenta del fallo 4, y el redactor con el modelo local.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Bucle acotado, cuatro fallos, criterios medibles y bucles por parte (modelo simulado)"
contiene "8 pruebas del módulo y de los ejercicios" <(pytest_q test_06.py ejercicios/) "8 passed"

paso "2. Fallo 4: un bucle grande frente a bucles pequeños"
python complejidad.py > "$T/c.txt"; sangrar < "$T/c.txt"
contiene "el grafo aprueba más" "$T/c.txt" "por parte: +aprueba el 92%"

paso "3. El redactor con el modelo local (como mucho 4 intentos)"
if hay_ollama; then
  python redactor.py > "$T/r.txt" 2>&1; sangrar < "$T/r.txt" | tail -12
  contiene "el bucle termina con un motivo" "$T/r.txt" "situacion=(exito|escalado) motivo=(aprobado|max_iteraciones|fallo_repetido|max_coste|max_segundos)"
  if grep -q "situacion=exito" "$T/r.txt"; then echo "  anotado: aprobado"; else echo "  anotado: escalado a una persona (es una salida válida)"; fi
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 6: bucles"
