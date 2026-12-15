# Internal staging deployment

This procedure deploys only Fusion Phase 2 at
`7935bbd07306e687ab43fc11add332cbfe6ffaa8`. Use the tools from the reviewed
deployment branch separately from the detached application tree. Keep host
names, addresses, SSH identities, Nginx configuration and backup paths with
timestamps in the private operator record. No public service is authorized.

## Verified platform and design

The LXC runs Debian 13.8 with two visible CPUs, 2 GiB memory and about 14 GiB
free on a 16 GiB volume at installation. The pre-existing `fusion` user owns
`/opt/fusion` and `/var/lib/fusion` without unattended sudo. OpenSSH,
CA certificates, Git, curl, rsync, SQLite, tzdata and Python venv support
were present. Python 3.13.5 with SQLite 3.46.1 passed JSON, time zone and
application checks. No system interpreter changes. The private venv includes
Flask 3.1.3, Waitress 3.0.2 and Pillow 13.0.0. The repository also requires
discord.py on Linux. Do not start a bot. Browser tooling stays on the developer host.

User systemd units in `~/.config/systemd/user` and mode 0700 configuration
under `/opt/fusion/config` avoid root-owned deployment directories. Use the
journal. Root must run `loginctl enable-linger fusion` for logout and boot
persistence. Verify `loginctl show-user fusion -p Linger` returns yes.
Without linger, maintain an SSH session while testing. Do not infer reboot
success from enabled units.

## First installation

Verify the saved SSH host key, DNS from a client and the guest address before
copying anything. As fusion, with empty private directories prepared by the
owner, run the following. The commands describe provisioning once only.

```bash
umask 077
cd /opt/fusion
git clone --no-checkout https://github.com/fusion-airways/fusion-acars.git
git -C fusion-acars checkout --detach 7935bbd07306e687ab43fc11add332cbfe6ffaa8
python3 -m venv venv
venv/bin/python -m pip install -r fusion-acars/requirements.txt
venv/bin/python -m pip check
venv/bin/python -m pip freeze > requirements.installed
```

Transfer the four files in [tools/fusion_stage](../../tools/fusion_stage)
to `/opt/fusion` over verified SSH. Review them. Obtain explicit approval for
the two immutable identifiers and USD zero opening balance **before** setup
or import. Run `bash setup-user.sh`. It checks the origin, exact commit and
clean tree, writes only new configuration and generates paired service and
socket units. If interrupted inspect partial files manually. Never delete a
marker or reinitialize an existing runtime.

Instance | Identifier and cookie | Runtime | Listener
---|---|---|---
fusion | fusion-staging / fusion-staging_session | /var/lib/fusion/data | 127.0.0.1:5050
fusion-demo | fusion-demo / fusion-demo_session | /var/lib/fusion/demo | 127.0.0.1:5051

Both independent env files enable `PAC_PROFILE=fusion` and `PAC_STAGING=1`,
set `PAC_PUBLIC=0`, and select the corresponding PAC_DATA_DIR, PAC_HOST and
PAC_PORT. Each uses the repository airline example with only the identifier
changed. DEV is temporary. ICAO, IATA and callsign stay empty. Both secrets
are generated in their respective runtime. Use different owner accounts.

```bash
systemctl --user enable --now fusion.service
# Optional, separately authorized demo
systemctl --user enable --now fusion-demo.service
```

The application forces loopback in Fusion mode. With public mode off the
normal script selects Flask's development server. A bare WSGI import omits
recovery. The external `serve.py` checks its listener and socket restrictions,
imports the configured application, opens the database for migration, runs
the native startup snapshot, logbook repair, booking migration, backpay
reconciliation and flight restoration, then serves Waitress. Compare with
`app.py` on every upgrade. One process per database. No separate workers.

Systemd binds the loopback TCP socket. Waitress inherits it. The service can
create only Unix sockets and checks that IPv4 and IPv6 creation fail before
application import. This restricts outbound application traffic including
aviation feeds. It does not isolate the host, CLI, local IPC or user navigation.
Keep credentials absent and integrations disabled. Independent mode skips
OFP, Hoppie and Bridge watchers. Fusion CSP limits page resources to local
content. Review deeper legacy links and browser network activity separately.

## Owner provisioning

In an interactive terminal logged in as fusion, run each applicable command.
The helper stops the corresponding socket and writer, loads its private env,
uses the venv from the checkout, then restarts on exit. The first two invoke
`python -m flask --app app init-admin`. Choose different IDs and unique
passwords of at least 12 characters at the hidden prompts.

```bash
bash /opt/fusion/manage.sh fusion
bash /opt/fusion/manage.sh fusion-demo
bash /opt/fusion/manage.sh fusion-demo seed
```

For seed enter the demo pilot ID. The helper invokes `init-round-trip` for
tomorrow in Washington. Repeat on the same service date is safe. Preserve
existing dated records if the window passes. Use a separately approved
future schedule for later tests. Never run demo setup in the clean store.

## Browser access

Use SSH from an authorized workstation with verified host identity. Substitute
the private target. Keep this session open and use distinct browser profiles.

```bash
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15050:127.0.0.1:5050 -L 127.0.0.1:15051:127.0.0.1:5051 fusion@HOST
```

Use `http://127.0.0.1:15050` and `http://127.0.0.1:15051`. Cookies are
host-scoped across ports. The different cookie names prevent collisions.
For credentialed access keep using the tunnel. Cookies are HttpOnly and
SameSite Lax but lack Secure with public mode off.

The owner-managed temporary HTTP proxy should bind only the approved private
IPv4 interface, validate Host, restrict client addresses, deny other clients
and forward only to 5050. Avoid wildcard default sites. Preserve Host, set
real client and scheme headers at the proxy, allow the application's 2048 MiB
request ceiling and 300-second reads, disable response buffering and avoid
logging URL tokens. No application subpath. Keep demo tunnel-only. Check
`nginx -t`, actual listeners and allowed and denied clients. HTTP has no
transport privacy. Revisit trusted TLS and cookie policy before broader use.

See [operations and verification](STAGING_OPERATIONS.md).
