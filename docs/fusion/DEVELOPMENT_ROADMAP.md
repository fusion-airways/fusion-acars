# Fusion Airways development roadmap

**Owner review draft, 15 December 2026.** Phases 0 and 1 are merged.
Phase 2 is implemented for offline review. Later phases remain proposals. The [assessment](PHASE_0_ASSESSMENT.md) records
observations and unresolved checks at the common baseline. Use the
[upstream strategy](UPSTREAM_STRATEGY.md) before each increment.

## Inherited release gates

Review [evidence](PHASE_1_IMPLEMENTATION.md), the
[configuration](AIRLINE_CONFIGURATION.md), [comparison](FEATURE_COMPARISON.md)
and [operational concept](PASSENGER_OPERATIONS_CONCEPT.md). Accept or revise
the CLI-only bootstrap, private runtime location, placeholder numbering,
opening terms and disabled-service boundary. Keep deployment closed while
the smoke, readiness, rights and operator-specific client issues remain.
Rerun both CI groups on each accepted upstream change.

## Phase 2 acceptance and proposed next decision

Review the [implementation and results](PHASE_2_IMPLEMENTATION.md) and
repeat the [isolated round trip](DEMONSTRATION_SCENARIO.md). Confirm the
B738P reference and provisional assumptions, single-group eligibility,
one live aircraft hold, publication and revision rules, restrictions on
starts, release and restart recovery. Human PIREP filing and movement are
already exercised here. The commercial closeout below remains future work.

Before Phase 3, approve a single cabin and effective layout version,
seat and mass limits, bag assumptions, a distinct customer inventory and
release revision rules. Decide how to test addon weights and how cancellation
will affect customers. Keep revenue, MEL, automation and deployment under
separate decisions. Recheck [issue 173](https://github.com/joemcf09/pac-acars/issues/173)
before any change to system records or booking priority.

## Original Phase 0 proposal retained for traceability

Approve an **opt-in independent installation** before passenger work. Decide who
provisions the first administrator, the display name, pilot and flight prefixes,
base and approved contact and artwork. Keep filing code, radio callsign and
external station assignments distinct and unconfigured until approved. A local
test label conveys no right to use an external code.

1. First reproduce the default and alternative installations in isolated tests.
   Cover `app.prepare_database`, `va.migrate`, `auth.setup`, `va.next_pilot_id`,
   `va.site`, `app.load_profile` and the startup path in `static/app/11-boot.js`.
   Confirm the observed nested database wait and document or fix it in a separate,
   focused change with a repeatable cold-start check.
2. Introduce just enough explicit installation configuration at current loading
   and seeding points for a synthetic founder, base and a minimal empty airline.
   Distinguish a deliberately empty fleet or timetable from a missing setting.
   Require explicit safe values for Fusion. Prevent fallback to PAC people, news,
   events, aircraft, routes, hubs, account-linked IDs, live links and network
   workers. Preserve existing installations and the upstream default path.
   Review `app.py` resource initialization, `hubs.load/apply`, `va.init/migrate`,
   `mission_worker._run_once` and `app.py` startup together.
3. Prove first setup on loopback, authorized staff access, ordinary pilot denial
   and repeat startup without reseeding or changing IDs. Check new applications,
   fresh and populated databases, and zero external traffic. Report remaining
   branded surfaces explicitly. Do not expose the app while first setup is open.

Deliver this as small, independently tested commits. No new passenger schema,
desktop packaging, real service enrollment or data migration belongs in the first
increment. Stop for review with both CI groups, prior failures and new results.

## Proposed delivery sequence

| Phase | Change after approval | Evidence required to advance |
|---|---|---|
| 0. Baseline | Inventory, isolated installation, inherited tests, risks, owner review. | Recorded SHA and results, no application edits. Owner accepts open findings or requests more investigation. |
| 1. Independence | Opt-in profile, reference separation, secure local bootstrap, empty views, integration safeguards and static comparison. Defer full client and document branding. | Cold and repeat start, no cross-operator settings, smoke and browser checks, review of outbound URLs and asset rights. |
| 2. Human-operated service | A single approved aircraft type, persistent tail, two stations, one dated sector and return, explicit times and operating days. Use current SQLite claim and release logic. | Two pilots cannot take the same departure or tail. Cancellation frees both. Next day is independent. Arrival determines the return tail's availability. Test overnight dates and disruption. |
| 3. Passenger dispatch | Single cabin, one fare, capped synthetic reservations, boarded manifest, bags, usable payload and reviewed performance inputs. Branch the existing dispatch and signature paths by service type. | No overselling, no freight entries for passengers. Capacity, mass and release revision checks pass. Booking, cancellation, rebooking and charter regressions are covered. |
| 4. MVP closeout | File human flights using the existing recorder and review flow. Settle fare revenue and costs, tail movement, maintenance, pilot pay and reporting. | Demonstrate a full return trip, retry, rejected report and diversion. Reconcile balances and utilization once. Owner accepts offline demo, then separately verifies each intended simulator/client combination. |
| 5. Commercial depth and maintenance | Review fare rules, sustained demand, connection protection and disruption economics. Evaluate MEL policy against existing defects and grounding rules. | Owner-approved requirements and independent provenance, synthetic lifecycle and reconciliation tests. Review dispatch eligibility separately before expanding the fleet. |
| 6. Optional continuous operation | Reassess upstream issue 173 and accepted PAC work. Consider automated services only under a new mandate. | Human priority, shared reservations, separate records, real-time state, internal-only ACARS and replay-safe accounting proven in isolation before any operational decision. |

Phases 2–4 together define the proposed passenger MVP. The sequence assumes
single-leg direct travel and synthetic demand. Connections, dynamic fares,
automated crews and full MEL parity can wait. A basic maintenance hold cannot wait.

## Future phpVMS boundaries

Phase 0 used the owner's description only. Phase 1 added a static assessment
of [v7.0.13 and four Disposable repositories](REFERENCE_PLATFORMS.md).
Fusion's own modules remain unavailable. Request permitted source snapshots
and synthetic decisions before evaluating their behavior or any import.

- **Fares.** Establish effective dates, market and cabin, currency, amount,
  conditions and refunds as business requirements. Price a dated departure,
  preserve the accepted amount with the reservation, then reconcile carried
  passengers and cancellations through `app.build_pirep`,
  `economics.flight_economics` and `company.statements`. Changing tomorrow's
  price must leave yesterday's closed totals unchanged.
- **MEL.** Establish applicable type and tail, item reference, restrictions,
  expiry and sign-off permissions. Evaluate at claim and release, using
  `va.create_item`, `blocking_airframe_writeup`, `enforce_overdue`,
  `clear_item` and `heavy_check.dispatch_problem`. Test an expiry between
  reservation and dispatch. Keep an audit trail for authorized simulation
  decisions. These are proposed software boundaries only.

No compatibility with the existing phpVMS implementations has been demonstrated.
