# Independent local installation

This procedure starts a synthetic development airline on loopback. It does
not upgrade PAC into Fusion, install the desktop client or start a live
service. Keep the browser and server in a network-isolated environment with
loopback enabled. On this Linux host, the Phase 0 `offline` wrapper can run
an entire test shell in a private network namespace.

## Prepare the environment

Use an independent CPython 3.11 virtual environment and the checked-out
requirements. Provision dependencies before enforcing offline operation, or
use a trusted local wheel cache. The browser harness requires Playwright and
its matching Chromium. Node is needed for frontend syntax checks.

```bash
cd /root/development/projects/fusion-acars
umask 077
runtime=/root/development/runtime/fusion-acars
mkdir -p "$runtime"
python3.11 -m venv "$runtime/venv"
"$runtime/venv/bin/python" -m pip install -r requirements.txt pytest playwright
"$runtime/venv/bin/python" -m playwright install chromium
```

For the already provisioned test host, use this alternative from the checkout.
It supplies the isolated interpreter and browser. Run the server and any local
client in that same namespace. A browser in the host namespace cannot reach it.

```bash
/root/development/runtime/fusion-acars/phase0/offline bash
```

## Establish the operator once

In the isolated shell, use `python` from the provisioned environment. If using
the new venv above, activate it first. Start with a new directory. Save its
printed path for subsequent sessions. Never point at a live data directory,
the checkout's `data/`, or a copy of PAC credentials.

```bash
cd /root/development/projects/fusion-acars
umask 077
export PAC_PROFILE=fusion PAC_STAGING=1 PAC_PUBLIC=0 PAC_HOST=127.0.0.1 PAC_PORT=5050
export PAC_DATA_DIR="$(mktemp -d /root/development/runtime/fusion-acars/operator.XXXXXXXX)"
printf '%s\n' "$PAC_DATA_DIR"
cp docs/fusion/examples/airline.json "$PAC_DATA_DIR/airline.json"
```

Review the [configuration](AIRLINE_CONFIGURATION.md) before the first import
of `app`. The example sets zero opening cash. An alternative whole amount and
currency must be chosen **before** binding. The profile must stay paired with
its database. Keep every runtime file and backup private.

```bash
python -m flask --app app init-admin
python app.py
```

The trusted local operator supplies a pilot ID, display name and a unique
password twice at hidden prompts. ID is 3–20 characters, starts with a letter
and permits letters, digits, underscore and hyphen. It is normalized to upper
case. Names are 1–80 printable characters. Use 12–256 characters for the
password. Do not provide passwords as arguments, environment values or
committed examples.

The first import creates tables and binds the operator. A successful command
atomically records provisioning, writes the Werkzeug password hash and assigns
staff and CEO authority. An invalid or interrupted attempt before commit can
be retried. Concurrent or repeated attempts cannot create a second first admin.
Starting the web server first leaves a setup notice. Stop it and run the same
local command. The legacy web founder endpoint returns 403 under Fusion.

Visit `http://127.0.0.1:5050/` from the same isolated network. Sign in with the
chosen ID. Verify the dashboard, Staff → Company → CEO desk, Fleet & maintenance,
Finance and Communications Center. Check `/up` for web and database liveness.
`/healthz` includes service checks which may expect intentionally absent workers.
Stop the foreground server with Ctrl+C. Do not start bots, deployment scripts,
timers, simulators or external aviation clients.

## Reopen, upgrade and recover

- Reuse the **same absolute** `PAC_DATA_DIR`, `PAC_PROFILE=fusion` and local
  environment. Start `python app.py`. Do not rerun `mktemp`, recopy the
  example, change opening terms or bootstrap again. Confirm the same ID,
  balances and assets. A forgotten password requires authorized account
  recovery or restoration of a known-good backup. Do not clear the marker.
- For a legacy installation, leave `airline.json` absent and retain the original
  data path. Optional `PAC_PROFILE=pac` makes the intended path explicit.
  The old seed and web founder flow remain. A blank directory with no explicit
  profile still starts PAC. Setting only `PAC_DATA_DIR` does not select Fusion.
- Before a real upgrade, stop writers, secure a consistent backup of the entire
  directory including SQLite sidecars, config, uploads and signing secrets,
  record the code revision, and rehearse on a sanitized isolated copy. Verify
  `PRAGMA integrity_check`, flight records, role membership, aircraft IDs and
  ledger totals. If validation fails, stop and restore the matching directory
  and code version together. Keep the failed copy for investigation. Never
  open a Fusion logbook with older PAC-only code, which lacks profile guards.
  No real installation upgrade or production restore was performed.

## Verify without installed data

Run tests only in disposable exports. Some inherited tests modify their source
tree even with `PAC_DATA_DIR`. The commands below assume the provisioned offline
host and a committed checkout. Use separate exports for each group.

```bash
cd /root/development/projects/fusion-acars
offline=/root/development/runtime/fusion-acars/phase0/offline
work="$(mktemp -d /root/development/runtime/fusion-acars/verify.XXXXXXXX)"
for group in core browser fusion; do
  mkdir "$work/$group"
  git archive HEAD | tar -x -C "$work/$group"
done
(cd "$work/core" && "$offline" python tools/run_tests.py --no-ui -j 6)
(cd "$work/browser" && "$offline" python tools/run_tests.py acars_app acars_window training_board directional_board automated_operations_browser network_dashboard_browser staff_hoppie_browser)
(cd "$work/fusion" && "$offline" python tools/check_fusion.py --output "$work/screens")
```

The focused runner selection is `python tools/run_tests.py first_start fusion_initialization`.
The browser check uses a temporary installation, a synthetic administrator
and an ephemeral password, and rejects nonlocal requests. It keeps only
screenshots when requested. See [results and known failures](PHASE_1_IMPLEMENTATION.md)
before interpreting any run.
