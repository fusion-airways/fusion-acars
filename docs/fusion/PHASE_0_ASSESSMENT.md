# Fusion Airways Phase 0 engineering assessment

**14 December 2026 · Local simulation development · Owner review**

> **Subsequent Phase 1 update.** The owner accepted baseline `28c5748`.
> The findings below are preserved as observed at that revision. See the
> [implementation record](PHASE_1_IMPLEMENTATION.md) for the optional independent
> profile, first-writer correction, new tests and remaining readiness issues.
> The later [reference assessment](REFERENCE_PLATFORMS.md) used isolated
> public snapshots under separate authorization.

The fork is synchronized and runs offline from a new database. **An empty
database still produces a PAC airline.** Specifying a different founder changes
the initial account but leaves the Cincinnati base, aircraft, route catalog,
operating rules and branding in place. The inherited software is useful for
development. It is unsuitable for independently operating Fusion as delivered.

The recommended first increment is a separate installation option that
requires explicit Fusion settings and seed data. Passenger features, automation,
production deployment and migration of real data remain out of scope.
Code references use the recorded baseline. Observations below distinguish
what ran offline from what source inspection suggests and what is proposed.

The two local CI groups passed 150 of 154 files on the first run. All four
browser failures passed on a separate rerun. Additional smoke, frontend and
deployment checks exposed issues outside those groups.

