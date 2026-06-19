#!/usr/bin/env bash
#
# Lanzador para cron. Activa el entorno virtual (si existe) y ejecuta el bot
# desde el directorio del proyecto, de modo que encuentre config.yaml y .env.
#
# Ejemplo de línea de cron (todos los días a las 09:00):
#   0 9 * * * /ruta/al/proyecto/run_dca.sh >> /ruta/al/proyecto/logs/cron.log 2>&1

set -euo pipefail

# Directorio donde vive este script (= raíz del proyecto).
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# Activa el entorno virtual si está presente.
if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source ".venv/bin/activate"
fi

# Ejecuta el bot. Añade --live para operar en real (si tu cuenta no es testnet).
exec python -m src.main --config config.yaml "$@"
