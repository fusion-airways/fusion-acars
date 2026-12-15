# Phase 2 implementation and verification

**Owner review · 15 December 2026.** Fusion now supports a staff-published
passenger timetable, a real human booking and two recorded legs on the same
persistent aircraft. Proof uses synthetic sessions and recorder exports.
Commercial dispatch, live simulator acceptance and deployment remain open.

- [Aircraft, sources and assumptions](FLEET_MANAGEMENT.md)
- [Staff scheduling and pilot workflow](SCHEDULED_SERVICES.md)
- [Reproduction and test data](DEMONSTRATION_SCENARIO.md)
- [Comparative dispositions](FEATURE_COMPARISON.md)

## Provenance

The Fusion checkout was clean. Fetched both remotes and verified
[Phase 1 PR 2](https://github.com/fusion-airways/fusion-acars/pull/2) merged.
Its head `008740f9435c5df64d84ec5e0ffa4a7e6a20ef05` and accepted
`origin/main` merge `0101d0c6875a79e35311af34556b76599f0800dc` had identical
trees. The branch `feature/fusion-phase-2-flight-operations` starts at that
merge and targets Fusion main. PAC upstream main was observed at
`32971d592e68dd0292154ba0f96826b998ee654d`. No upstream integration.

## Design and data

The Python/Flask application registers `scheduled.py` for the independent
profile only. It uses the existing airport catalog, great-circle utility,
authorization, staff tabs, JavaScript bundle, SQLite writer, maintenance,
ACARS and PIREPs. The variant adds a separate passenger reference, leaving
the freighter data intact. See the [Boeing source and provisional
values](FLEET_MANAGEMENT.md#reference-and-assumptions). The reference catalog
can exist on an empty installation without seeding operational rows.

Storage | Change and reason
---|---
`passenger_variants` | Activation and optional JSON simulator association keyed to the catalog. No second performance catalog.
`subfleets` | Unique group, name, active flag, variant and notes. One compatible group per member.
`airframes` | Nullable `subfleet`, existing fleet-market ownership and lease columns through the shared migration, existing unique `asset_id`. Existing aircraft stay unassigned.
`scheduled_services` | Service ID, revision and validated definition including local dates, zones, offsets and ISO weekdays.
`departures` | UUID and unique service/date, original definition and revision, UTC timestamps, delay, terminal status, final asset, tail, pilot and unique PIREP.
`departure_events` | Timestamped publication, reservation, start, release, delay, cancellation and filing actions. Indexed by departure. Original aborted recordings use the ACARS abort log.
`bookings` | Existing JSON document gains departure key, service snapshot, asset ID and release. A partial unique SQLite JSON index enforces one booking per departure. No second reservation table.
`pireps` | Existing detail stores the departure and schedule. The linked report cannot be deleted through the logbook. General registration display follows the inherited rename policy.

Only a staff request publishes, up to 28 origin dates. Service edits protect
published snapshots. The pilot board is advisory. The authoritative checks
run inside the existing claim transaction and again at ACARS start. A
live claim excludes the whole aircraft. The delayed intervals of filed legs
also prevent overlap. Filing records the PIREP, applies existing movement,
defects, hours, cycles and pilot position, closes the leg and removes the
booking together. Scheduled filing skips cargo economics, customer income,
company settlement and pilot pay including backpay. Manual reports cannot
close a held sector. Fusion omits badges tied to unseeded PAC tours.

The [pinned comparison](REFERENCE_PLATFORMS.md) informed the design.
phpVMS 7.0.13 influenced the service, aircraft and subfleet distinctions.
DisposableBasic informed the fleet and availability presentation and addon
metadata. DisposableTheme informed searchable compact results and explicit
tail selection. DisposableSpecial provided a comparison for hours, cycles
and maintenance restrictions. Existing airport data serves the lookup role
assessed in DisposableAirports. No PHP source, modules or third-party
operational records were imported.

[Upstream issue 173](https://github.com/joemcf09/pac-acars/issues/173)
remains a proposal. Stable departure and asset identities, a single claim
authority and replay-safe movement preserve a boundary for future human
priority and separate system records. No automated pilot, dispatch worker,
real-time system progression, internal automated ACARS or ACMI work was added.

## Migration and owner acceptance

1. Use a separate checkout and environment per [installation guide](INSTALLATION.md).
   Provide Python zoneinfo with IANA data and SQLite JSON functions. No new
   package or airline setting is required on the tested Linux host. Keep
   `PAC_PROFILE=fusion`, `PAC_STAGING=1`, `PAC_PUBLIC=0`, a private
   `PAC_DATA_DIR`, the same installation marker and a loopback bind. Disable
   integrations and enforce egress isolation. Review the example name,
   DEV prefix, contact and blank designators before any operational use.
2. For an authorized future upgrade stop writers, back up the complete
   private runtime and verify a consistent SQLite backup. Test a **copy**
   first. Resolve any custom B738P catalog collision before startup.
   `prepare_database` runs the additive migration in its existing immediate
   transaction on first database open. Start one process, check `/up`,
   inspect `PRAGMA integrity_check` and verify counts and unchanged IDs across
   a restart. No manual SQL data load or repeated administrator setup.
   Roll back by restoring the paired runtime backup and previous code offline.
3. Keep a clean test and an explicitly initialized demo in distinct directories.
   Recheck staff and ordinary pilot rights, empty installation, publication,
   cancellation, two-client races, grounding after reservation, abort and
   restart. Reconcile the two PIREPs, final station, utilization and zero
   postings. Review both DST transitions and the date-line policy.
4. Before flight acceptance, verify the exact client, simulator build, flight
   model, plugins, profile weights, release display, live reconnect, diversion
   and inspection paths with synthetic accounts. Keep telemetry private.
   Do not make external ACARS transmissions. No staging container or running
   Phase 1 instance was accessed or changed.

## Offline evidence

The isolated project environment used CPython 3.11.18, SQLite 3.55.0,
Flask 3.1.3, pytest 9.2.0 and Playwright 1.66.0 with Chromium. Network
namespaces exposed only loopback. The two supported legacy groups ran in
separate disposable source copies using the [CI commands](INSTALLATION.md).
Host logs under `/root/development/runtime/fusion-acars/phase2/logs/` and the
local gallery at `/root/development/exports/fusion-acars/phase2/index.html`
stay outside Git. Recreate the gallery images with `tools/check_schedule.py`.

Exercise | Observed result
---|---
Before edits | 5/5 files passed on accepted main. First start, Fusion initialization, booking concurrency, permissions and system-flight schema.
Migration | Populated a temporary installation using Phase 1 code. Two new-process starts preserved every old field on one pilot, role, aircraft, PIREP and booking, plus the empty ledger. Integrity OK twice. No scheduled rows. `upgrade2`.
Backend | 150/150 supported files passed with six workers and no skips. After follow-up changes to migration, validation and live telemetry, 10/10 relevant files passed again, including first start, legacy preservation and the expanded scheduled tests. `core` and `regression`.
Scheduled | 9/9 cases passed. Includes a signed DEV201/202 KIAD–KORD–KIAD trip, 105 + 95 airborne minutes, two cycles, two PIREPs, same asset, Available at KIAD, zero ledger and wallet entries after restart. `target2`.
Conflicts | Same sector with two tails and same tail with two sectors each produced one HTTP 200 and one 409, one hold and one reservation event. Replays, stale cancellation, an interrupted writer, delayed overlap, maintenance holds, abort, active restart, registration and group changes passed.
Dates and access | Consecutive days, overnight zones, gap and fold rejection, 23-hour DST interval, revision and duplicate protection passed. Unauthenticated board denied, staff writes denied to ordinary pilots.
Fusion Chromium | 17 empty views and 11 scheduled captures, including a revised service, zero duplicate publications, reservation, signature, release, delay and cancellation history. No page exceptions, HTTP errors, nonlocal requests or flagged identity matches on final checks. Initial new test locators assumed row order or matched multiple labels. Corrected selectors target the service and exact status. `empty2` and `finalbrowser`.
Frontend | 19 joined script pieces and executable inline scripts for index, dispatch and desktop passed Node syntax checks. JSON-LD parsed as JSON.

## Browser regression and outstanding findings

The full supported browser group ran serially. **6/7 passed on first run**.
ACARS app and window, automated operations, directional board, staff Hoppie
and training board passed. Network dashboard failed its initial Home
`aria-current` expectation before opening the dashboard. An unchanged
isolated rerun in a fresh export passed 1/1. See `ui` and `repeat`. This
test also showed intermittent behavior in the baseline. The cause is
unresolved. No existing test or timeout was relaxed.

Reviewed the [inherited findings](PHASE_1_IMPLEMENTATION.md#remaining-failures-and-release-blockers).
The old smoke harness omits release signing and expects generated partner
requests. The frontend checker treats JSON-LD as JavaScript. The staging
mock reported readiness, SQLite backup locking and rollback failures.
These separate harnesses were not rerun or fixed in this phase. Existing
operator placeholders, inherited client and cargo wording, third-party
asset review and external integration configuration remain release gates.
A successful isolated trip gives no production or simulator clearance.

Review the selected 28-day horizon, conservative one-hold policy, early
simulation, explicit replacement service and the small unpaginated board.
The example lacks a validated addon and passenger payload. Pilot pay and
commercial settlement remain deferred. Before a separately authorized
Phase 3, agree on a versioned cabin layout, independent customer reservations,
seat limits and a single fare, mass and baggage assumptions, release
revision and cancellation tests, and an addon validation matrix. Keep
automation and MEL outside that decision.
