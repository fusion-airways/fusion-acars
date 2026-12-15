# Internal Fusion operations

Use the `fusion` account and the [staging deployment](STAGING_DEPLOYMENT.md).
The system manager owns Nginx. The user manager owns the application.

## Controls and monitoring

```bash
systemctl --user status fusion fusion-demo
systemctl --user start fusion
systemctl --user restart fusion
systemctl --user stop fusion.socket fusion.service
systemctl --user start fusion-demo
systemctl --user restart fusion-demo
systemctl --user stop fusion-demo.socket fusion-demo.service
journalctl --user -u fusion -n 80 --no-pager
journalctl --user -u fusion-demo -n 80 --no-pager
loginctl show-user fusion -p Linger
ss -lnt
df -h /var/lib/fusion
git -C /opt/fusion/fusion-acars rev-parse HEAD
git -C /opt/fusion/fusion-acars status --short
curl --max-time 45 -i http://127.0.0.1:5050/up
curl --max-time 45 -i http://127.0.0.1:5050/healthz
curl --max-time 45 -i http://127.0.0.1:5051/up
curl --max-time 45 -i http://127.0.0.1:5051/healthz
```

Run controls individually. Stop both socket and service for maintenance.
Otherwise a new request can restart the writer. Disable the optional service
with `systemctl --user disable fusion-demo.service` after stopping both.
Allow startup time and check HTTP rather than sleeping for a fixed interval.
`/up` requires the web process and a readable pilots table. Investigate any
failed response. `/healthz` additionally checks workers, mission boards, bot
and backup freshness. An independent empty operator returned 503 for the
intentionally absent mission worker and mission boards. Investigate other
warnings individually. Do not suppress them or start PAC workers.

## Backup and restore drill

The operator should run `bash /opt/fusion/snapshot.sh` in a quiet daily
window and immediately before a change. This pauses both applications.
No automatic schedule or deletion is installed. Retain at least 14 daily
sets plus each pre-deployment set and its matching release until the owner
authorizes pruning. Check available space before each run. Protect private
archives off-host under a separately approved storage policy.

The script checks repository cleanliness, records the commit and dependency
versions, saves deployment files, stops both writers, checks top-level
SQLite databases, copies complete runtime directories including sidecars,
secrets, settings and uploads, checks the copies and writes a completion
marker. The exit trap starts previously active writers. Confirm both health
checks afterwards. Keep all other maintenance, CLI activity and deployments
out of this window. A failed or incomplete set is unsuitable for restore.
Native startup snapshots under each runtime are partial and rotate after
14 entries. They do not replace full snapshots.

To rehearse a restoration, use a completed backup and a new private location.

```bash
set -eu
umask 077
snapshot=/var/lib/fusion/backups/REPLACE_WITH_COMPLETED_SET
test -f "$snapshot/complete"
exercise=$(mktemp -d /opt/fusion/restore.XXXXXXXX)
for dir in data demo; do
  cp -a "$snapshot/$dir" "$exercise/"
  diff -qr "$snapshot/$dir" "$exercise/$dir"
  for db in "$exercise/$dir"/*.db "$exercise/$dir"/*.sqlite3; do
    if test -f "$db"; then test "$(sqlite3 -readonly "$db" 'pragma integrity_check')" = ok; fi
  done
done
```

Keep the exercise private. Use matching code, copied env files pointing only
to the copies, unique unit names and unused loopback ports. Update socket
dependencies and EnvironmentFile paths together. Verify the unit definitions
before starting. Compare installation ID, account counts, assets, recorded
legs, reservations, ledger and cookie identity before and after restart.
Stop the exercise units and their sockets after testing. Never expose an
operator backup to browser tests that expect synthetic users.

## Manual upgrade

1. Obtain the owner's full replacement SHA. Record current SHA, status,
   repository origin and active services. Stop on local changes or wrong
   origin. Fetch Fusion origin only, verify the approved object with
   `git cat-file -t "$approved"` and confirm its provenance in Fusion.
2. Schedule downtime. Stop both services and sockets. Run the snapshot
   helper with both stopped so they remain stopped. Verify completion,
   integrity and commit. Preserve the old interpreter environment and
   matching checkout, wrapper, config and units.
3. Rehearse the migration in new copies using the candidate code and a
   separate virtual environment. Compare startup recovery to the new
   entry point. Check SQLite, settings, secrets, user access, bookings,
   locations and HTTP readiness across two starts. Investigate any change.
4. With writers still stopped, check out only the approved detached SHA.
   Stage dependency changes in an independent venv, keep the prior venv
   at its original path for rollback or restore it there before reuse.
   Run `pip check` through the selected environment. Review any wrapper
   changes independently. Reload changed unit definitions.
5. Start only the previously active instances. Verify process, listener,
   database, logs, browser and persistent state. Record the timestamp,
   deployed SHA, backup, package versions and results in private operations
   records. No automatic deployment from branches or pull requests.

## Rollback

Stop both sockets and writers. Preserve failed runtime directories under
new restricted names, including sidecars and logs. Record failed SHA and
dependencies. Restore the previous detached commit, matching environment,
configuration, wrapper and units. Copy the corresponding complete backup
into vacant original runtime paths. Verify ownership, permissions, all
SQLite integrity checks and marker identities before startup. Reload units,
start the previous services and validate HTTP, browser login, counts, assets
and reservation history. Reconcile any intervening writes with the owner
before reopening. Never reverse a migration with Git alone.

## Verification scope

In a separate restoration exercise on the LXC, temporary synthetic staff
accounts were created with the CLI and a second bootstrap was rejected.
Chromium on the development host exercised 17 clean views and 11 scheduled
screens through SSH forwarding. It recorded no off-origin requests, HTTP
failures or page errors in these flows. The demo initialized twice without
duplicate rows. TEST-738 started at KIAD in LAB. The browser reserved, signed,
released, delayed and cancelled the outbound. One pilot in each copy and
six demo events survived restart. Both ledgers remained empty.

Additional isolated Phase 2 fixtures on the installed Python verified
maintenance blocking, movement, preserved history, started-flight recovery
and exclusive aircraft and departure claims. The two main services recovered
after forced process interruption. A service restart is distinct from a
container reboot. No reboot, live simulator, production traffic or external
ACARS acceptance was performed.

Retain the [Phase 1](PHASE_1_IMPLEMENTATION.md) and
[Phase 2](PHASE_2_IMPLEMENTATION.md) findings. Old smoke assumptions,
JSON-LD checking, mock deployment readiness and rollback, intermittent
dashboard timing, residual branding, asset permissions, integrations and
operator-specific simulator validation still need separate resolution.
