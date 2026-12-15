#!/usr/bin/env bash
# Módulo 3: el contrato de salida. Validación sin modelo y el agente por contrato con el modelo local.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Contrato, lista permitida, confirmación, evidencia, revisor y coherencia (modelo simulado)"
contiene "8 pruebas del módulo y de los ejercicios" <(pytest_q test_03.py ejercicios/) "8 passed"

paso "2. La primera decisión de 2 casos, con esquema (modelo local)"
if hay_ollama; then
  python - > "$T/dec.txt" 2>&1 <<'PY'
import os
from decision import SISTEMA_CONTRATO, describir, esquema_decision
from neon.contrato import validar_decision
from neon.evaluar import cargar_casos
from neon.llm import crear
from tienda import Tienda
from tienda.herramientas import herramientas
hs = herramientas(Tienda()); m = crear(os.environ["MODELO_LOCAL"]); casos = {c["id"]: c for c in cargar_casos()}
for cid in ("C01", "C02"):
    r = m.responder([{"role": "system", "content": SISTEMA_CONTRATO.format(herramientas=describir(hs))},
                     {"role": "user", "content": casos[cid]["mensaje"]}], esquema=esquema_decision())
    d = validar_decision(r.texto, {"tool": {h.nombre for h in hs}, "response": {"responder"}})
    print(cid, "válida", d.status, d.next_action.type if d.next_action else None)
PY
  sangrar < "$T/dec.txt"
  contiene "con esquema, las 2 decisiones cumplen el contrato" "$T/dec.txt" "C02 válida"
else saltar "Ollama no está en marcha"; fi

echo "OK módulo 3: contrato de salida"
