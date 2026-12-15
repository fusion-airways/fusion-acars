# Passenger fleet management

Use **Staff → Schedule** in a Fusion installation. A new operator sees the
reference type but starts with no active passenger variant, group or aircraft.
Only full staff can change this configuration. All examples are for simulation.

## Configure a fleet

1. In **Passenger variant**, review the weight set, select Active and save.
   The catalog key `B738P` denotes this internal passenger variant. The ICAO
   aircraft type and SimBrief family code are `B738`. The existing `B738F`
   freighter keeps its own limits. The generic type editor cannot replace
   or retire this reserved reference.
2. Leave the simulator profile empty unless the operator has reviewed a
   specific combination. Enter platform, developer, model, addon version
   and weight assumptions together. The SimBrief reference is optional.
   Clear all fields to remove the association. There is one association per
   variant. Staff entry carries no technical validation or simulator approval.
3. In **Subfleets & aircraft**, give the group a unique code, display name,
   optional notes and active flag. Its members share this variant. Edit by
   code. A service selects a single group, so a different group of the same
   type does not qualify.
4. Add an owned aircraft with a unique registration, group and initial
   airport from the catalog. This administrative entry makes no acquisition
   posting. Use **Reassign** on a free aircraft to change group. No implicit
   relocation, sale or utilization reset occurs. Use existing Fleet controls
   for registration changes, custody and maintenance. Review active
   reservations first. Do not delete and recreate an aircraft to rename it.
5. Open [Services](SCHEDULED_SERVICES.md) to define eligible flights. Disabling
   a variant or group prevents publication, new reservations and fresh starts.
   Resolve a held aircraft explicitly. Previously filed flights retain the
   service, group and registration at filing.

## Reference and assumptions

[Boeing 737 Next-Generation Airplane Characteristics for Airport Planning,
D6-58325-7, revision C, October 2025, section 2.1.3](https://www.boeing.com/content/dam/boeing/v2/airports/acaps/737NG_REV_C.pdf#page=25)
provides the 737-800 / -800W passenger design characteristics. The selected
high-weight column is a planning reference. Individual equipped weights vary.

Characteristic | Reference
---|---:
Operating empty weight (OEW) | 91,300 lb
Maximum zero fuel weight (MZFW) | 138,300 lb
Maximum takeoff weight (MTOW) | 174,200 lb
Maximum landing weight (MLW) | 146,300 lb
Maximum structural payload | 47,000 lb
Usable fuel | 46,062 lb / 6,875 US gal

The payload figure is also MZFW less the reference OEW. Fuel, loading,
landing and runway constraints can reduce practical payload. No seats,
passenger load or operational fuel calculation is derived from it.

The following values are **provisional scenario inputs chosen for this
demonstration**. Service creation screens great-circle distance at 2,000 nm
and both catalog runway lengths at 7,000 ft. Generic display and simulation
fields use 440 kt true airspeed and 5,500 lb/h. These values are unsuitable for
real operations or determining takeoff performance, reserves or dispatch
legality. No addon, livery, performance file or Boeing document is bundled.

## Identity and availability

The static variant lives in `scheduled.VARIANT` and is merged into Fusion's
existing fleet catalog once at startup. Version new performance references
before changing historical assumptions. Operational activation and an optional
profile are stored separately. The group is a nullable column on the **existing**
airframe. Its immutable `asset_id` ties together PIREPs, movement, cycles,
maintenance and registration history. No cabin or customer records are created.

The board checks physical position, registration, group, ownership period,
custody, current reservations, heavy checks, A-check hours, grounding or
overdue defects and open AOG cases. The writer repeats these checks on claim
and start, allowing only the pilot's own hold on start. A blocking write-up
during a hold keeps the aircraft in maintenance after release. Clear it through
the normal maintenance process. A wet lease is ineligible for these human
services. No MEL policy or automated substitution was added.

The inherited planner can use company and personal SimBrief airframes. The
scheduled path deliberately uses only a signed sector summary. The optional
profile does not alter the recorder protocol, select a simulator automatically,
submit an OFP, import an addon configuration or establish weight compatibility.
Validate the exact simulator, client, plugins and aircraft version separately.
