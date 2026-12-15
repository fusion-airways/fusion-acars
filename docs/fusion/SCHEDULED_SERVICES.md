# Scheduled passenger services

## Staff procedure

Start with an active [variant and subfleet](FLEET_MANAGEMENT.md). In **Staff →
Schedule → Services**, enter a stable service ID, flight number, two catalog
airports, both local clocks and IANA zones, local arrival date offset, operating
weekdays and effective dates. Choose the eligible group and enable Active.
Save, then **Publish**. Use **Dated departures** to check the actual result.

- Weekdays follow the origin's local date, Monday through Sunday. The first
  and optional last date are inclusive. Arrival offset uses the service date
  as day zero, with −1, 0, +1 and +2 available across zones and date lines.
  Staff must verify the airport and zone pairing. The server validates the
  zone identifier and checks block time when publishing.
- Publication considers today in the origin zone and the next 27 days.
  Repeat it manually to extend the window. No background generator runs.
  Each occurrence gets a UUID, UTC epoch seconds and a frozen service
  definition with revision. A unique service and date pair prevents duplicate
  publication. Use different IDs for two occurrences with the same number
  on a single day.
- The server round-trips both possible UTC offsets through local time.
  A skipped or repeated wall clock, nonpositive elapsed time or block over
  24 hours rejects the entire publication transaction. Choose unambiguous
  times or split the effective period. Valid DST changes retain local times.
- **Edit** checks the revision before saving. A change applies to dates
  still unpublished. Deactivation stops publication and preserves all
  published flights. To replace an already published sector, cancel it
  explicitly and publish a new service ID for that date. A cancelled row
  cannot be revived by publishing again.
- **Set delay** adjusts an unclaimed departure by 0–1,440 minutes. Both
  scheduled instants remain intact. The board and release show the delay
  separately. **Cancel departure** closes an open flight or releases and
  closes a reserved flight atomically. **History** shows the operator,
  timestamp and registration when applicable. Started flights need resolution
  through ACARS. Staff cannot erase a linked PIREP through logbook deletion.

## Pilot procedure

1. Open **Flights** and filter by number, ICAO, subfleet, origin date or
   status. Check station, local clocks, UTC instants, delay and tail choices.
   Use **Refresh** after another pilot or dispatcher changes an assignment.
2. Select an eligible registration and **Reserve**. The pilot must be active
   with a passed or waived line check. Configured rank, type rating and pilot
   location rules apply. Aircraft station is mandatory. The board explains
   blocked options. A stale choice may be rejected at reservation.
3. Review the sector summary, aircraft and times in **Flights** or **My bids**.
   Use **Sign release**. It covers the simulated sector only. No approved
   operational flight plan, loadsheet, ticket or cargo dispatch is produced.
4. A configured human ACARS client follows the existing start, telemetry,
   completion and PIREP protocol. This phase verifies that path offline with
   a synthetic recording. Confirm the exact client and simulator separately.
   A fresh start checks the aircraft again. A grounded aircraft must stay
   on hold or be released for maintenance.
5. Before starting, **Release booking** to free the aircraft and reopen the
   departure. For reassignment, release and reserve an eligible replacement.
   Those are two transactions. Availability can change between them.
   After starting, finish or abort recording through ACARS first. Aborting
   leaves the reservation in place. A connected recorder can resume with the
   persisted booking identifier after a server restart.

## Authority and operating limits

`bookings` is the only active claim. Inside `BEGIN IMMEDIATE` the writer
reads the current departure, pilot and aircraft, compares the snapshot,
claims the tail and inserts the booking. The booking carries the departure
ID and stable asset ID. A unique expression index allows at most one live
claim per departure. Live Reserved and Started states derive from the hold
and release marker, with no independent assignment flag to repair.

A live booking excludes every other assignment of that pilot or aircraft,
even on non-overlapping future days. A filed sector still excludes intersecting
scheduled intervals for its pilot or asset, including delays. Adjacent intervals
are allowed. For repeatable offline acceptance the operator may fly early.
New claims and starts stop at the delayed scheduled arrival. Expired open
rows remain visible for staff reconciliation. The board reads published
history without pagination, suitable for this small scenario.

PIREP insertion, the existing once-only movement effects, departure closure,
release and event recording commit together. The logbook retains its inherited
outcome terminology. The board maps successful legs to Completed and preserves
Failed or Diverted outcomes. Review status remains distinct. The scheduled
record keeps the registration as flown even if the general logbook adopts a
new registration. No customer inventory or automated pilot shares a human
booking. See [implementation evidence](PHASE_2_IMPLEMENTATION.md).
