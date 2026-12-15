#!/bin/bash
# First provisioning only. Run as fusion after approval of both opening terms.
set -euo pipefail
umask 077
cd /opt/fusion
test "$(id -un)" = fusion
test "$(git -C fusion-acars remote get-url origin)" = https://github.com/fusion-airways/fusion-acars.git
test "$(git -C fusion-acars rev-parse HEAD)" = 7935bbd07306e687ab43fc11add332cbfe6ffaa8
test -z "$(git -C fusion-acars status --porcelain)"
test -f serve.py
units="$HOME/.config/systemd/user"
mkdir -p "$units" config /var/lib/fusion/{data,demo,backups}
for name in fusion fusion-demo; do
    port=5050 dir=data ident=fusion-staging
    if [ "$name" = fusion-demo ]; then port=5051 dir=demo ident=fusion-demo; fi
    data=/var/lib/fusion/$dir
    test -z "$(ls -A "$data")"
    set -C
    sed "s/fusion-dev/$ident/" fusion-acars/docs/fusion/examples/airline.json > "$data/airline.json"
    cat > "config/$name.env" <<EOF
PAC_PROFILE=fusion
PAC_STAGING=1
PAC_PUBLIC=0
PAC_HOST=127.0.0.1
PAC_PORT=$port
PAC_DATA_DIR=$data
FUSION_IDENTIFIER=$ident
PYTHONDONTWRITEBYTECODE=1
EOF
    cat > "$units/$name.socket" <<EOF
[Socket]
ListenStream=127.0.0.1:$port
EOF
    cat > "$units/$name.service" <<EOF
[Unit]
Description=Fusion staging ($name)
Requires=$name.socket
After=$name.socket

[Service]
WorkingDirectory=/opt/fusion/fusion-acars
EnvironmentFile=/opt/fusion/config/$name.env
ExecStart=/opt/fusion/venv/bin/python -u /opt/fusion/serve.py
NoNewPrivileges=yes
RestrictAddressFamilies=AF_UNIX
UMask=0077
Restart=on-failure
RestartSec=4

[Install]
WantedBy=default.target
EOF
done
systemctl --user daemon-reload
