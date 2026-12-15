# Capability comparison for owner review

**Recommendation.** Preserve the PAC tail, claim, dispatch and settlement lifecycle.
Add a dated service before pricing a seat. A persistent pool of customers is a
later design choice. A load factor can generate a plausible payload for one
flight but cannot explain who was left behind when a flight was cancelled.

The original matrix records the starting assessment. The Phase 2 table below
updates dispositions for the implemented subset. Read the [pinned source register](REFERENCE_PLATFORMS.md) for V,
B, S, SE, T and A. V means phpVMS **7.0.13**. In the Disposable column,
letters identify the specific source. A dash means no additional supporting
evidence identified, never proof of absence. The Fusion column uses F and M
for owner-reported fare and MEL modules respectively. Both are **unverified**.
A dash there means no relevant Fusion source supplied. No module behavior is
inferred. The reference column gives PAC and v7 source keys for each row.

| PAC key | Local evidence at the reviewed baseline and Phase 1 boundary |
|---|---|
| I | `airline.py`, `app.py` bootstrap and settings, `va.py` migrate and station list, `hubs.py` |
| F | `data/fleet.json`, `aircraft_profiles.py`, `fleet_market.py`, `va.airframes`, `va.booking_airframe_problem` |
| L | `load_planner.py`, `volume.py`, `dispatch.py`, `paperwork_release.py`, `app.plan_loadsheet` and `app.dispatch_sign` |
| D | `data/routes.json`, `app.commit_booking`, `app.remove_booking`, `va.py` boards, `trips.py`, `crew_planning.py` |
| E | `economics.cost_lines`, `company.py`, `insurance.py`, `payroll.py`, `app.finance`, `monthly_report.py` |
| X | `va.enforce_overdue`, `aog.py`, `va.py` maint and checks, `fleet_market.py` |
| P | `auth.py`, `company.py`, `pilot_dashboard.py`, `va.py` career and reviews, `staff_flight_ops.py` |
| C | `cargo_demand.py`, `cargo_network.py`, `cargo_orders.py`, `cargo_programs.py`, `network_stats.py` |
| O | `system_flights.py`, `ferry_routes.py`, `tracker.py`, `hoppie.py`, `staff_hoppie.py`, `botlink.py` |
| U | `static/app/` core, missions, planning, logbook, cards, home, staff, fleet, features and company views, `static/network.html` |

Priority is driven by operating need. P0 foundation, P1 essential passenger
service, P2 important improvement, P3 optional, P4 excluded. Effort S, M,
L and XL means small localized change through cross-domain delivery and
ongoing support. Phase 1 includes preserved baseline behavior. Later numbers
refer to the [proposed roadmap](DEVELOPMENT_ROADMAP.md). A plus allows a
later phase. RETAIN keeps the current capability, EXTEND adds scope, ADAPT
changes cargo behavior, NEW is distinct work, DEFER postpones a useful idea,
EXCLUDE rejects it, UNVERIFIED needs evidence. The gap and recommendation
share one column. Dependencies name prerequisites, not new services.

## Phase 2 dispositions for owner review

These entries supersede the corresponding recommendations only for the stated
scope. All other decisions remain as assessed. See [test evidence](PHASE_2_IMPLEMENTATION.md).

IDs | Decision in this implementation | Remaining boundary
---|---|---
F01, F03–F05 | Extended the catalog with B738P and active subfleets | One sourced passenger weight set, provisional performance
F02, F09, F10 | Retained stable asset, ownership, position and custody | No passenger market or acquisition terms
F06 | Added optional versioned addon identification and weight notes | F07 SimBrief and simulator verification remain open
F08, D03, D06 | Extended the human claim with group and dated departure checks | One live hold per asset and pilot
D01, D02, P01 | Added staff publication, UTC occurrences, weekdays, date limits and searchable board | Manual publication, small fleet
D07, D08 | Retained signature and recording, added distinct pilot release and dated cancellation | Offline recording only, no displaced customers
X01, X03, X04 | Retained movements and defects, repeated restrictions before start | No MEL decisions, inspection forecasting or automated recovery

