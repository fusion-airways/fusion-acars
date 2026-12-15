#!/bin/bash
# Interactive owner provisioning with no concurrent application writer.
set -euo pipefail
umask 077
cd /opt/fusion/fusion-acars
test "$(id -un)" = fusion
case "${1:-}" in
    fusion|fusion-demo) name=$1 ;;
    *) exit 2 ;;
esac
test -t 0
exec 9>/var/lib/fusion/backups/.lock
flock -n 9
set -a
source "../config/$name.env"
set +a
systemctl --user stop "$name.socket" "$name.service"
trap 'systemctl --user start "$name.service"' EXIT
if [ "${2:-}" = seed ] && [ "$name" = fusion-demo ]; then
    read -rp "Demo pilot ID: " pilot
    ../venv/bin/python -m flask --app app init-round-trip --pilot-id "$pilot"
else
    ../venv/bin/python -m flask --app app init-admin
fi
