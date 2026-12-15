#!/usr/bin/env bash
# Módulo 0: fundamentos. El laboratorio, una llamada, la semilla y la regla práctica medida.
cd "$(dirname "$0")/soluciones"
source ../../../herramientas/comun.sh

paso "1. La biblioteca y la regla práctica, sin modelo"
contiene "19 pruebas de la biblioteca neon y la tienda" <(pytest_q "$CURSO/herramientas/pruebas") "19 passed"
contiene "4 pruebas del módulo (regla práctica, Guion, guardia de pago)" <(pytest_q test_00.py ejercicios/test_ejercicios.py) "4 passed"
python regla_practica.py | sangrar

if ! hay_ollama; then saltar "Ollama no responde: el resto necesita un modelo local"; echo "OK módulo 0 (parcial)"; exit 0; fi

paso "2. Una llamada (Ollama)"
python hola.py > "$T/hola.txt"; sangrar < "$T/hola.txt"
contiene "responde y mide tokens" "$T/hola.txt" "tokens: entrada=[0-9]+ salida=[0-9]+"

paso "3. La semilla hace repetible la respuesta"
python semilla.py > "$T/semilla.txt"; sangrar < "$T/semilla.txt"
contiene "misma semilla, misma respuesta" "$T/semilla.txt" "misma semilla, misma respuesta: True"

paso "4. Lo exacto no se le pide al modelo (se anota, no se exige)"
python exactitud.py > "$T/exact.txt"; sangrar < "$T/exact.txt"
contiene "el código da el total exacto" "$T/exact.txt" "el código dice: 8947.94"

paso "5. Ejercicios: lo que cuesta el prompt de sistema y la suma con herramienta"
python ejercicios/tokens_sistema.py > "$T/tok.txt"; sangrar < "$T/tok.txt"
contiene "el prompt de sistema cuesta cientos de tokens por petición" "$T/tok.txt" "el prompt cuesta [2-3][0-9]{2} por petición"
python ejercicios/suma_con_herramienta_v2.py > "$T/suma.txt"; sangrar < "$T/suma.txt"
contiene "la herramienta da el total exacto" "$T/suma.txt" "¿la herramienta dio el total exacto\?: True"

paso "6. Una llamada a Gemma 4 gratis en OpenRouter (1 petición)"
if hay_openrouter 3; then
  if python hola.py "$MODELO_GRATIS" > "$T/or.txt" 2>&1; then sangrar < "$T/or.txt"
    contiene "Gemma (o su respaldo) responde con texto" "$T/or.txt" "respuesta: [^ ]"
  else tail -2 "$T/or.txt" | sangrar; saltar "el modelo gratuito no está disponible ahora (429 compartido)"; fi
else saltar "sin clave de OpenRouter o sin cupo hoy"; fi

echo "OK módulo 0: fundamentos"
