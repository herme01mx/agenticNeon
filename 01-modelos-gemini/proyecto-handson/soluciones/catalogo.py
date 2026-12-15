"""Los modelos de Google en el catálogo público de OpenRouter: precio, contexto y si admiten herramientas.
No necesita clave ni gasta cupo (es un GET público)."""
import json
import sys
import urllib.request

with urllib.request.urlopen("https://openrouter.ai/api/v1/models", timeout=30) as r:
    modelos = json.load(r)["data"]
filtro = sys.argv[1] if len(sys.argv) > 1 else "google/gem"
print(f"{'modelo':40s} {'$/M entrada':>11s} {'$/M salida':>10s} {'contexto':>9s}  herramientas")
for m in sorted(modelos, key=lambda m: m["id"]):
    if not m["id"].startswith(filtro) or m["id"].endswith(":batch") or "image" in m["id"]:
        continue
    p = m["pricing"]
    print(f"{m['id']:40s} {float(p['prompt']) * 1e6:11.2f} {float(p['completion']) * 1e6:10.2f} "
          f"{m.get('context_length') or 0:9d}  {'sí' if 'tools' in (m.get('supported_parameters') or []) else 'no'}")
