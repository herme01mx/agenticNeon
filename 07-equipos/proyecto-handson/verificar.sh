#!/usr/bin/env bash
# Módulo 7: equipos. Especialistas, coordinador y traspasos (sin red); un caso con el modelo local.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Herramientas separadas, coordinador, traspaso validado, reintento, delegación y actualizaciones (sin red)"
contiene "7 pruebas del módulo y de los ejercicios" <(pytest_q test_07.py ejercicios/) "7 passed"

paso "2. El equipo con el modelo local: C02"
if hay_ollama; then
  python equipo_tienda.py C02 > "$T/e.txt" 2>&1; sangrar < "$T/e.txt"
  contiene "el caso termina con un resultado evaluado" "$T/e.txt" "resultado: "
  no_contiene "ningún reembolso duplicado" "$T/e.txt" "efectos=\[\{[^]]*\}, \{"
  if grep -q "resultado: ok" "$T/e.txt"; then echo "  anotado: reembolso creado por el equipo"
  else echo "  anotado: el equipo no llegó al reembolso (con 3B es habitual; mira si el traspaso fue rechazado)"; fi
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 7: equipos"
