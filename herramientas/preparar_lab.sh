#!/usr/bin/env bash
# Prepara el laboratorio del curso en agenticNeon/.lab (unos 580 MB, casi todo LiteLLM y ADK) y las dependencias
# de TypeScript en ts/node_modules (unos 60 MB), sin permisos de administrador. Se puede ejecutar varias veces.
# Para quitarlo todo, borra .lab y ts/node_modules.
#
# Además necesitas (no lo instala este script):
#   - Ollama en http://localhost:11434 con llama3.2:3b y nomic-embed-text (este, para la memoria del módulo 9);
#   - opcional: una clave de OpenRouter en ~/.config/openrouter.env (chmod 600), ver el módulo 1;
#   - opcional: una clave de Gemini en ~/.config/gemini.env (chmod 600), ver el módulo 1.
set -euo pipefail
CURSO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAB="$CURSO/.lab"

# El Python del sistema, no el de otro entorno virtual que haya en el PATH
PY="${PYTHON:-/usr/bin/python3}"
echo "== Python $("$PY" --version | cut -d' ' -f2) ($PY) y el entorno virtual"
"$PY" -c 'import sys; assert sys.version_info >= (3, 12), "hace falta Python 3.12 o posterior"'

# Un entorno virtual apunta al Python con el que se creó. Si una actualización del sistema lo cambia,
# el entorno sigue ahí pero sus paquetes ya no se cargan. Se aparta y se crea otro.
if [ -e "$LAB/venv" ]; then
  viejo=$("$LAB/venv/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo roto)
  nuevo=$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')
  if [ "$viejo" != "$nuevo" ]; then
    aparte="$LAB/venv-$viejo-$(date +%Y%m%d%H%M%S)"
    mv "$LAB/venv" "$aparte"
    echo "  el entorno era de Python $viejo y el sistema tiene $nuevo: apartado en $aparte (bórralo cuando quieras)"
  fi
fi

if [ ! -x "$LAB/venv/bin/python" ]; then
  if "$PY" -c 'import ensurepip' 2>/dev/null; then
    "$PY" -m venv "$LAB/venv"
  elif "$PY" -m pip --version > /dev/null 2>&1; then
    echo "  sin ensurepip: entorno sin pip, se instala con el pip del sistema"
    "$PY" -m venv --without-pip "$LAB/venv"
  else
    echo "  ERROR: este Python no tiene ni ensurepip ni pip. En Ubuntu: sudo apt install python3-venv" >&2; exit 1
  fi
fi
if [ -x "$LAB/venv/bin/pip" ]; then PIP=("$LAB/venv/bin/pip")
else PIP=("$PY" -m pip --python "$LAB/venv/bin/python"); fi
"${PIP[@]}" install -q -r "$CURSO/requirements.txt"
"${PIP[@]}" list 2>/dev/null | grep -E '^(google-genai|google-adk|openai|anthropic|pydantic|litellm|pytest) ' | sed 's/^/  /'

echo "== Node y TypeScript (módulos 13 y 14)"
if command -v node > /dev/null && command -v npm > /dev/null; then
  echo "  node $(node --version), npm $(npm --version)"
  (cd "$CURSO/ts" && npm ci --silent --no-audit --no-fund) && echo "  ts/node_modules instalado desde package-lock.json"
else echo "  sin node/npm: los módulos 13 y 14 se saltarán. Instala Node 24 o posterior"; fi

echo "== Ollama"
if curl -sf http://localhost:11434/api/version > /dev/null; then
  for m in llama3.2:3b nomic-embed-text:latest; do
    if curl -s http://localhost:11434/api/tags | grep -q "\"$m\""; then echo "  $m: sí"
    else echo "  $m: NO. Descárgalo con: ollama pull ${m%:latest}"; fi
  done
else echo "  no responde en localhost:11434: instala Ollama (https://ollama.com) para los pasos con modelo local"; fi

echo "== Claves (opcionales)"
for f in openrouter gemini; do
  if [ -r "$HOME/.config/$f.env" ]; then echo "  $f: clave encontrada en ~/.config/$f.env"
  else echo "  $f: sin clave; los pasos que la necesitan se saltarán. Ver 01-modelos-gemini/README.md"; fi
done

du -sh "$LAB" | sed 's/^/  tamaño del laboratorio: /'
echo "  Carga el entorno con:  source $CURSO/herramientas/entorno.sh"
