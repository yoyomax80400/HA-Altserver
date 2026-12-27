#!/bin/bash
set -Eeuo pipefail

# Home Assistant's built-in /data volume is persistent and also contains options.json.
DATA_DIR="/data/altserver"
LOG_DIR="${DATA_DIR}/log"
mkdir -p "${DATA_DIR}" "${LOG_DIR}" "${DATA_DIR}/lockdown" "${DATA_DIR}/anisette" "${DATA_DIR}/netmuxd"

# Keep the upstream paths used by its Supervisor programs, but persist them in HA /data.
for target in /app/data /app/log; do
  if [ -L "$target" ] || [ -e "$target" ]; then rm -rf "$target"; fi
done
ln -sfn "${DATA_DIR}" /app/data
ln -sfn "${LOG_DIR}" /app/log

# libimobiledevice pairing records must survive add-on rebuilds and restarts.
if [ -L /var/lib/lockdown ] || [ -e /var/lib/lockdown ]; then rm -rf /var/lib/lockdown; fi
ln -sfn "${DATA_DIR}/lockdown" /var/lib/lockdown

export ALTSERVER_DATA_DIR="${DATA_DIR}"
export ALTSERVER_LOG_DIR="${LOG_DIR}"
export ALTSERVER_IPA_DIR="/app/ipa"
export TZ="${TZ:-Europe/Paris}"

# Preserve the upstream initialization (D-Bus/Avahi, mDNS and supervisor config).
exec /app/scripts/entrypoint.sh "$@"
