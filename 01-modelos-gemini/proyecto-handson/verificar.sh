#!/usr/bin/env bash
# Módulo 1: los modelos de Gemini. Catálogo, traducción a Gemini sin red, coste, guardia de pago y respaldo.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. Traducción a Gemini, coste y guardia, sin red"
contiene "4 pruebas: coste, a_gemini, guardia de la API directa, llamadas paralelas" <(pytest_q test_01.py ejercicios/) "4 passed"
python coste.py 1606 98 1 > "$T/coste.txt"; sangrar < "$T/coste.txt"
contiene "C02 con Gemini 4 Neon: 0.00629 $" "$T/coste.txt" "gemini-4-neon +\\$ +0\.00629"
NEON_PERMITIR_PAGO= python gemini_directo.py > "$T/directo.txt" 2>&1 || true
tail -1 "$T/directo.txt" | sangrar
contiene "la guardia para la API directa" "$T/directo.txt" "PagoNoAutorizado"

paso "2. El catálogo público de OpenRouter (sin clave, sin cupo)"
if python catalogo.py google/gemini-4 > "$T/cat.txt" 2>&1; then sangrar < "$T/cat.txt"
  contiene "Gemini 4 Neon está en el catálogo, con herramientas" "$T/cat.txt" "google/gemini-4-neon .* sí"
else saltar "sin red"; fi

paso "3. Respaldo y razonamiento (2 peticiones a OpenRouter)"
if hay_openrouter 8; then
  if python respaldo.py > "$T/resp.txt" 2>&1; then sangrar < "$T/resp.txt"
    contiene "con max_tokens alto, responde" "$T/resp.txt" "max_tokens=2000: .*fin=stop"
    if grep -q "max_tokens=60: .*fin=length" "$T/resp.txt"; then echo "  anotado: con max_tokens=60 el razonamiento no dejó sitio a la respuesta"; fi
  else tail -2 "$T/resp.txt" | sangrar; saltar "ningún modelo gratuito disponible ahora"; fi
else saltar "sin clave de OpenRouter o sin cupo hoy"; fi

echo "OK módulo 1: modelos de Gemini"