## Fleet, capacity and dispatch

ID | Capability and operating purpose | PAC | v7 | Disposable | Fusion | Gap and recommendation | Disposition | Priority | Depends | Effort | Ref | Phase
---|---|---|---|---|---|---|---|---|---|---|---|---
F01 | Type catalog for planning | Freight types | Subfleet and ICAO | B specs | — | Verify one passenger type with sourced limits | EXTEND | P0 | owner data | M | F VF | 2
F02 | Registration and identity across sale or rename | Persistent asset ID and tail | Aircraft registration, fin, location | B aircraft detail | — | Keep asset ID for history, display current tail | RETAIN | P0 | F01 | S | F VF | 1
F03 | Subfleet for shared operating rules | Type and division | Aircraft linked to subfleet | B subfleet pages | — | Separate eligibility group from marketing division | EXTEND | P1 | F01 | M | F VF | 2
F04 | Variant for performance accuracy | Per-type profiles | Type codes and subfleet | B addon specs | — | Record tested variant separately from family | EXTEND | P1 | F01 | M | F VF | 2
F05 | Operating weights and performance by group | Payload, range, weights | Aircraft DOW, MTOW, MLW, ZFW | B burn averages | — | Inherit reviewed limits with explicit units and version | EXTEND | P0 | F04 | M | F,L VF | 2
F06 | Simulator addon selection | Sim model and profiles | SimBrief airframes | B variable addons | — | Map approved addon/version to tested variant | EXTEND | P1 | F04 | M | F VL | 2
F07 | SimBrief compatibility | Personal and company profiles | Aircraft, layouts, OFP | T planning options | — | Validate mapped mass and capacity with local fixtures first | EXTEND | P2 | F05,F06 | M | L VL | 3+
F08 | Aircraft assignment limits | Checkride, location, state | Ranks, type ratings, subfleets | B state | — | Intersect pilot, tail and departure rules at claim | EXTEND | P0 | F03 | M | F,P VF,VS | 2
F09 | Ownership, acquisition, retirement | Market, ownership, sale | Admin aircraft status | B state display | — | Keep ownership history, review acquisition costs before activation | RETAIN | P0 | F02 | M | F,E VF | 2
F10 | Positioning and availability | Persistent location and exclusive booking | Aircraft airport and bid | B transfer | — | Use one authoritative claim and preserve location on release | RETAIN | P0 | F02 | M | F,D VS | 1
L01 | Cabin configuration, classes and seats | Freight capacity | Fare capacity and counts | T fare presentation | F | Define effective layout with physical seat limits independent of prices | NEW | P1 | F03,F05 | L | F VL,VR | 3
L02 | Passenger mass | Payload mass only | SimBrief passenger weight | — | — | Set explicit planning mass and rounding policy | NEW | P1 | L01 | S | L VL | 3
L03 | Baggage allowance and mass | Freight weight | Bag weight setting | — | F | Separate entitlement from physical planned and boarded bags | NEW | P1 | L01,R01 | M | L VL | 3
L04 | Belly freight alongside bags | Pieces, volume and hold limits | Cargo load in combined payload | — | — | Allocate residual mass and volume after bags | ADAPT | P2 | L03,L05 | L | C,L VL | 4+
L05 | Shared payload and weight envelope | Load plan and checks | Passenger, bag and cargo sum | — | — | Check seats, holds, ZFW, takeoff and landing limits independently | ADAPT | P1 | F05,L02,L03 | L | L VL,VF | 3
L06 | Loadsheet and signed dispatch | Freight manifest and release | Briefing, PIREP fares | T OFP tabs | — | Freeze counts, bags and revision, re-sign material edits | ADAPT | P1 | L05 | L | L VL,VT | 3

## Fares and scheduled service

