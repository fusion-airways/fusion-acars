# Passenger operations concept

**Phase 2 covers the human operational path.** The [round trip](DEMONSTRATION_SCENARIO.md)
uses a real booking transaction, a dated service snapshot, a persistent
aircraft and synthetic recorder data. The [fleet](FLEET_MANAGEMENT.md)
and [schedule](SCHEDULED_SERVICES.md) guides describe current behavior.
The [matrix](FEATURE_COMPARISON.md) identifies the verified subset.

A pilot reserves the departure and aircraft. A future cabin layout can be
effective for the assigned asset, with seats, products, demand, customer
itineraries, manifests, bags and belly freight tied to the appropriate
departure and release revision. Changing a pilot must never sell, remove
or reprice a seat. These commercial concepts, MEL and automated operations
remain proposals. No ticket or freight revenue accrues on the human demo.

## Decisions and operating boundaries

- Give management a timetable with numbered legs, origin, destination, local
  time zone, operating days and validity. Resolve each occurrence to UTC once
  and retain the service date. Identify a departure independently of a displayed
  flight number, assigned pilot or aircraft. Decide daylight-saving gaps and
  duplicate wall times explicitly. Test overnight returns and schedule changes.
- Keep PAC's stable aircraft ID as the link for ownership, position, time,
  cycles, write-ups, bookings and history. A registration may change. A type
  defines shared limits. A variant identifies meaningful performance differences.
  A subfleet groups compatible tails for scheduling and commercial defaults.
  A dated cabin layout on the assigned aircraft determines usable seats.
  A simulator profile links an approved addon version to its weight assumptions.
  Changing addons must never create capacity.
- Start with one tested type, one layout, one cabin, one price and direct
  services. Verify dry operating mass, seats, crew assumptions, hold volume,
  ZFW, takeoff, landing, fuel and balance limits against permitted references.
  Capture units, source, version and rounding. A freighter type with a passenger
  label is insufficient. Staff should see missing inputs before publishing.
- Build on `app.commit_booking` and `app.remove_booking`. One pilot can claim
  one eligible departure and available tail together under the current writer
  transaction. Recheck origin, time overlap, maintenance, qualification and
  aircraft status. A bid cancellation releases the pilot claim. Only an explicit
  service cancellation displaces passengers. Hold an unavailable aircraft
  until authorized return to service. Preserve the human recorder, communications,
  position updates and review path.

## Seats, prices and demand

Physical cabin capacity and fare products answer different questions. Multiple
products can draw from the same seats. Apply operator defaults, applicable
subfleet terms and explicit dated route overrides with a single precedence
order. Reject contradictory rules. Retain currency, class, unit price, taxes
if later supported, allowance and rule revision at acceptance. Price changes
apply prospectively. Require a preview of affected services and staff audit.
Existing Fusion fare logic is unknown. Obtain examples before choosing rules.

For an initial dispatch exercise use bounded synthetic counts. For the proposed
living airline, generate waiting groups for an ordered origin and destination,
travel window, cabin preference, quantity and maximum acceptable price.
Calibrate weekday and seasonal factors separately per direction. Avoid real
passenger identities. Record the generation period and scenario seed so a
restart cannot add the same group twice.

Rank eligible departures by departure window, price and elapsed time, with a
stable tie break. Allocate from one waiting pool under a capacity check. A
hold counts against availability and expires exactly once. Record the reason
for a lost sale, such as no seats, price, connection or time. Preserve
cancellations separately from demand that expired without a sale.

**Illustrative acceptance case.** A market has 100 willing people, two
departures with 60 seats each and no other constraints. If the first carries
60, only 40 remain for the second. If 10 released seats return to the pool
before cutoff, the second may carry 50. A third departure creates no additional
customers by itself. Reverse-direction demand is independent. After any
retry, generated people must equal waiting, held, confirmed, travelling,
completed and lost counts summed across mutually exclusive states.

Later, evaluate feasible connections as one itinerary with time-zone-aware
minimum transfers. Hold seats on all legs together. A transfer is one customer
and two boarded segments. A missed connection releases the unused segment,
then offers a feasible replacement or applies a documented refund policy.
Retain completed segments, record the incremental cost and avoid counting
the original through fare twice. Defer this until direct disruption cases
reconcile.

## From reservation to release

1. Keep passenger inventory separate from the human bid. At cutoff reconcile
   confirmed, no-show, denied and boarded totals by cabin. An aircraft swap
   requires a fresh fit check and an explicit disposition for displaced seats.
2. Freeze a versioned manifest with anonymous group counts, cabin, bags and
   weights, residual belly freight, tail, departure, fare reference and release
   revision. Commercial and operations staff can reconcile the same totals.
   Pilots need the loads, limits and exceptions, without personal records.
3. Calculate payload as boarded passenger mass plus loaded bags plus freight.
   Check seats per cabin, hold mass and volume, distribution, zero-fuel mass,
   planned takeoff and landing mass independently. Remove optional freight
   or resolve the load explicitly if a limit fails. Never silently discard
   a confirmed group. Compare the plan with the chosen simulator profile.
4. Use existing planning, release and signature checks. A change of tail,
   load, route or relevant maintenance restriction invalidates the affected
   release. Recheck at start. Retain the actual flight track and PIREP review.
   Simulator compatibility requires recorded tests against named versions.

## Settlement, recovery and future automation

Recognize carried revenue on the approved segment under a stated policy.
Link booked value, adjustments, flown value and any refund to the immutable
manifest and accepted flight. Reuse PAC's existing flight economics, effects
guard, ledger and statements. Distinguish an expense recognized in a flight
result from an additional ledger entry. Report fuel, crew, maintenance,
handling, landing and ownership separately. Reconcile a reserve against actual
repair bills before charging both. Reverse corrections with linked entries.
Preserve pilot pay rules separately from company operating costs.

Show contribution by direction, aircraft and service date before allocating
network overhead. Report load factor against usable seats, revenue per
available seat-distance, spilled demand, completion rate, delayed connections
and incremental recovery cost. A lightly loaded leg might support profitable
connections. Evaluate that effect on the itinerary and avoid double counting.

[Issue 173](https://github.com/joemcf09/pac-acars/issues/173) remains a design
constraint as recorded in [Phase 0](PHASE_0_ASSESSMENT.md). Any later system
service must respect human priority, claim the same departure and aircraft,
observe elapsed time, and apply location, utilization and money only once.
Use separate system records and internal-only messages. No synthetic founder,
pilot credit, public network presence or invented telemetry. Test a simultaneous
human claim, crash during settlement and replay before considering expansion.

Keep existing write-ups, checks and AOG holds. A possible MEL extension
requires owner-provided scope, time limits, combined restrictions, allowed
actions and sign-off examples. No real-world airworthiness decision is
implied. No shared interface with either Fusion phpVMS module is assumed.

## Design influences and review gate

The [source register](REFERENCE_PLATFORMS.md) identifies the v7 fare override,
bid and briefing paths that motivated explicit precedence, combined payload and
separate customer capacity. Basic's grouped detail and Theme's compact flight
list suggest keeping search context while inspecting a tail. Special's event
expenses and time-limited maintenance highlight the need for reconciliation
and predictable downtime. PAC already has the operational history and control
points needed for a first human trial.

Before the next phase, request an approved aircraft and addon, one pair of
airports, an example timetable, initial financial policy and authority for
configuration changes. Subsequent acceptance should cover concurrent claims,
schedule edits, swap to a smaller cabin, expired holds, cancellation, rejected
and resubmitted reports, restart during filing and an accounting replay.
