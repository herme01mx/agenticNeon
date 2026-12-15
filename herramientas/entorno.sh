# shellcheck shell=bash
# Entorno del curso. Uso, en cada terminal (bash o zsh):  source herramientas/entorno.sh
if [ -n "${BASH_SOURCE:-}" ]; then _src="${BASH_SOURCE[0]}"; else _src="${(%):-%x}"; fi
CURSO="$(cd "$(dirname "$_src")/.." && pwd)"
export CURSO LAB="$CURSO/.lab"
export PATH="$LAB/venv/bin:$CURSO/ts/node_modules/.bin:$PATH"
# "import neon" desde cualquier carpeta: la biblioteca que se construye durante el curso
export PYTHONPATH="$CURSO/herramientas${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1

# Modelos por defecto (se pueden cambiar antes de hacer source)
export OLLAMA_URL="${OLLAMA_URL:-http://localhost:11434/v1}"
export OLLAMA_API_BASE="${OLLAMA_API_BASE:-${OLLAMA_URL%/v1}}"   # el nombre que usa LiteLLM (módulo 12)
export MODELO_LOCAL="${MODELO_LOCAL:-ollama:llama3.2:3b}"
export MODELO_GRATIS="${MODELO_GRATIS:-openrouter:google/gemma-4-31b-it:free}"
export MODELO_RESPALDO="${MODELO_RESPALDO:-google/gemma-4-26b-a4b-it:free,nvidia/nemotron-3.5-lightning:free}"   # OpenRouter prueba estos si el primero falla
export MODELO_NEON="${MODELO_NEON:-openrouter:google/gemini-4-neon}"   # de pago: protegido por NEON_PERMITIR_PAGO

# Las claves viven en ficheros con permisos 600, nunca en el código ni en el historial
for _f in "$HOME/.config/openrouter.env" "$HOME/.config/gemini.env"; do
  if [ -r "$_f" ]; then set -a; . "$_f"; set +a; fi
done
# Tope diario de peticiones a OpenRouter que se permite el propio curso (la cuenta gratuita da 50)
export OPENROUTER_TOPE_DIA="${OPENROUTER_TOPE_DIA:-40}"
unset _src _f
