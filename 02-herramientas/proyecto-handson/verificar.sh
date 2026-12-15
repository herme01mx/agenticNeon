#!/usr/bin/env bash
# Módulo 2: herramientas. Protocolo, ejecutor, confirmación, idempotencia (sin modelo) y un caso real con el modelo local.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Protocolo, errores tipados, confirmación, idempotencia y tiempo máximo (modelo simulado)"
contiene "9 pruebas del módulo y de los ejercicios" <(pytest_q test_02.py ejercicios/) "9 passed"

paso "2. El esquema que ve el modelo"
python -c "from tienda import Tienda; from tienda.herramientas import herramientas; import json
print(json.dumps([h.esquema() for h in herramientas(Tienda()) if h.nombre=='crear_reembolso'][0], ensure_ascii=False))" > "$T/esq.txt"
contiene "sin campos extra" "$T/esq.txt" '"additionalProperties": false'
contiene "4 campos obligatorios" "$T/esq.txt" '"required": \["pedido_id", "importe", "token", "clave_idempotencia"\]'

paso "3. El agente de verdad, con la persona diciendo que no (modelo local)"
if hay_ollama; then
  TRAZA="$T/traza.jsonl" python soporte.py C02 --no > "$T/c02.txt" 2>&1; sangrar < "$T/c02.txt" | tail -8
  contiene "sin aprobación, la tienda no cambia" "$T/c02.txt" "efectos en la tienda: \[\]"
  no_contiene "la traza no guarda el token" "$T/traza.jsonl" "ELG-[0-9a-f]"
  no_contiene "la traza no guarda el email del cliente" "$T/traza.jsonl" "@"
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 2: herramientas"
