# Phase 1 implementation and verification

**14 December 2026 · Independent local initialization · Owner review**

A new Fusion profile can reach the administrator dashboard with no assigned
aircraft, bases, flights or financial activity. The inherited operator path
remains available for compatibility. This is an offline development milestone.
Production readiness, live simulator acceptance and passenger delivery are
outside this result.

[Installation](INSTALLATION.md) · [Profile fields](AIRLINE_CONFIGURATION.md) ·
[Example](examples/airline.json) · [Roadmap](DEVELOPMENT_ROADMAP.md) ·
[Reference sources](REFERENCE_PLATFORMS.md) · [Matrix](FEATURE_COMPARISON.md) ·
[Passenger proposal](PASSENGER_OPERATIONS_CONCEPT.md)

## Baseline and change boundaries

Before work the checkout was clean. Verified Fusion origin and read-only PAC
upstream, fetched both and compared main refs with
`32971d592e68dd0292154ba0f96826b998ee654d`. No divergence required integration.
The Phase 0 record was published from `feature/fusion-phase-0-baseline` in
[draft #1](https://github.com/fusion-airways/fusion-acars/pull/1).
`feature/fusion-phase-1-initialization` starts at the accepted Phase 0 commit
`28c5748153711661516048f39be99aa9446b3ab0`. Comparing Phase 1 against main also
shows the original assessment until that commit is integrated. Review the
increment with `git diff 28c5748...feature/fusion-phase-1-initialization`.
No writes to upstream or main, merge, release or production actions.

| Commit | Files and decisions |
|---|---|
| `263c9a1` | `app.py`, `va.py` and `tests/test_first_start.py`. Create the data directory before initialization and keep the legacy name lookup inside the original migration process. |
| `210e4e2` | `airline.py`, example JSON, `app.py`, `va.py`, `auth.py`, `company.py` and `ceo.py`. Select resources before seeding, bind the operator, protect credentials and use the existing staff and role checks. `site_mode.py`, `mission_worker.py`, `bridge.py`, `weather.py`, `online.py`, `unicom_atc.py` and `relief.py` contain integration safeguards. |
| `dff7818` | `static/index.html`, `static/network.html`, `static/track.html` and existing `static/app/` modules 01, 02, 05, 07–13 including 09a, and 15. Operator-specific HTML blocks, account flow, empty states and financial labels. No change to the JS build system. |
| `2754290` | `tests/test_fusion_initialization.py` and `tools/check_fusion.py`. Independent subprocesses, mock outbound socket connections, browser checks and optional screenshots. |
| `d475bd6` | `ceo.py`, `hotels.py`, cards and company JS, and both Fusion checks. Remove implied Cincinnati facilities and residual company labels in the reviewed views. |
| `3ffeceb` | Comparison of 81 capabilities, pinned source and licensing record, passenger concept. No reference code or dependencies. |
| `2fcb0dc` | Local installation guide, configuration reference and evidence for core Discord notifications. |

## Initialization and access

The existing Flask process owns one operator and one data path. The public
JSON file keeps identity consistent across server and browser. One small
SQLite table, `airline_installation`, separates operational state from mutable
presentation. The migration checks it under `BEGIN IMMEDIATE` before any
legacy seeding. An unmarked populated logbook cannot be claimed by the Fusion
profile. A marked logbook cannot revert to PAC when the file disappears.
A brand change leaves the ledger and original opening terms intact.

| Class | Fusion behavior |
|---|---|
| Reference | Keep the local airport and geography catalog, runway information, 13 inherited aircraft types, weight and performance fields, maintenance codes and reusable schema. Strip registration lists, shared SimBrief airframe IDs, operator descriptions and fleet imagery from the served type catalog. |
| Operational | No founder, staff, owned or leased tail, schedule, PAC partner, tour, rotation, hub, dispatch station, crew headquarters, offer, event, news, stock, flight, booking, agreement or ledger posting is seeded. A reference airport does not make a station. |
| Administrator | A trusted operator supplies ID, name and confirmed hidden password to Flask CLI. A conditional update, pilot insert and CEO role assignment commit together. No web setup claim. Session and authorization remain in `auth` and `company`. No automatic founder fallback for background work. |
| Compatibility | The PAC path still handles its founder, implicit seed list and existing database upgrades. No reset, data conversion or passenger schema. Use separate directories. |

**Reference limitations.** The fleet catalog is oriented toward freighters,
with cargo holds, main-deck volume and freight economics. It does not establish
passenger cabin capacity, bag volumes, a validated passenger dry operating
weight, balance stations or compatible passenger simulator addons. Validate
one variant before adding a real tail. Existing CSV, route and guide content
is not evidence of an approved Fusion network.

**SQLite delay.** The legacy migration held a writer transaction while asking
for a fully computed founder profile. The career query reentered `app.db`
before the first connection had published migration readiness. A second
`BEGIN IMMEDIATE` waited on the first. Read the local profile name or default
directly instead. A traced cold-start test sees one initial writer and the
expected founder. This fix is limited to recursive startup. It does not
guarantee readiness within a service harness sleep or eliminate independent
writer contention.

## Money, services and operator identity

The PAC staff fleet read calls `va.airframes` and `enforce_overdue`. The
periodic block processes market and lease obligations, CEO and growth activity,
insurance, hotel stays, hub costs, payroll, reports, engagement and cargo
programs. Insurance checks the billing month, reconciles settlements and posts
a premium on the first eligible visit. The [baseline](PHASE_0_ASSESSMENT.md)
observed **103,540** debited for the seeded fleet. This is intentional periodic
billing reached through a read. Seed ownership, cash and commercial activity
were unsuitable assumptions for a new operator.

The independent profile skips that commercial block and the separate crew-rest
billing read. AOG, overdue item and heavy-check handling remain. Opening capital
is a starting term in finance and CEO calculations, including zero. No invented
deposit or recurring bill. Explicit staff actions such as opening a hub can
still spend money under inherited rules. Review those rules before exercising
them. No automatic activation on buying an aircraft.

The server uses loopback, no PAC preconnects or rating images, a same-origin
browser policy and locally supplied branding. Startup skips Hoppie, OFP and
Bridge watchers. The independent flag enforces staging send guards even when
`PAC_STAGING=0`. Hoppie has no configured stations, SimBrief generation and
retrieval are disabled, mail, webhook, bot and SayIntentions are inactive.
Network feeds, GDACS, weather and remote photo operations are isolated.
The mission worker declines generation. No standalone Discord process, remote
airline, third-party service or aviation network participated. Keep the
independent network boundary for all inherited pages and tools. The same-origin
policy constrains resource loading. It cannot prevent a user from following
a legacy outbound link or launching a separate desktop program.

## Verification evidence

Tests used the project-private Phase 0 CPython 3.11.18 environment, isolated
runtime folders, synthetic identities and separate source copies for the
inherited suites. The network namespace exposed loopback only. No hardware,
simulator, online flight network or real credentials. Host-only logs are in
`/root/development/runtime/fusion-acars/phase1/logs/`. They are excluded from
Git. See [reproduction instructions](INSTALLATION.md).

| Exercise | Initial observation | Retest or outcome |
|---|---|---|
| Before edits | Accepted baseline 147/147 backend. Browser 3/7 on first pass, 4/4 failed cases passed separately. | Rechecked permissions, company, system flight schema and booking concurrency at the accepted commit, 4/4. |
| Startup | Real `python app.py` with Fusion file and empty directory. `/up` returned OK at about 5.28 seconds in this run. | CLI provisioned one administrator. The worker declined generation. Restart returned OK at about 2.01 seconds. Both integrity checks returned OK. `start.log`. Timings are observations under load. |
| Database | 6,294 reference airports and 13 types. Only one installation row before setup. | One installation, one pilot and one role after restart. No other nonempty application tables. Zero postings after repeated views. |
| Configuration and access | Checked missing file, invalid balance, public metadata, setup denial, password length and hash, role and login. | Ordinary pilot could access empty fleet but received 403 on staff overview and CEO APIs. Opening cash 0 USD and 9,876 CAD in separate fixtures. Changed installation identifier and altered opening terms rejected. Display name changes accepted. |
| Concurrency | Two separate CLI processes attempted setup on the same initialized empty logbook. | One succeeded and one refused. One staff CEO and no ledger rows. Alternative title and local asset references rendered. `race.log`. |
| Legacy upgrade | Created a populated database with actual Phase 0 source and synthetic data. | All columns matched after two Phase 1 starts across 34 airframes, one pilot with hash, one role, one PIREP and one ledger entry. `upgrade.log`. A separate test rejected a profile overlay and reopened PAC unchanged. |
| Backend | First regression export passed 148/148 including the startup writer test. Targeted Fusion tests passed 2/2. | Final export passed 149/149 test files with no skips, including both new files. See `core.log`, `target.log` and `full.log`. |
| Fusion browser | First run exposed two ratings requests with HTTP 500. No eligible airport for a checkride caused an empty minimum. | Returning no checkride when there is no suitable start fixed that path. A second run passed. Manual review found the legacy crew room and CEO letter. A stricter text check then caught an insurance label. Final run captured 17 screens without page errors, failed HTTP responses, nonlocal requests or the checked text matches. `acceptance.log`. |

### Inherited browser stability

The first Phase 1 browser export ran all seven CI scripts serially.
That export preceded the final crew-rest and wording adjustments. The
independent operator browser check ran again after those adjustments. The four
previously intermittent scripts were repeated in another disposable export.
These results document two samples for each intermittent script. Timing risk
remains. See `ui.log` and `repeat.log`.

Test | Phase 0 first | Phase 0 rerun | Phase 1 first | Phase 1 repeat
---|---|---|---|---
acars_app | Fail | Pass | Pass | Pass
acars_window | Pass | — | Pass | —
automated_operations_browser | Fail | Pass | Pass | Pass
directional_board | Pass | — | Pass | —
network_dashboard_browser | Fail | Pass | Pass | Pass
staff_hoppie_browser | Fail | Pass | Pass | Pass
training_board | Pass | — | Pass | —

### Empty views

The [browser harness](../../tools/check_fusion.py) checks sign-in, dashboard,
flight board, fleet reference, fleet manager, airframes, maintenance, staff,
hub management, finance, live map, Communications Center, cargo inventory,
stations, interline, cargo network and tracking. It checks HTTP errors and
page exceptions, blocks off-origin traffic and verifies an empty company ledger.
For the embedded pages it waits for the network totals or tracking heading.
The local gallery is `/root/development/exports/fusion-acars/phase1/index.html`.
The screenshots use synthetic data and are outside source control.

### Remaining failures and release blockers

- **Smoke** failed all three previously identified checks. Two observations
  of missing app flight tracking follow HTTP 409 starts and live posts. The
  inherited script omits the release signature step. No partner requests
  appeared on the web-only instance without the separate generator. Investigate
  completion after refused starts independently. `smoke.log` and `server.log`.
- **Frontend checker** still feeds JSON-LD to Node as JavaScript. The independent
  check parsed that block as JSON and passed the 18-piece joined bundle and
  executable inline scripts for index, dispatch and desktop. `check-frontend.log`
  and `final-syntax.log`. No inherited test was weakened.
- **Mock deployment** in a private namespace only. `tests/deploy/run.sh` reported
  18 pass and 1 fail on health after additive migration. `run_staging.sh`
  reported 11 pass and 3 fail on initial readiness, a locked SQLite backup
  during the real-venv exercise and downstream rollback with no new release.
  See `run.log` and `run_staging.log`. In a second run with no other tests running,
  `run.sh` passed 19/19. `run_staging.sh` again passed 11 and failed 3
  at the same points. See `run-serial.log` and `run_staging-serial.log`.
  The fixed initial sleeps are two seconds and one second respectively. Revisit startup readiness and backup
  sequencing separately. Other shell harnesses retain the Phase 0 results.
- **Operating limits** remain. No live transport, hosted deployment, finance
  activation, passenger configuration or simulator validation. The independent
  home and communications views focus on initial access. Historical PAC text,
  examples, USD assumptions and assets remain in deeper cargo workflows,
  training, templates, settings, desktop client, badges, printed dispatch,
  exports and tools. Existing crew, mission, charter, cargo network, shipment
  tracking, assignment, release and economic views need separate review for
  passenger use. Never point the stock desktop client at an external service
  for these tests. Review rights, production secrets, backups and recovery first.

## Owner acceptance

Use a fresh test directory to review names and numbering, currency, contact
and asset choices. Provision an administrator locally, sign in and inspect
the zero-state views, staff role and unchanged cash. Restart, verify access
and reject a second bootstrap. Keep production closed. Review the comparative
recommendations and select the permitted aircraft reference and station pair
before authorizing a separate human-operated Phase 2. No new passenger work
is authorized by this record.
