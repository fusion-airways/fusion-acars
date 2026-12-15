#!/bin/bash
# Run as fusion. Use a new snapshot directory every time. Never prune here.
set -euo pipefail
umask 077
cd /opt/fusion
test "$(id -un)" = fusion
exec 9>/var/lib/fusion/backups/.lock
flock -n 9
dest=$(mktemp -d "/var/lib/fusion/backups/$(date -u +%Y%m%dT%H%M%SZ).XXXXXX")
git -C fusion-acars rev-parse HEAD > "$dest/commit"
test -z "$(git -C fusion-acars status --porcelain)"
venv/bin/pip freeze > "$dest/requirements.txt"
cp -a config serve.py manage.sh snapshot.sh "$dest/"
cp -a "$HOME"/.config/systemd/user/fusion{,-demo}.{service,socket} "$dest/"
check_databases() {
    local db
    test -s "$1/logbook.db"
    for db in "$1"/*.db "$1"/*.sqlite3; do
        if [ -f "$db" ]; then
            test "$(sqlite3 -readonly "$db" 'pragma integrity_check')" = ok
        fi
    done
}
resume=()
for name in fusion fusion-demo; do
    if systemctl --user is-active --quiet "$name.service"; then resume+=("$name.service"); fi
done
trap 'if (( ${#resume[@]} )); then systemctl --user start "${resume[@]}"; fi' EXIT
systemctl --user stop fusion{,-demo}.{socket,service}
for dir in data demo; do
    src="/var/lib/fusion/$dir"
    check_databases "$src"
    cp -a "$src" "$dest/"
    check_databases "$dest/$dir"
done
touch "$dest/complete"
echo "$dest"
