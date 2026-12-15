#!/usr/bin/env bash
# Módulo 11: guardas, CI y observabilidad. Todo sin modelo.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Puertas, trampas, trazas, revisor (contrato) y ejercicios"
contiene "7 pruebas del módulo y de los ejercicios" <(pytest_q test_11.py ejercicios/) "7 passed"

paso "2. Ocho cambios propuestos: uno pasa, siete se bloquean"
python trampas.py > "$T/tr.txt"; sangrar < "$T/tr.txt"
igual "escenarios bloqueados" "$(grep -c ': BLOQUEADO$' "$T/tr.txt")" "7"
contiene "la prueba inútil no falla contra el código roto" "$T/tr.txt" "test_inutil falla contra la versión rota: False"

paso "3. Métricas y alertas desde la traza, sin datos personales"
python observar.py > "$T/ob.txt"; sangrar < "$T/ob.txt" | tail -22
contiene "alerta por errores de herramienta" "$T/ob.txt" "tasa_error_herramienta=0.50 supera 0.2"
no_contiene "ningún email en la traza" "$T/ob.txt" "@ejemplo"
contiene "usuarios con seudónimo" "$T/ob.txt" '"user_id": "usr-[0-9a-f]{10}"'

echo "OK módulo 11: guardas, CI y observabilidad"