ID | Capability and operating purpose | PAC | v7 | Disposable | Fusion | Gap and recommendation | Disposition | Priority | Depends | Effort | Ref | Phase
---|---|---|---|---|---|---|---|---|---|---|---|---
R01 | Fare definition and cabin price | Freight rate per kg | Fare code, type, price and cost | S inflight income separate | F | One currency and one versioned fare per sale, start with one cabin | NEW | P1 | L01 | M | E VR | 3
R02 | Subfleet fare assignment | Aircraft pricing factors | Subfleet fare pivot | — | F | Limit available products to fitted cabins | NEW | P1 | R01,F03 | M | E VR | 3
R03 | Route overrides | Lane and contract rates | Flight fare overrides | — | F | Explicit precedence, dates and audit for exceptions | ADAPT | P2 | R02,D01 | M | E VR | 4+
R04 | Fare administration | Staff rules | Admin fares and assignments | — | F | Preview affected departures, scope edits, forbid retroactive repricing | NEW | P1 | R01,A03 | M | P VR | 3
R05 | Passenger cost and ticket revenue | Chargeable freight | Fare counts, cost, PIREP payments | SE airport fees | F | Price at acceptance, settle carriage once | ADAPT | P1 | R01,L06 | L | E VE,VR | 4
R06 | Ancillary commercial income | No cabin sales identified | Fare event hooks | SE onboard sales | F | Separate optional services only when auditable | DEFER | P3 | R05 | M | E VE | 5+
R07 | Demand-sensitive pricing | Directional freight | Flight load factor and variance | — | F | Model response only after repeatable demand tests | DEFER | P3 | R01,Q03 | L | C,E VL | 5+
R08 | Reconciliation and reversals | Booking keys, effects, ledger | Fare reconciliation and finance deletion | SE event listeners | F | Link sale, boarded count, PIREP and reversal by stable IDs | EXTEND | P1 | R05 | L | E,L VE,VR | 4
R09 | Existing fare decision rules | No verified adapter | FareService | — | F | Obtain permitted examples and evaluate separately | UNVERIFIED | P2 | owner access | M | E VR | 3+
D01 | Timetable, flight number and dated legs | Reusable route, flight number | Number, airline, route and leg | B flight board | — | Introduce a dated occurrence with stable key and UTC times | EXTEND | P0 | I,F03 | L | D VS | 2
D02 | Operating days and seasons | Recurring route catalog | Days and start/end dates | — | — | Weekday pattern and validity interval with overnight tests | EXTEND | P1 | D01 | M | D VS | 2
D03 | Service classification and eligible groups | Categories and aircraft list | Flight type and subfleet | S free flights | — | Validate scheduled service eligibility separately from charter | ADAPT | P1 | D01,F08 | M | D VS | 2
D04 | Hub and spoke network | Hubs and airport reference | Airport hub designation | B hub info, A airport checks | — | Configure home and outstation separately, permit direct sectors | EXTEND | P0 | I | S | I VS | 2
D05 | Passenger charter | Freight charter | Flight type, charter load settings | S free planning | — | Require explicit charter economics before offering | DEFER | P3 | L06,R05 | L | D VL | 5+
D06 | Pilot reservation and aircraft availability | One pilot bid with aircraft hold | Bid with optional aircraft | T bid aircraft choice | — | Atomically claim departure and eligible tail | EXTEND | P0 | D01,F10 | L | D,F VS | 2
D07 | Dispatch and flight execution | Signature, recorder, live tracking | SimBrief, ACARS, PIREP | T briefing | — | Keep human controls and ACARS protocol | RETAIN | P0 | D06 | M | L,O VL | 2
D08 | Cancellations and release | Cancel booking and unlock | Remove bid | B cancellation listener | — | Separate relinquished claim from cancelled service and displaced customers | EXTEND | P1 | D06 | L | D VS | 2–3
D09 | Customer reservation and manifest | Shipment holds and waybill | Fare counts | — | F | Distinguish sold, held, boarded and flown counts from pilot claims | NEW | P1 | R02,D01 | L | C,L VL | 3

## Economics and maintenance