Jump to [installation results](#3-independent-installation-experiment),
[identity inventory](#5-identity-and-branding-inventory),
[conversion matrix](#6-cargo-to-passenger-conversion-matrix),
[risks](#7-engineering-risk-register) or [test results](#9-automated-test-evidence).

## 1. Repository evidence

| Item | Verified observation |
|---|---|
| Directory | `/root/development/projects/fusion-acars` was the working directory throughout. Initially empty with no repository, branch, HEAD, remotes or edits. It became the clone root. |
| Origin | `https://github.com/fusion-airways/fusion-acars.git`. Authenticated GitHub metadata identified organization `fusion-airways`, fork true, parent `joemcf09/pac-acars`. |
| Upstream | Added `https://github.com/joemcf09/pac-acars.git` as `upstream`, used for reads only. Both remotes have `main` as symbolic HEAD. |
| Local main, origin/main, upstream/main and branch point | `32971d592e68dd0292154ba0f96826b998ee654d` — Keep usable cargo volume on fleet API responses (#167). |
| Synchronization | Cloned Fusion, fetched origin and upstream, then `git merge --ff-only origin/main` on clean main was a no-op. `git rev-list --left-right --count origin/main...upstream/main` returned 0 and 0. Empty endpoint diff, no Fusion-specific modifications, unexpected divergence or prior local work. |
| Development | No existing Phase 0 branch found. Created `feature/fusion-phase-0-baseline` locally from that exact main. Only the four requested documentation paths belong to this change. No integration from PAC, remote writes or PRs. |

See [upstream intake and ownership](UPSTREAM_STRATEGY.md) for the recommended
review process. Branch tips are a point-in-time observation. The commit above
is the reproducible baseline even after the documentation commit.

## 2. Environment and reproduction

**Verified locally.** Debian 13, CPython 3.11.18, SQLite 3.55.0 as reported
by Python, Flask 3.1.3, Pillow 13.0.0, Waitress 3.0.2, discord.py 2.7.1,
pytest 9.2.0, Playwright 1.66.0, Chromium build 1259 and Node 20.19.2.
`pip check` found no broken dependencies. The host Python was 3.13.5. A
project-private 3.11 interpreter and virtual environment match the CI minor
version. Initial pip downloads stalled on IPv6. Using IPv4 for package
installation resolved this without changing project files. The matching
Chromium binaries were copied from the development host's Playwright cache.

`README.md` specifies Python 3.10+ on Windows. `requirements.txt` uses
minimum versions and platform markers. Flask and Pillow are shared, Windows
adds tzdata and SimConnect, non-Windows adds Waitress and discord.py. The
native pywebview window is optional. `.github/workflows/tests.yml` installs
pytest and adds Playwright and Chromium for the browser group on Ubuntu 3.11.
It targets PRs into main and manual dispatch. These results are local runs.
No Windows packaging, simulator connection or hosted Actions run was performed.

**Local layout.** `R=/root/development/runtime/fusion-acars/phase0` is private
to this installation. `venv/`, `requirements.freeze`, `browsers/`, `wheels/`,
`home/`, `tmp/`, `logs/`, `probe.py` and launchers are untracked and external
to Git. The logs are local evidence, not publication artifacts. Development
uses `dev/logbook.db`, synthetic `settings.json`, `profile.json` and
`site.json`, its own generated secrets and no production data. Its founder
is `TST01` with first setup still available. Demo is selected and automatic
ferry, cargo orders, bot, welcome mail and SayIntentions are disabled there.
Keep the app inside the isolated namespace. Generated PAC defaults in these
local fixtures must never be promoted as Fusion operational data.

`offline` creates a new Linux network namespace per invocation, brings up
only loopback, clears inherited environment variables and supplies private
home, temporary, browser and Python paths. The test environment has no
inherited credentials or external route. `dev-run` adds `PAC_STAGING=1`,
`PAC_PUBLIC=0` via the wrapper, `PAC_DATA_DIR`, loopback host, port 5050 and a
loopback `PAC_SITE`. A process outside that namespace cannot reach the server.
Run both ends of a check inside the same invocation. On this host, for example,

```sh
R=/root/development/runtime/fusion-acars/phase0
"$R/dev-run" python "$R/probe.py"
"$R/dev-run" bash -ec '
  python app.py &
  pid=$!
  trap "kill $pid" EXIT
  curl -fsS --retry 30 --retry-connrefused --retry-delay 1 http://127.0.0.1:5050/up
'
```

The probe without `auth` checks initial state without setting a password.
Reserve `probe.py auth` for a new disposable directory only. It adds test
accounts. For a new host create a fresh 3.11 venv outside Git, install
`python -m pip install -r requirements.txt pytest playwright` and provision
Chromium with `python -m playwright install --with-deps chromium`. Set up
equivalent loopback-only isolation before importing the application. The
host-specific helpers above require Linux network namespace permissions.
On other hosts, keep the same boundaries using a private test environment
with no external route. Do not run the test suite from the installed tree.

**Source inspection.** `start.bat` and `start_acars.bat` are Windows entry
points. The web process starts with `python app.py`. `app.index` serves
`static/index.html`, `app.app_js` uses `app_bundle.source` to concatenate
18 ordered scripts in `static/app/`. Additional scripts, local Leaflet and
MapLibre assets are shipped under `static/`. No npm manifest or bundler
installation is required. Node supports syntax checks. Windows build scripts
in `acars_client/build/` are separate. `tools/build_airports.py`,
`build_routes.py`, `add_return_routes.py`, benchmark, comparison and profiling
tools exist. Do not regenerate operator data or run update/deployment scripts
as installation steps.

| Configuration surface | Source and effect |
|---|---|
| Web | `app.py` module globals, `settings`, `public_settings`, `_secret_key` and main block use `PAC_DATA_DIR`, `PAC_HOST`, `PAC_PORT`, `PAC_PUBLIC`, `PAC_MAX_UPLOAD_MB`. `speedup.init` uses `PAC_SPEEDUP`. `liveries.py` reads `PAC_LIVERY_MAX_MB`. `PAC_PUBLIC` enables proxy handling, secure cookies and Waitress. |
| Isolation | `site_mode.staging` reads `PAC_STAGING`. It inhibits specific sends and Hoppie logon. Reads, third-party links and other workers still require network containment. CI tests exercise both modes, so the runner relies on network isolation without globally forcing staging. |
| Accounts and services | `app.simbrief_api_key` and `hoppie.logon` read `PAC_SIMBRIEF_API_KEY` and `PAC_HOPPIE_LOGON` or local secret files. `discord_bot.py` uses `PAC_URL` or `PAC_PORT`. Keep keys, mail, webhook, partner and bot configuration empty. |
| Desktop | `acars_client/client.py` uses `PAC_SITE`, `PAC_ACARS_PORT`, `PAC_SI_FLIGHT_JSON`, Windows profile directories, `config.json` and flight state. `edition._key` reads `PAC_ACARS_EDITION`. Window controls include `PAC_ACARS_BROWSER`, `PAC_ACARS_BROWSER_ARGS`, `PAC_ACARS_WINDOW_CMD`, `PAC_ACARS_FROZEN_S` and `PAC_ACARS_CLOSED_S`. |
| Background work | `app.py` main calls backup, repair, booking migration, backpay and state restore, then starts `ofp_watcher`, one `hoppie_watcher` per station and `bridge.watcher`. `mission_worker.main` is a separate locked, time-bounded generator. `discord_bot.py` runs separately. `va.enforce_overdue` also runs business updates during reads. |

## 3. Independent installation experiment

**Method.** An empty, pre-created `empty/` with no database, settings or
accounts was selected through `PAC_DATA_DIR` in staging mode. Imported
`app`, inspected SQLite before API traffic, used Flask's test client with
ephemeral passwords and a synthetic non-staff row, then reopened in a new
process. The actual web entry point ran separately in `smokedata/`. The
persistent development directory was initialized separately with synthetic
configuration and no database. No PAC database, account or operational export
was loaded. The built-in seed rows below are created by the software itself.

| Stage | Observed outcome and relevant code |
|---|---|
| Startup | `app.py` constructs Flask at import, loads resources, injects context via `va.init` and registers blueprints. The `shop.init_db` block calls `db` before the main block creates directories. A separate import with a nonexistent runtime directory failed at `app.py:6143` and `db` line 397 with “unable to open database file” (`logs/absent.log`). Pre-create the runtime directory. `usage.init` and `problem_reports.register` also created `usage.db` and `problem_reports.sqlite3`. |
| Schema | `app.db` tracks file identity per process. `prepare_database` takes `BEGIN IMMEDIATE`, creates PIREPs and invokes additive migrations including `va.migrate`, `auth.migrate`, `system_flights.migrate` and `cargo_network.migrate`. 60 non-internal logbook tables at first import, 73 after API use and reopen. Both integrity checks returned ok, no foreign-key check rows. No duplicate defaults on reopen. This does not certify arbitrary historical upgrades. |
| Cold start | Separate Python trace in `cold/` showed `va.migrate → app.load_profile → va.career → app.db → prepare_database` reentering migration through a second connection. Its write waited about five seconds and raised “database is locked”. `load_profile` catches the exception, so outer setup succeeded. Avoid calling DB-backed career lookup while seeding under the writer lock in a reviewed fix. |
| Initial data | One active staff founder `PAC0001`, Joseph Pagani, Senior Captain, checkride waived, hub and location KCVG. Three events, three news rows, two Hoppie stations and two station policies. No bookings, PIREPs, jobs, live missions, system flights, cargo shipments or wallet entries. See `va.migrate` and `staff_hoppie.migrate`. |
| Catalog and fleet | `app.py` resource loaders read 6,294 airports, 1,078 routes, 15 missions, 13 fleet types and six partners from the checkout. `analysis.runways` can fall back to bundled runway data. `va.DEFAULT_AIRFRAMES` produced 34 airframes with 34 distinct asset IDs across 11 types and seven locations. A332F and B744F had no initial tails. Verify availability before scheduling either type. `hubs.CORE` supplies six hubs. The README's older totals are unsuitable as assertions. |
| Configuration | `app.settings` overlays `DEFAULT_SETTINGS`, `load_profile` reads `profile.json`, `va.site` overlays `DEFAULT_SITE` and `fleet_custom.json` changes fleet definitions. The synthetic installation produced `TST01` with the chosen name but retained KCVG, the same airframes, route count and PGI. There is no independent airline selection step in `auth.setup`. |
| Access | `auth.me` reported setup required. Staff fleet request returned 401 anonymously. `auth.setup` succeeded once (200), then returned 409. Logout succeeded, incorrect login returned 401, correct login 200, staff access 200. Non-staff login returned 200, fleet administration 403 and finance summary 200. `auth.gatekeeper` delegates scoped rights to `company.may_path`. On restart setup was closed. |
| Money | Starting capital 100,000,000, zero flight revenue, cost and profit. After the staff fleet read, one insurance debit of 103,540 left cash 99,896,460 in this run. `va.airframes → enforce_overdue → insurance.tick → company.post` explains the side effect. `app.finance` combines starting capital, `company.operating_rows`, selected wallet payments and ledger entries. There is no separate bank setup step. |
| Boards | `va.jobs_today` reads offers. A fresh web-only smoke run lacked partner work. Running `mission_worker.py` once later in that disposable installation published 66 cargo, 4 contract and 6 ferry jobs. `_run_once` generates on a snapshot and `publish` checks for competing changes. Counts depend on time and fixtures. No timer installed. |

## 4. Application boundaries and PAC dependencies

**Inspected at the baseline.** Modules below are repository-root Python
files unless a path is given. The website and desktop are separate Flask
processes. State spans JSON resources, SQLite, runtime files and in-memory
sessions. `PAC_DATA_DIR` isolates the site's writable state. It does not
replace `RESOURCE_DATA` or isolate every desktop or test write.

| Class | What belongs here | Boundary to preserve or review |
|---|---|---|
| Reusable infrastructure | Flask routes, blueprints, signed sessions, role scopes, SQLite transaction patterns, live flight recorder and desktop protocol | `app.db`, `auth.current/gatekeeper`, `company.capability_for`, `tracker.FlightRecorder`, `app.acars_app_hello`, `app.acars_app_live` and `app.acars_app_complete`. Preserve wire compatibility and server-side scoring. |
| Generic operational data | Airport coordinates, runway geometry, time and distance functions, asset identifiers, movement and expense records | `data/airports.json`, `data/runways.json`, `analysis.runways`, `sim_sources.gc_distance_nm`, `system_flights.migrate` and `company.operating_rows`. Check provenance, currency and intended use before distribution. |
| PAC operational data | Freighter definitions, registrations, starting locations, missions, routes, partners, founding hubs, sample events and cargo policies | `data/{fleet,missions,routes,partners,cargo_demand}.json`, `va.DEFAULT_AIRFRAMES/DEFAULT_EVENTS`, `hubs.CORE`, `growth.load_routes`. Supply approved Fusion data separately. Changing the writable directory is insufficient. |
| PAC branding | Founder, pilot IDs, callsign, site metadata, colors, artwork, letters, cockpit text and installer | See section 5 below. Preserve author credits and license notices separately from operator identity. |
| PAC business rules | Checkride, ratings, progression, cargo demand, warehouses, partner contracts, flight economics, pay and station policy | `va.CHECKRIDE/ranks_effective/_contract_job/flight_pay`, `cargo_orders.tick`, `shipments.route_through`, `economics.freight_terms` and `hubs.tick`. Verify each assumption before use. |
| External integrations | SimBrief shared and personal airframes, Hoppie, Discord bot/webhook, mail, weather, networks, SayIntentions, group and interline | `app.fetch_simbrief`, `hoppie.logon`, `botlink.emit`, `discord_post.post`, `mailer.send`, `weather.BASE`, `online.check`, `sayintentions._post`, `group.build_feed` and `bridge._cfg`. Disabled or unreachable locally. No real integration was validated. |

### Booking to reconciliation

1. `app.bootstrap` and `resolve_mission` expose static and generated work.
   `scheduled_context` and `scheduled_offer` can calculate a dated freight
   offer. `pinned_scheduled_offer` verifies a signed plan. Exclusive dated departures with passenger inventory
   would need additional persistence and claim checks.
2. `app.create_booking` and `va.check_booking` validate eligibility.
   `app.commit_booking` takes `BEGIN IMMEDIATE`, rechecks location, grounding,
   tail identity and availability, claims the tail via `va.claim_airframe`
   and persists one booking per pilot. Job board offers also get rechecked.
   `app.remove_booking` and `cargo_network.release_booking` unwind holds.
3. `app.build_dispatch_with_transfers`, `dispatch.generate/paperwork`,
   `shipments.add/enrich` and `cargo_network.register_booking` tie dispatch to
   freight. `app.dispatch_sign` and `paperwork_release.valid_signature` gate
   `acars_app_start`. Preserve release revisions when changing payloads.
4. `sim_sources.MSFSSource` uses SimConnect, `XPlaneSource` uses UDP and
   `DemoSource` provides simulation fixtures. `tracker.TrackerThread` drives
   `FlightRecorder`. The desktop client (1.4.5, local port 5070) reports to
   `app.acars_app_live`. `acars_app_complete` rebuilds the export and
   `build_pirep` scores it. `live_flights` and `live_map` expose tracking.
5. `app.file_pirep`, `va.after_file` and `va.apply_airframe_movement` coordinate
   filing, pilot and tail movement, maintenance and pay. `va.migrate` creates
   a unique pilot/booking index for retries. `cargo_network.record_flight`
   manages freight custody. `company.operating_rows` selects system activity
   and accepted non-demo human reports with revenue via `flight_operations`.
   `shop.reposition` and `system_flights.insert` record company movements
   without attributing a human PIREP.

## 5. Identity and branding inventory

**Source inspection.** The table separates configuration from literals and
persisted contracts. “Configurable” means an existing input affects part of
the surface. No single setting covers the whole application.

| Surface | Existing control | Coupling found at the baseline |
|---|---|---|
| Founder and database | `settings.json` pilot ID, `profile.json` and `app.load_profile` | `app.DEFAULT_PROFILE` contains personal name, credentials, biography, portrait and PAGANI. `va.migrate` seeds staff, KCVG, news, events and aircraft and assigns unowned historical rows to the founder. `auth.founder_id` and `va.current_pilot_id` fall back to PAC0001. `va.next_pilot_id` emits PAC plus four digits in both allocation modes. |
| Public site, SEO and recruiting | `va.site/staff_site` overlay `site.json` for contact, public URL, recruiting, story, Discord and letters. | `static/index.html` title, canonical and social metadata, organization JSON-LD, email, favicon, badges and header. `app.SITE_URL/sitemap_xml` and `static/app/08-home.js` contain PAC links or content. `static/academy/index.html` and `static/network.html` are independent pages. |
| Authentication and local state | `auth.setup/login/accept` use the configured founder and stored IDs. | `static/app/11-boot.js` recognizes PAC-only profile links, setup defaults, sign-in prompts, invites and letter filenames. `static/badge-login.html`, `auth.login/invite_info/badge_tap` and `app.badge_login_page` include PAC context. `pac_session`, cache headers, signed-plan salt, backup marker and app token conventions are compatibility decisions. Do not rename existing keys as cosmetic work. |
| Numbers and callsigns | `app.filing_icao` and `static/app/02-missions.js::filingIcao` accept a three-letter code. Partner overrides exist in `atc_callsign`. | PGI fallback, `app.AIRLINE_CALLSIGN` and JS `simbriefRemarks` use PAGANI. `site_flight_number` remaps to PAC. `build_charter` generates PAC8xxx. `va.CHECKRIDE_ID` is PAC001. `build_tour_legs/build_rotation_legs`, progress queries, `_next_job_id`, `_new_live_id` and `refresh_urgent_missions` depend on PAC strings. So do route generators, stored mission IDs and JS lookups. |
| Fleet, bases and planning | `app.staff_fleet_type_save/save_fleet_custom`, pilot SimBrief preferences and `hubs.open_hub` | `app.TYPE_DEFAULTS/DIVISIONS`, `hubs.CORE/apply`, `va.HOME_BASE` and `data/fleet.json` encode PAC fleet, bases and account-linked airframes. `static/app/02-missions.js` and `03-planning.js` expose airframe links and planning language. Do not depend on the original operator's SimBrief account. |
| UI, style and assets | Theme preferences and some staff-managed content and photos | `static/app.css` red variables, `.pac-stand .pac-logo` image URL, `theme-loadsheet.css` and `navigation.css`. Review `static/pac-*`, `brand/`, `pilot-photo.jpg`, favicon, signature, illustrations, patches, academy PDFs, `static/sop/PAC-SOP.pdf` and `tools/sop/pac-sop.html`. Keep functional class names stable. Review embedded images and rights manually. |
| Paperwork and reports | Dynamic booking, pilot and financial data | `static/dispatch.html` and `dispatch-classic.html` contain OCC, CVG, release and waybill text. `dispatch.paperwork`, `app.loadplan_page`, load planner pages, `static/app/05-logbook.js`, `07-cards.js`, `13-company.js` and `tools/profit_report.py` expose freight or operator-specific labels. `app.backup_download` and `acars_downloads` use PAC filenames. |
| Mail, messaging and chat | Sender, reply address, mail provider, webhook, channels, roles and links in settings/site | `letters.letter` and subject/body constants, `monthly_report.build/_site`, `engagement.tick`, `app.staff_mail_test`, `discord_post.departure_embed/arrival_embed`, `discord_bot.py` and `app.DEFAULT_SETTINGS` include PAC copy, artwork, URLs or role names. Preview every notification offline. |
| ACARS and tracking | Pilot preferences, local printer, credentials and per-station policies | `hoppie.STATION/OPS` and `staff_hoppie.STATIONS` bind PACLD and PACOPS. `app._hoppie_process_receipt/uplink_loadsheet/hoppie_oooi`, `acars_core.stand/occ_reply/handle_message` and JS `04-acars.js` and `09a-hoppie.js` carry load control, OCC, cargo ramps and examples. Check station keys, history and routing independently of visible names. |
| Desktop and downloads | `acars_client/edition.py` has PAC and PRA editions, `client.server_url` and `PAC_SITE` affect targets | `EDITIONS`, `brand`, `ui.html`, assets, `client.OFFICIAL_SITE/register_link_type`, `build/installer.iss`, `build_acars.bat`, `pac_acars.spec` and `xplane/PAC_ACARS_Banner.lua` couple names, icons, scheme, executable, profile, chime, website and update path. Packaged defaults differ from source. |
| Partners and public endpoints | `bridge._cfg`, `group._base_url/_pra_url`, service settings and keys | `bridge.pieces_to_send` sets PAC references. `group.NOT_PARTNERS/onward_cargo` embeds the PAC/PRA relationship. Inspect `partner_photos.py`, `group_flight.py`, `sayintentions.py`, `static/app/15-interline.js`, tracking and radio pages. Treat URLs, identities, directory badges and operator accounts as independent approvals. |
| Deployment and CI | Environment paths and installer arguments cover some destinations | `tools/deploy.py::PAC_DIR/remote_update_script`, `tools/update.py` protected paths, `deploy/Caddyfile`, `pac*.service`, `deploy/lib.sh`, staging refresh, backups, batch launchers and GitHub workflow names assume PAC. Never reuse live hosts, service units or data refresh flows. |

Reproduce the text review against the baseline, including additional literals
in standalone tools, generated pages, staff screens and tests. Matches include
comments, non-brand keys, and legitimate airport identifiers. Binary artwork,
runtime-generated text and partner rights cannot be certified by a search.
The first query matched 6,266 lines in 377 files, including 159 files under
`tests/`. These counts describe the review surface. They do not measure the
number of required edits. The local indexes `logs/identity-lines.txt` and
`logs/identity-paths.txt` record file locations without copying source text.

```sh
base=32971d592e68dd0292154ba0f96826b998ee654d
git grep -InE 'Pagani|PAGANI|PAC([^a-z]|$)|PGI|pac-va[.]com|pacacars|pac[-_./:]|PRA|joemcf09|KCVG' "$base" -- ':!static/vendor'
git ls-tree -r --name-only "$base" | grep -Ei 'pac|pagani|brand|pilot-photo|logo|favicon|academy|sop|installer'
```

**Recommendation.** Reuse existing settings and site loaders to validate
distinct values for display name, founder and base, pilot namespace, commercial
number, filing code, spoken callsign, canonical URL and approved assets.
Expose only public fields through `app.public_settings/bootstrap`. Use the same
formatting rules in UI, reports and messages. Render metadata before JS loads.
Keep transport addresses, provider identifiers, tokens and station credentials
separate and off by default. Add focused fixtures for original defaults and a
second synthetic identity. Review historical ID lookups and desktop compatibility
before changing persisted formats. Preserve Joseph Pagani's attribution, upstream
documentation and vendor notices. No root license file was observed. Confirm
asset and distribution permissions separately before any release.

## 6. Cargo-to-passenger conversion matrix

**Recommendations based on the inspected code.** RETAIN preserves a working
mechanism. ADAPT changes operator inputs or policy. REPLACE calls for a
passenger-specific alternative on passenger services. DEFER keeps a capability
outside the first release. Preserve existing cargo data and tests throughout.

| Capability | Decision | Source anchor and minimum requirement |
|---|---|---|
| Aircraft and fleet | ADAPT | `system_flights.migrate`, `va.airframes/claim_airframe` and `app.staff_fleet_type_save`. Preserve asset IDs, registration history, locations and status. Add approved passenger types, subfleet and seat limits. |
| Scheduled routes | ADAPT | `app.ROUTES/resolve_mission/scheduled_offer`, `growth.load_routes`. Use route geometry plus a dated departure, times, status and service identity independent of displayed number. |
| Flight booking | ADAPT | `app.commit_booking/remove_booking` and `va.booking_airframe_problem`. Keep the pilot bid distinct from customer reservations. Claim departure and tail together, revalidate eligibility and release both on cancellation. |
| Dispatch | ADAPT | `app.plan_loadsheet/dispatch_sign/dispatch_reissue` and `paperwork_release.valid_signature`. Keep planning, revisions and signature. Supply passenger counts, bags, mass and any restrictions. Re-sign after material changes. |
| Aircraft performance | ADAPT | `app.scheduled_payload_limit/fit_mission`, `dispatch.LIMITS` and `wb.FILES/balance`. Validate passenger variants and weight inputs. Detailed balance mappings here cover B738F and B77F. Do not transfer freighter layouts or claim passenger accuracy. |
| Cargo capacity and payload | REPLACE | `volume.prepare_mission/volume_cap_lbs` and `dispatch.main_deck_budget`. Enforce seats and actual passenger plus bag weight against allowable payload and aircraft limits independently. |
| Cargo manifests | REPLACE | `dispatch.generate`, `shipments.add/enrich` and `app.build_dispatch_with_transfers`. Give reservations and boarded travelers a reconciled manifest. Never represent people as waybills or load units. |
| Persistent cargo demand | REPLACE | `cargo_demand.scheduled_offer`, `cargo_orders.tick`, `cargo_network.register_booking/record_flight`. Begin with capped deterministic demand and persisted reservations per departure. Preserve cancellation and retry discipline. |
| Revenue | REPLACE | `economics.freight_terms/_freight_revenue/flight_economics`. Price each reservation, preserve quoted currency and fare, then settle carried traffic once under explicit cancellation and review rules. |
| Operating expenses | ADAPT | `economics.cost_lines/estimate`, `insurance.tick` and `payroll.tick`. Keep fuel, time, aircraft, insurance and pay mechanics. Review handling and per-passenger assumptions, avoid duplicating ledger costs. |
| PIREPs | RETAIN | `app.build_pirep/file_pirep` and `va.after_file/staff_review`. Preserve scoring, review, evidence and retry protections. Connect passenger totals through dispatch and economics inputs. |
| Pilot progression | ADAPT | `va.career/ranks_effective/check_booking` and `CHECKRIDE`. Retain hours and review logic. Revisit training routes, freighter unlocks, type ratings and cargo awards. |
| Maintenance | ADAPT | `va.create_item/blocking_airframe_writeup/enforce_overdue` and `heavy_check.after_flight`. Retain defects, intervals and grounding. Review type applicability, expiry and release restrictions before MEL work. |
| Aircraft repositioning | RETAIN | `shop.reposition_terms/reposition`, `system_flights.insert` and `va.apply_airframe_movement`. Keep shared asset checks, zero-revenue movements and utilization. Explicitly control availability in development. |
| ACARS | ADAPT | `acars_core.handle_message`, `app.record_uplink/printer_feed` and `staff_hoppie.send_manual`. Keep protocol and internal messaging, change loadsheet and operator text, isolate all external stations. |
| Live tracking | RETAIN | `tracker.FlightRecorder` and `app.acars_app_live/live_flights/live_map`. Preserve source, time, privacy and stale-flight handling. |
| Staff administration | ADAPT | `auth.gatekeeper`, `company.may_path` and `staff_flight_ops.register`. Reuse scoped rights. Separate schedule, fare, manifest and maintenance permissions where required. |
| Financial reporting | ADAPT | `app.finance` and `company.operating_rows/statements`. Keep accepted-flight filtering, wallet and ledger reconciliation, and system ferry separation. Present passenger revenue and costs. |
| Operational analytics | ADAPT | `network_dashboard.history_and_stations/cargo/fleet` and `system_flights.analytics`. Retain utilization and movement counts, replace freight throughput with seats offered, boarded counts, load factor and reliability. |
| Cargo partnerships, connections and automated service | DEFER | `group.onward_cargo`, `bridge.watcher`, `shipments.route_through` and `system_flights.REPOSITION`. No initial interline, connecting itinerary, automatic scheduled passenger operator or copied phpVMS logic. |

### Proposed MVP and compatibility

Demonstrate a single human-flown out-and-back on dated services with one
approved tail, two stations, one cabin and one fixed fare. Persist synthetic
reservations, count boarded passengers once, include bags in the release,
and reconcile actual carriage, expenses, maintenance and final tail location
on filing. Prove cancellation, concurrent claims, overnight dates, stale
releases, diversion, rejection and duplicate filing. No public booking site,
real customer records, payments or external ACARS are required for that demo.

[PAC issue 173](https://github.com/joemcf09/pac-acars/issues/173) was reviewed
as an open proposal. Keep stable asset IDs and shared reservation checks
when adding the dated departure required by humans. If automated operation
is later approved, human claims must have priority, machine activity must
remain distinct from pilot records, and progress must follow real time with
internal-only messages. Reconcile costs, location, hours and cycles exactly
once across sources. The existing system ferry path is evidence for separate
records. It does not provide scheduled crew automation. Do not build an
abstraction for that proposal now.

## 7. Engineering risk register

Priorities are recommendations. These are simulation engineering risks,
not a certification or operational readiness finding.

| Priority | Evidence and consequence | Recommended owner and check |
|---|---|---|
| High | `auth.setup_needed/setup` permits first setup while nobody has a password. `va.migrate` and `hubs.CORE` supply PAC data even in an empty install. | Platform owner should provision privately, test initial and repeat startup and verify no fallback to PAC identifiers, data or links. |
| High | `app.load_profile` reenters `db` during migration. Startup delays can break readiness checks and interfere with concurrent initialization. | Backend maintainer should remove the nested write requirement in a reviewed fix, test concurrent cold starts and use readiness polling in test harnesses. |
| High | `app.py` main starts watchers. `client.OFFICIAL_SITE`, third-party links, deploy scripts and staged copies can target other operators. | Keep network isolation, no inherited credentials and no deploy scripts. Review each service and outbound target before any separate enablement. |
| High | `app.commit_booking` protects a pilot and tail. Dated departure exclusivity and seats have no equivalent in this flow. | Operations owner should define cancellation and priority rules. Race two claims and verify all-or-nothing seat, service and tail changes. |
| High | `app.acars_app_start` rejected unsigned smoke starts while completion and filing returned 200. `app.acars_app_complete` reconstructs a record independently. | Review intended resume and signature rules across start, completion and filing with synthetic records before accepting the workflow. HTTP status alone does not establish official credit. |
| High | `va.airframes` can trigger billing. `app.file_pirep` and `cargo_network.record_flight` couple movement, review, pay and freight. | Finance owner should reconcile opening capital and recurring charges. Compare repeated reads, retries, cancellations, rejected flights and system operations. |
| High | `wb.FILES`, `data/fleet.json` and `heavy_check.dispatch_problem` carry type-specific assumptions. | Fleet owner should obtain supported passenger configuration evidence and independently test simulator and add-on combinations. No accuracy claim here. |
| Medium | `mission_worker._run_once` is separate from web startup. `va.jobs_today` may return an empty board. | Make the intended job policy explicit. Test startup with worker absent, one run and concurrent booking. |
| Medium | `tools/run_tests.run_one` isolates most databases, but scripts including `tests/test_acars_app.py::main` remove checkout state. Dependency ranges and timing can vary. | QA should isolate source copies, retain versions and logs, run browser checks without competing workloads and trend repeat failures. |
| Medium | Shared modules and vendor assets complicate divergence and distribution. | Review changes by source SHA, preserve licenses and obtain rights confirmation before distributing any asset or package. |

## 8. Proposed sequence and acceptance

The proposed first increment is **an opt-in independent installation**.
Include regression tests around default behavior, synthetic founder provisioning,
seed selection, safe integration defaults and repeat startup. Keep the cold
start correction independently reviewable. Then introduce human dated
services, direct passenger dispatch, settlement and reporting, followed by
commercial and MEL policy. Revisit automated operation only by separate mandate.

The [roadmap](DEVELOPMENT_ROADMAP.md) gives the gates and proposed fare and
MEL boundaries. No phpVMS repository was inspected. The owner should review
the test exceptions, decide the intended first-run policy and provide approved
identity, fleet and service inputs before implementation. Later acceptance
should exercise a private first setup, roster roles, a signed demo return trip,
account reconciliation and client recovery. Record simulator build, aircraft,
plugin versions, configuration and telemetry for any later live acceptance.
Phase 0 has no live-simulator, hardware or external-network acceptance result.

## 9. Automated test evidence

Tests ran on unmodified baseline exports. The runner counts files, including
script checks and pytest modules, and reports process exit status. No files
were skipped by the runner. The initial CI groups overlapped each other and
the extra offline checks on a four-CPU host. A separate browser rerun used
a fresh export after both CI groups ended.

| Suite | Initial result | Follow-up |
|---|---|---|
| `tools/run_tests.py --no-ui -j 6` | 147 passed, 0 failed, 0 skipped | All non-browser files. The seven serial UI files are a separate group. |
| CI browser selection | 3 passed, 4 failed, 0 skipped | Window supervision, directional board and training board passed. See the rerun below. |
| Both initial groups | 150 of 154 files passed | Count each file once. Keep initial exceptions separate from retests. |

The runner covered database migration and initialization (`test_system_flight_schema`,
`test_bootstrap_resilience`), bookings (`test_booking_concurrency`,
`test_booking_reserve`), aircraft movement and maintenance (`test_shared_airframe_movement`,
`test_airframe_rename`, `test_aog`, `test_heavy_check`), finances (`test_company`,
`test_payroll`, `test_insurance`), freight and dispatch (`test_operational_cargo`,
`test_cargo_orders`, `test_volume`, `test_load_planner_all`), authentication
and scope (`test_permissions`, `test_cache_auth_isolation`, `test_scoped_access`),
communications (`test_staff_hoppie_audit`, `test_hoppie_reliability`,
`test_discord_bot`) and simulated tracking/reporting (`test_flights`,
`test_live_map`, `test_pirep_retry`). These are examples from `logs/core.log`.

**Initial browser exceptions.** `test_acars_app` reported a tracking-start failure
and a 3,802 ms start action against a 1,500 ms limit.
`test_automated_operations_browser` and `test_staff_hoppie_browser` timed out
clicking locators at 12 s and 8 s respectively. `test_network_dashboard_browser`
did not see an expected true attribute. See `logs/browser.log`.

**Separate rerun.** Those four plus `test_training_board` passed 5/5 with
unchanged test limits and code. All 154 files have at least one passing result.
There was no single all-green run across both groups. The pattern is consistent
with load sensitivity, but does not establish the cause. See
`logs/browser-retest.log`.

### Additional checks outside the two CI groups

- **Flask probe and health.** Empty initialization, access, ledger and reopen
  probes passed as described in section 3. `dev-run` returned HTTP 200 and OK
  from `operations_health.register → up` on 127.0.0.1. The test server stopped.
  This endpoint checks web and database liveness only. The separate
  `/healthz` route also checks background services.
  Logs include `empty.log`, `reopen.log`, `dev.log`, `dev-check.log`,
  `dev-start.log` and `startup.log`.
- **Smoke script failed with three findings.** `tools/smoke_test.py` reported
  the site failing to follow and show the app flight, plus no partner crew
  requests. `server.log` shows two 409 starts and rejected live posts after
  successful bookings. The script omits `/api/dispatch/sign` required by
  `app.acars_app_start` under default rules. Complete and PIREP still returned
  200. Review this discrepancy. The missing jobs match the separate generator
  experiment in `worker.log`. The original scripts and release rules were left intact.
- **Frontend script failed.** `tools/check_frontend.py` passed the first
  `static/index.html` script to Node as JavaScript even though its type is
  `application/ld+json`. This was the only syntax failure in `js.log`.
  Independently parsed that block as JSON, checked executable inline scripts
  for index, dispatch and the desktop window with `node --check`, and checked
  all 18 bundled pieces as the joined `app_bundle.source`. All passed
  (`frontend.py` and `logs/frontend.log`). Keep the original failure visible.
- **Deployment harness.** Ran the five `tests/deploy/` shell suites with fake
  services in disposable directories inside the network namespace. The real
  venv test used the private local wheel cache. No live service, production
  directory or remote host participated. Numbers below are checks reported by
  each script. Early failures change the number of reachable assertions.

| Harness | Initial pass / fail | Diagnostic rerun with `PAC_HEALTH_TIMEOUT=45` |
|---|---|---|
| `run_migration.sh` | 34 / 0 | Not needed |
| `run.sh` | 8 / 6 | 18 / 1. The two-second restart check still failed although the database read passed. |
| `run_findings.sh` | 18 / 5 | 23 / 0 |
| `run_bot_secret.sh` | 1 / 2 | 9 / 0 |
| `run_staging.sh` | 11 / 3 | Already uses a 45 s deploy timeout. Its first health read waits one second. |

Initial release health failures cascaded to rollback checks. The staging
harness installed the venv but observed an unhealthy first start and a locked
database during fixture insertion and backup. The timeout comparison is
diagnostic only. Fixed sleeps, cold migration waits and competing workloads
make precise attribution uncertain. See `logs/run*.log` including the
`-45` diagnostic logs.

**Serial confirmation with original timeouts.** After the browser rerun,
`run.sh` reported 14 passed and 3 failed. The first release missed its
health check, leaving no previous target for two subsequent checks. The
additive migration check passed this time. `run_staging.sh` reported 17
passed and 1 failed. The early health read failed again, while deployment,
rollback and synthetic data preservation passed. See `run-serial.log` and
`run_staging-serial.log`. Treat startup readiness as unresolved.

### Repeating the checks on this host

Run from the repository root. Use fresh copies even for the non-browser
suite. `tools/run_tests.py::run_one` uses temporary data folders and copies
runways except for the two ACARS UI scripts. `test_acars_site.py` and
`test_bootstrap_speed.py` also remove relative data files. The desktop
tests use ports 5050 and 5070. Reproduce serially to reduce timing noise.

```sh
set -eu
R=/root/development/runtime/fusion-acars/phase0
base=32971d592e68dd0292154ba0f96826b998ee654d
trial=$(mktemp -d "$R/tmp/repeat.XXXXXXXX")
for group in core ui; do
  mkdir "$trial/$group"
  git archive "$base" | tar -x -C "$trial/$group"
done
(cd "$trial/core" && "$R/offline" python tools/run_tests.py --no-ui -j 6)
(cd "$trial/ui" && "$R/offline" python tools/run_tests.py acars_app acars_window \
  training_board directional_board automated_operations_browser \
  network_dashboard_browser staff_hoppie_browser)
```

For the standalone smoke check use another fresh export, an empty pre-created
data directory and `PAC_STAGING=1`. Start `python app.py` inside the same
offline shell as `python tools/smoke_test.py` and wait for `/up` first.
Stop the server afterwards. Run `python mission_worker.py` separately with
the same disposable data directory to compare board counts. Keep this away
from any installation with real data.
