#!/bin/bash
set -Eeuo pipefail

# These paths are persistent Home Assistant mounts declared in config.yaml.
mkdir -p /app/data/anisette /app/data/netmuxd /app/data/log \
         /app/ipa /var/lib/lockdown

export ALTSERVER_DATA_DIR=/app/data
export ALTSERVER_IPA_DIR=/app/ipa
export ALTSERVER_LOG_DIR=/app/data/log
export TZ="${TZ:-Europe/Paris}"

# Load the mandatory Web UI password from Supervisor's options file.
export WEB_PASSWORD
WEB_PASSWORD="$(python3 - <<'PY'
import json
from pathlib import Path
candidates = [Path("/app/data/options.json"), Path("/data/options.json")]
options_path = next((p for p in candidates if p.is_file()), None)
if options_path is None:
    raise SystemExit("options.json Home Assistant introuvable")
with options_path.open("r", encoding="utf-8") as f:
    options = json.load(f)
print(options.get("web_password", ""), end="")
PY
)"

if [ -z "${WEB_PASSWORD}" ]; then
  echo "[ha-altserver] ERREUR: configure un mot de passe Web dans les options de l'application."
  exit 1
fi

echo "[ha-altserver] Démarrage des services AltServer upstream..."
/usr/bin/supervisord -n -c /etc/supervisor/supervisord.conf &
SUPERVISOR_PID=$!

cleanup() {
  echo "[ha-altserver] Arrêt..."
  kill -TERM "${SUPERVISOR_PID}" 2>/dev/null || true
  wait "${SUPERVISOR_PID}" 2>/dev/null || true
}
trap cleanup EXIT TERM INT

# The web panel is the foreground process. Supervisor keeps AltServer/netmuxd/Anisette alive.
python3 /app/ha-web.py