ID | Capability and operating purpose | PAC | v7 | Disposable | Fusion | Gap and recommendation | Disposition | Priority | Depends | Effort | Ref | Phase
---|---|---|---|---|---|---|---|---|---|---|---|---
E01 | Fuel expense | Burn and gallon rate | Fuel by airport/type | SE fuel | — | Keep measured burn with explicit units and historical rate | RETAIN | P1 | D07 | S | E VE | 4
E02 | Landing fees | MTOW formula | Airport expenses | SE landing weight | — | Retain simple charge, later allow airport tariffs | EXTEND | P2 | F05 | S | E VE | 4+
E03 | Parking fees | Hub overhead | Generic expenses | SE parking duration | — | Only bill recorded ground intervals, guard restarts | DEFER | P2 | F10 | M | E,I VE | 5+
E04 | Terminal service | Cargo handling | Expense rules | SE terminal | — | Add per-boarded charge without double counting handling | NEW | P2 | D09 | S | E VE | 4+
E05 | Catering | No cabin basis | Expense hooks | SE catering | — | Use loaded meals or boarded count with stated assumption | DEFER | P3 | D09 | S | E VE | 5+
E06 | Crew expense | Block-hour crew cost and payroll | Pilot pay | — | — | Keep operational crew cost distinct from pilot rewards | RETAIN | P1 | D07 | S | E VE | 4
E07 | Ground handling | Cost per kg | Handling at both ends | SE airport rules | — | Split fixed turn and passenger variable costs | ADAPT | P1 | D09 | M | E VE | 4
E08 | Maintenance reserve | Hourly provision | Subfleet expenses | SE maintenance cost | — | Reconcile provision and actual repair accounting | EXTEND | P1 | X01 | M | E VE | 4
E09 | Route and network profitability | Best routes, freight flows | Airline transactions | B statistics | — | Show direction, passenger contribution and allocated overhead separately | EXTEND | P1 | R08 | M | E,C VE | 4
E10 | Aircraft profitability | Type summaries | Aircraft-related PIREPs | B aircraft and subfleet stats | — | Aggregate accepted results per stable tail | EXTEND | P2 | R08,F02 | M | E,F VE | 4+
E11 | Company accounts, currency and reports | Company ledger, opening capital | Journal, recurring finance | SE configurable charges | — | Preserve single monetary basis and reconcile opening plus net movement | EXTEND | P0 | I | M | E,I VE | 1,4
X01 | Utilization and inspection thresholds | Hours, cycles, checks | Aircraft time and state | S hours and cycles | — | Keep per-asset history, review thresholds for new type | RETAIN | P0 | F02 | S | X VF | 2
X02 | Maintenance scheduling and inspections | A and heavy checks | Aircraft state | S line and A/B/C checks | — | Show downtime against scheduled turns before claim | EXTEND | P2 | X01,D01 | M | X VF | 4+
X03 | Defects and deferral tracking | Write-ups, severity, due dates | State field | S landing checks | M | Keep existing defect record and due-date enforcement | RETAIN | P0 | X01 | S | X VF | 1
X04 | Dispatch restrictions and availability | Grounding, AOG, overdue blocks | Status and bids | B state, S holds | M | Recheck serviceability on claim and release revision | EXTEND | P0 | X03,D06 | M | X,D VS | 2
X05 | MEL decisions and deferral policy | Basic deferred items | No rule set established | S maintenance only verified | M | Obtain rule examples, authority, intervals and combination cases | UNVERIFIED | P2 | owner access,X03 | L | X VF | 5+
X06 | Maintenance consequences | Cost, grounding and recovery | Expense hooks | SE check cost | M | Feed disruption into reassignment, cancellation and later recovery | EXTEND | P2 | X04,D08 | L | X,E VE | 4+

## Human pilots, administration and presentation

