# shellcheck shell=bash
# Funciones comunes de los verificar.sh. Uso: source ../../herramientas/comun.sh
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/entorno.sh"

if [[ ! -x "$LAB/venv/bin/python" ]]; then
  echo "Falta el laboratorio: ejecuta primero herramientas/preparar_lab.sh"; exit 1
fi

paso() { echo "== $*"; }
# comprobar "descripción" orden...   -> ok si la orden termina bien
comprobar() { local d=$1; shift; if "$@" >"$T/ultima.log" 2>&1; then echo "  ok: $d"; else echo "  FALLO: $d"; sed 's/^/    | /' "$T/ultima.log" | tail -25; return 1; fi; }
# igual "descripción" obtenido esperado
igual() { if [[ "$2" == "$3" ]]; then echo "  ok: $1 ($2)"; else echo "  FALLO: $1: se obtuvo '$2', se esperaba '$3'"; return 1; fi; }
# contiene "descripción" fichero patrón (expresión regular extendida)
contiene() { if grep -Eq -- "$3" "$2"; then echo "  ok: $1"; else echo "  FALLO: $1: no aparece /$3/ en $2"; sed 's/^/    | /' "$2" | tail -20; return 1; fi; }
# no_contiene "descripción" fichero patrón
no_contiene() { if ! grep -Eq -- "$3" "$2"; then echo "  ok: $1"; else echo "  FALLO: $1: aparece /$3/"; grep -E -- "$3" "$2" | head -5; return 1; fi; }
sangrar() { sed 's/^/  /'; }
# ¿Hay Ollama? ¿Hay clave de OpenRouter y cupo? Las pruebas con modelos reales se saltan (y lo dicen) si no.
hay_ollama() { curl -sf "${OLLAMA_URL%/v1}/api/version" >/dev/null; }
hay_openrouter() { [[ -n "${OPENROUTER_API_KEY:-}" ]] && python -m neon.cuota --quedan "${1:-1}" >/dev/null 2>&1; }
hay_node() { [[ -d "$CURSO/ts/node_modules/@google/genai" ]]; }
saltar() { echo "  SALTADO: $*"; }
# pytest silencioso que devuelve la línea de resumen
pytest_q() { python -m pytest -q -p no:cacheprovider "$@" 2>&1 | tail -1; }
T="$(mktemp -d)"
trap 'rm -rf -- "$T"' EXIT
