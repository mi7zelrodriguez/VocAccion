#!/usr/bin/env bash
# Arranque de VocAcción (Linux, macOS o Git Bash).
# Uso: bash scripts/arrancar.sh [--solo-comprobar]
set -euo pipefail

fallar() {
  echo "ERROR: $1" >&2
  exit 1
}

solo_comprobar=0
for argumento in "$@"; do
  case "$argumento" in
    --solo-comprobar) solo_comprobar=1 ;;
    *) fallar "argumento desconocido: $argumento" ;;
  esac
done

cd "$(dirname "${BASH_SOURCE[0]}")/.."

command -v swipl >/dev/null 2>&1 ||
  fallar "no se encontró swipl (SWI-Prolog) en el PATH. Instálalo desde \
https://www.swi-prolog.org/download/stable y agrega su carpeta bin al PATH."

if [[ ! -d .venv ]]; then
  python_sistema=""
  for candidato in python3.13 python3 python; do
    if command -v "$candidato" >/dev/null 2>&1 && "$candidato" -c 'import sys' >/dev/null 2>&1; then
      python_sistema="$candidato"
      break
    fi
  done
  [[ -n "$python_sistema" ]] || fallar "no se encontró Python. Instala Python 3.13."
  # El mismo mínimo que PYTHON_MINIMO en verificar_entorno.py, que aún no puede
  # ejecutarse aquí porque necesita las dependencias instaladas.
  "$python_sistema" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' ||
    fallar "la versión de Python es anterior a 3.11. Instala Python 3.13."
  echo "Creando el entorno virtual .venv ..."
  "$python_sistema" -m venv .venv || fallar "no se pudo crear .venv."
fi

if [[ -x .venv/bin/python ]]; then
  python_venv=".venv/bin/python"
elif [[ -x .venv/Scripts/python.exe ]]; then
  python_venv=".venv/Scripts/python.exe"
else
  fallar ".venv está incompleto. Borra la carpeta .venv y vuelve a ejecutar."
fi

# Versiones exactas con hashes (T12, D119); la lista de directas solo sirve para regenerar el lock.
lock="requirements.lock.txt"
[[ -f "$lock" ]] ||
  fallar "falta $lock. Vuelve a descargar el repositorio (o regenéralo como indica el README, sección Desarrollo)."
echo "Instalando dependencias desde $lock (la primera vez tarda) ..."
"$python_venv" -m pip install --disable-pip-version-check --quiet --require-hashes -r "$lock" ||
  fallar "pip no pudo instalar $lock. Revisa la conexión a internet; si el error habla de hashes, mira «Problemas frecuentes» en el README."

if [[ ! -e .env ]]; then
  cp .env.example .env
  echo "Se creó .env a partir de .env.example (GEMINI_MODE=off)."
fi

"$python_venv" scripts/verificar_entorno.py || fallar "la verificación del entorno falló (ver tabla)."

# Python crea la carpeta de RUTA_SESIONES e imprime el puerto del primer origen CORS local.
codigo='from urllib.parse import urlsplit
from backend.app.settings import cargar_settings
s = cargar_settings()
s.ruta_sesiones.parent.mkdir(parents=True, exist_ok=True)
urls = [urlsplit(o) for o in s.lista_origenes_cors]
print(next((u.port or 80 for u in urls if u.hostname in ("127.0.0.1", "localhost")), 8000))'
puerto="$("$python_venv" -c "$codigo" | tr -d '\r')" || fallar "no se pudo leer la configuración."

url="http://127.0.0.1:$puerto"
if [[ "$solo_comprobar" -eq 1 ]]; then
  echo "Comprobación correcta. Sin --solo-comprobar la aplicación queda en $url"
  exit 0
fi
echo "Abre $url en el navegador. Ctrl+C detiene el servidor."
exec "$python_venv" -m uvicorn backend.app.main:app --host 127.0.0.1 --port "$puerto"