ID | Capability and operating purpose | PAC | v7 | Disposable | Fusion | Gap and recommendation | Disposition | Priority | Depends | Effort | Ref | Phase
---|---|---|---|---|---|---|---|---|---|---|---|---
P01 | Search and selection | Mission filters and lanes | Flight search and bids | T cards and compact tables | — | Surface time window, reachability, seats and blocking reason | ADAPT | P1 | D01,D06 | M | U,D VT | 2
P02 | Dashboard and dispatch workflow | Briefing, bids and release | Dashboard, planning and PIREP | B widgets, T briefing tabs | — | Prioritize next action, schedule changes and readiness | EXTEND | P1 | D07 | M | U,P VT | 2–3
P03 | Jumpseat travel | Pilot travel and wallets | User location | B jumpseat | — | Keep pilot travel distinct from carrying customers | RETAIN | P2 | D04 | S | P,D VP | 2
P04 | Aircraft repositioning | Ferry and tail state | Aircraft airport | B transfers | — | Keep physical movement and costs, no instant pilot-driven moves | RETAIN | P0 | F10 | M | O,F VF | 2
P05 | Progression and awards | Ranks, ratings, badges | Ranks, awards | B manual awards, S tour awards | — | Retain career evidence, adapt freight-specific milestones later | EXTEND | P2 | F08 | M | P VP | 4+
P06 | Tours and assignments | Tours, trips, rotations | Flights, bids | S tours and monthly assignments, B random | — | Consider opt-in sequences after schedule stability | DEFER | P3 | D01 | M | D VS | 5+
P07 | Flight history and PIREP review | Recorder, logbook, staff review | PIREP and comments | B auto-reject | — | Preserve human evidence, amendment history and review | RETAIN | P0 | D07 | S | P,O VP | 1
P08 | Operational notifications | Crew mail and ACARS | News/events | B notifications | — | Target changed departures, keep external transport opt-in | EXTEND | P2 | D08 | M | P,O VP | 4+
A01 | Fleet and hub administration | Staff types, tails and CEO hubs | Aircraft, airport and subfleet admin | B overview, A coverage | — | Preview assignment and cost impact before changes | EXTEND | P1 | F03,D04 | M | I,F VF,VS | 2
A02 | Route administration and import/export | Static routes, operational reports | Flight importer and export | A referenced-airport checks | — | Validate a small source fixture first, stage imports and diff changes later | EXTEND | P1 | D01 | M | I,D VS,VP | 2+
A03 | Pilot administration and staff permissions | Staff, scoped roles, CEO | Roles and permissions | B admin tools | — | Keep default-deny and test scopes for new writes | RETAIN | P0 | I | S | P VP | 1
A04 | Financial settings and administration | Rules, ledger and reports | Expense and finance controllers | SE fee options | F | Audit effective prices and protect prior reports | EXTEND | P1 | E11,R04 | M | E VE | 4
A05 | NOTAMs and announcements | Site news, events, airspace rules | News | S NOTAMs | — | Add scoped, expiring simulation notices if needed | EXTEND | P2 | D04 | M | P VP | 4+
A06 | Discord integration | Bot, webhook, staging gate | PIREP webhook broadcasts | B custom webhooks | — | Require separate credentials, privacy review and explicit enablement | DEFER | P3 | A03 | M | O VP | 5+
A07 | Administrative reporting | Staff overview, network dashboard | Admin dashboard and finance | B statistics | — | Add unserved departures, denied loads and settlement exceptions | EXTEND | P2 | E09,Q01 | M | U,E VT,VE | 4+
U01 | Fleet and subfleet navigation | Fleet and tail drill-down | Aircraft and subfleet admin | B grouped detail | — | Place configuration, location and next availability beside each tail | EXTEND | P1 | F03 | M | U VF | 2
U02 | Airport and hub information | Stations and guides | Airport detail | B hubs, A coverage | — | Distinguish catalog, served stations and bases, show departures | EXTEND | P1 | D04 | S | U,I VT | 2
U03 | Operational maps and tracking | Live positions, cargo lanes | ACARS map | B flight maps, T livemap | — | Preserve flight truth, label schedule overlays separately | RETAIN | P0 | D07 | S | U,O VT | 1
U04 | Reports and settings workflows | Staff groups, cash cards | Finance and admin forms | T navigation | — | Link totals to evidence and show effective scope before save | EXTEND | P2 | E11 | M | U,E VE | 4
U05 | Theme replacement for parity | Existing JS bundle | Blade layouts | T skin | — | No operating benefit from porting a second frontend | EXCLUDE | P4 | — | L | U VT | —

## Persistence and future compatibility

These rows describe proposals. A v7 field or a Disposable event is a nearby
concept only. Neither is evidence of a persistent passenger market or an
autonomous schedule.

ID | Capability and operating purpose | PAC | v7 | Disposable | Fusion | Gap and recommendation | Disposition | Priority | Depends | Effort | Ref | Phase
---|---|---|---|---|---|---|---|---|---|---|---|---
Q01 | Persistent origin–destination demand | Freight inventory | Flight load factor | — | — | Track waiting and served cohorts over successive departures | NEW | P2 | D09 | L | C VL | 5
Q02 | Direction, season and cabin mix | Directional cargo | Schedule dates, fare counts | — | F | Generate independently by direction, period and cabin | NEW | P2 | Q01 | L | C VS,VR | 5
Q03 | Willingness to pay | Freight pricing | Fare price and variance on load | — | F | Test price bands and refusals against repeatable scenarios | DEFER | P3 | Q02,R01 | L | E VL,VR | 5+
Q04 | Frequency and allocation across departures | Competing freight claims | Flight capacity | — | — | Conserve one pool and avoid duplicating demand when adding service | NEW | P2 | Q01,D02 | L | C,D VS | 5
Q05 | Expiry and spill | Time-limited jobs | Flight date interval | — | — | Track unserved counts and reasons after cutoff | NEW | P2 | Q01 | M | C VS | 5
Q06 | Connections and through itineraries | Multi-leg shipments | Route leg metadata | — | — | Reserve both legs atomically and enforce transfer time | DEFER | P3 | Q04 | XL | C,D VS | 5+
Q07 | Missed connection and reaccommodation | Cargo recovery | Bid removal | — | F | Process disruption once, release unused leg, rebook or refund | DEFER | P3 | Q06,D08 | XL | C,D VS | 5+
Q08 | Automated scheduled passenger service | System ferry records | Pilot ACARS and PIREPs | S assignments only | — | Reassess issue 173, preserve human priority and distinct records | DEFER | P3 | D06,R08,X04 | XL | O,D VS,VP | 6+
Q09 | Background attribution and operational history | Separate system records | Pilot reports | — | — | Keep system actions out of human flight time and awards | RETAIN | P0 | F02 | S | O,P VP | 1
Q10 | Automatic airport pruning | Local catalog | Airports | A cleanup and restore | — | Validate missing coverage, never remove history to match a timetable | EXCLUDE | P4 | I | M | I VS | —

## How to use the comparison

- **For pilots**, availability, a reliable bid, a consistent release and clear
  block reasons determine whether a flight can be flown. Keep the familiar
  board → bid → briefing → ACARS flow. A compact list and a detail view serve
  different decisions. Preserve a pilot's search when inspecting a tail.
- **For management**, effective dates, previewing exceptions and tracing each
  total to accepted evidence matter more than adding dozens of tariffs. Group
  shared defaults by fleet, isolate exceptions and show affected departures
  before saving. This limits weekly administration and makes disputes auditable.
- **For maintainers**, first stabilize the existing claim and filing paths.
  An extra reservation engine, a second financial ledger or synchronous
  external data dependency would increase merge and recovery work. Keep the
  current ACARS contract, review upstream fixes separately, and require
  operational evidence before adding a new input.
- **For authenticity**, measure where a service actually moved people and
  aircraft. A second frequency must draw from the same demand. Defer
  optimization and automation until manual disruptions and reversals conserve
  capacity and money. Distinguish unverified module rules from approved policy.
