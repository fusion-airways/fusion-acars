"""Fusion's dated human services. The existing bookings table owns every live claim."""
from datetime import date, datetime, timedelta, timezone
import json
import re
import time
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import click
from flask import Blueprint, jsonify, request

import paperwork_release as releases
import va

UTC = timezone.utc
HORIZON = 28
TYPE = "B738P"
# Boeing D6-58325-7 Rev C, section 2.1.3, high-weight passenger column (not BCF).
# Range, runway, speed and consumption are scenario assumptions. See FLEET_MANAGEMENT.
VARIANT = dict(icao="B738", manufacturer="Boeing", model="737-800", name="Boeing 737-800 Passenger",
               role="Scheduled passenger", variant="Passenger · 174200 lb", simbrief_type="B738",
               oew_lbs=91300, mzfw_lbs=138300, mtow_lbs=174200, mlw_lbs=146300, max_payload_lbs=47000,
               fuel_capacity_lbs=46062, range_nm=2000, min_rwy_ft=7000, cruise_ktas=440,
               fuel_burn_pph=5500, engines="2 × turbofan", sim="", registrations=[],
               description="Passenger reference only. Provisional simulation assumptions, no commercial loads.",
               weights_source="Boeing D6-58325-7 Rev C, 2.1.3")


def migrate(con):
    import fleet_market
    fleet_market.migrate(con)
    if "subfleet" not in {r[1] for r in con.execute("PRAGMA table_info(airframes)")}:
        con.execute("ALTER TABLE airframes ADD COLUMN subfleet TEXT")
    con.execute("""CREATE TABLE IF NOT EXISTS passenger_variants (
        code TEXT PRIMARY KEY, active INTEGER NOT NULL, profile TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS subfleets (
        code TEXT PRIMARY KEY, name TEXT NOT NULL, variant TEXT NOT NULL, active INTEGER NOT NULL, notes TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS scheduled_services (
        id TEXT PRIMARY KEY, revision INTEGER NOT NULL, definition TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS departures (
        id TEXT PRIMARY KEY, service TEXT NOT NULL, service_date TEXT NOT NULL, revision INTEGER NOT NULL,
        schedule TEXT NOT NULL, dep_utc INTEGER NOT NULL, arr_utc INTEGER NOT NULL,
        delay_min INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'Open',
        pirep_id INTEGER UNIQUE, pilot_id TEXT, asset_id TEXT, registration TEXT,
        UNIQUE(service, service_date), CHECK(arr_utc > dep_utc))""")
    con.execute("CREATE INDEX IF NOT EXISTS departures_by_time ON departures(dep_utc)")
    con.execute("""CREATE UNIQUE INDEX IF NOT EXISTS booking_departure
                   ON bookings(json_extract(data,'$.departure_id')) WHERE json_valid(data)""")
    con.execute("""CREATE TABLE IF NOT EXISTS departure_events (
        id INTEGER PRIMARY KEY, departure_id TEXT NOT NULL, action TEXT NOT NULL,
        at REAL NOT NULL, actor TEXT NOT NULL, asset_id TEXT, registration TEXT)""")
    con.execute("CREATE INDEX IF NOT EXISTS events_by_departure ON departure_events(departure_id,id)")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def field(body, key, size=64, optional=False):
    value = body.get(key, "")
    require(isinstance(value, str) and (optional or value.strip()) and len(value) <= size
            and value.isprintable() and not re.search(r"[<>]", value), f"Invalid {key}.")
    return value.strip()


def code(body, key):
    value = field(body, key, 16).upper()
    require(re.fullmatch(r"[A-Z0-9][A-Z0-9-]*", value), f"Invalid {key}.")
    return value


def active(body):
    require(type(body.get("active")) is bool, "Choose active or inactive.")
    return body["active"]


def configure_variant(con, b):
    profile = {k: field(b, k, 120, True) for k in
               ("platform", "developer", "model", "version", "simbrief_ref", "weight_notes")}
    if any(profile.values()):
        require(all(profile[k] for k in ("platform", "developer", "model", "version", "weight_notes")),
                "Provide the platform, developer, model, version and weight assumptions together.")
    con.execute("""INSERT INTO passenger_variants VALUES (?,?,?)
                   ON CONFLICT(code) DO UPDATE SET active=excluded.active,profile=excluded.profile""",
                (TYPE, active(b), json.dumps(profile)))


def save_group(con, b):
    require(code(b, "variant") == TYPE and con.execute("SELECT 1 FROM passenger_variants WHERE code=?", (TYPE,)).fetchone(),
            "Configure the passenger variant first.")
    con.execute("""INSERT INTO subfleets VALUES (?,?,?,?,?) ON CONFLICT(code) DO UPDATE SET
                   name=excluded.name,active=excluded.active,notes=excluded.notes""",
                (code(b, "code"), field(b, "name"), TYPE, active(b), field(b, "notes", 240, True)))


def group(con, key):
    row = con.execute("""SELECT s.*,v.active AS enabled,v.profile FROM subfleets s
                         JOIN passenger_variants v ON v.code=s.variant WHERE s.code=?""", (key,)).fetchone()
    require(row, "Choose an existing subfleet.")
    return row


def assign(con, b, airports):
    """Join a new tail or reassign an unencumbered asset. No implicit movement."""
    reg, key = code(b, "reg"), code(b, "subfleet")
    require(len(reg) <= 10, "Registration is too long.")
    sub = group(con, key)
    require(sub["active"] and sub["enabled"], "Activate the variant and subfleet first.")
    row = con.execute("SELECT * FROM airframes WHERE reg=?", (reg,)).fetchone()
    if row:
        require(b.get("asset_id") == row["asset_id"] and row["type"] == sub["variant"],
                "Choose the current, compatible aircraft to change membership.")
        require(row["status"] in ("Available", "Stored") and not va.airframe_has_booking(con, reg)
                and not va.blocking_airframe_writeup(con, row["asset_id"]), "Aircraft is in custody.")
        con.execute("UPDATE airframes SET subfleet=? WHERE asset_id=?", (key, row["asset_id"]))
    else:
        require(not b.get("asset_id"), "Registration changed. Refresh the fleet.")
        station = code(b, "location")
        require(station in airports, "Unknown initial airport.")
        con.execute("""INSERT INTO airframes(reg,type,location,status,updated,subfleet,ownership)
                       VALUES (?,?,?,'Available',?,?,'owned')""", (reg, sub["variant"], station, time.time(), key))


def local_time(day, clock, zone):
    """Resolve only unambiguous local instants. Never silently shift a DST gap."""
    civil = datetime.combine(day, datetime.strptime(clock, "%H:%M").time())
    tz = ZoneInfo(zone)
    instants = {civil.replace(tzinfo=tz, fold=fold).astimezone(UTC) for fold in (0, 1)}
    valid = [t for t in instants if t.astimezone(tz).replace(tzinfo=None) == civil]
    require(len(valid) == 1, f"Nonexistent or ambiguous time {day} {clock} in {zone}. Revise the service.")
    return int(valid[0].timestamp())


def times(s, day):
    dep = local_time(day, s["departure"], s["origin_zone"])
    arr = local_time(day + timedelta(days=s["arrival_day"]), s["arrival"], s["destination_zone"])
    require(0 < arr - dep <= 24 * 3600, "Check arrival date and zones. Block time must be positive and at most 24 hours.")
    return dep, arr


def save_service(con, b, g):
    key = code(b, "id")
    s = {k: code(b, k) for k in ("number", "origin", "destination", "subfleet")}
    require(re.fullmatch(r"[A-Z0-9]{2,5}[0-9]{1,5}", s["number"]), "Enter a flight number with prefix and digits.")
    group(con, s["subfleet"])
    o, d = (g["airport_obj"](s[k]) for k in ("origin", "destination"))
    require(o and d and o != d, "Choose two distinct catalog airports.")
    require(g["gc_distance_nm"](o["lat"], o["lon"], d["lat"], d["lon"]) <= VARIANT["range_nm"],
            "Outside the provisional variant range.")
    require(all((a["rwy_ft"] or 0) >= VARIANT["min_rwy_ft"] for a in (o, d)), "Check provisional runway limits.")
    for k in ("origin_zone", "destination_zone"):
        s[k] = field(b, k)
        try:
            ZoneInfo(s[k])
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Use an IANA time zone such as America/New_York.") from None
    for k in ("departure", "arrival"):
        s[k] = field(b, k, 5)
        require(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", s[k]), "Use 24-hour HH:MM.")
    offset = b.get("arrival_day")
    days = b.get("days")
    require(type(offset) is int and offset in (-1, 0, 1, 2), "Invalid arrival day offset.")
    require(isinstance(days, list) and days and all(type(x) is int and 1 <= x <= 7 for x in days),
            "Choose operating days from Monday (1) to Sunday (7).")
    start = date.fromisoformat(field(b, "start", 10))
    end = field(b, "end", 10, True)
    if end:
        end = date.fromisoformat(end).isoformat()
    require(not end or start.isoformat() <= end, "End date precedes start.")
    s.update(classification="Scheduled passenger", start=start.isoformat(), end=end,
             days=sorted(set(days)), arrival_day=offset, active=active(b))
    old = con.execute("SELECT revision FROM scheduled_services WHERE id=?", (key,)).fetchone()
    rev = old[0] if old else 0
    require(type(b.get("revision", 0)) is int and b.get("revision", 0) == rev, "Service already exists or changed. Refresh before editing.")
    con.execute("""INSERT INTO scheduled_services VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET
                   revision=excluded.revision,definition=excluded.definition""", (key, rev + 1, json.dumps(s)))


def event(con, dep, action, actor, booking=None):
    b = booking or {}
    con.execute("""INSERT INTO departure_events(departure_id,action,at,actor,asset_id,registration)
                   VALUES (?,?,?,?,?,?)""", (dep, action, time.time(), actor, b.get("asset_id"), b.get("airframe")))


def publish(con, key, actor, today=None):
    row = con.execute("SELECT * FROM scheduled_services WHERE id=?", (key,)).fetchone()
    require(row, "Service not found.")
    s = json.loads(row["definition"])
    require(s["active"], "Service is inactive.")
    sub = group(con, s["subfleet"])
    require(sub["active"] and sub["enabled"], "Inactive subfleet or variant.")
    today = today or datetime.now(ZoneInfo(s["origin_zone"])).date()
    count = 0
    for i in range(HORIZON):
        day = today + timedelta(days=i)
        if (day.isoweekday() not in s["days"] or str(day) < s["start"]
                or (s["end"] and str(day) > s["end"])):
            continue
        if con.execute("SELECT 1 FROM departures WHERE service=? AND service_date=?", (key, str(day))).fetchone():
            continue
        dep, arr = times(s, day)
        uid = uuid4().hex
        con.execute("""INSERT INTO departures(id,service,service_date,revision,schedule,dep_utc,arr_utc)
                       VALUES (?,?,?,?,?,?,?)""", (uid, key, str(day), row["revision"], row["definition"], dep, arr))
        event(con, uid, "Published", actor)
        count += 1
    return count


def departure(con, uid):
    row = con.execute("SELECT * FROM departures WHERE id=?", (uid,)).fetchone()
    require(row, "Departure not found.")
    return dict(row) | {"schedule": json.loads(row["schedule"])}


def holding(con, uid):
    return con.execute("""SELECT * FROM bookings WHERE json_valid(data)
                          AND json_extract(data,'$.departure_id')=?""", (uid,)).fetchone()


def change_departure(con, uid, b, actor, g):
    dep = departure(con, uid)
    row = holding(con, uid)
    if b.get("action") == "cancel":
        if dep["status"] == "Cancelled":
            return
        require(dep["status"] == "Open", "The flight is already closed.")
        if row:
            booking = g["BookingSnapshot"](row)
            require(not releases.started(booking), "Flight started. Resolve it through ACARS first.")
            g["remove_booking"](con, row["pilot_id"], booking, canceled=True)
        con.execute("UPDATE departures SET status='Cancelled' WHERE id=?", (uid,))
        event(con, uid, "Cancelled", actor)
    else:
        minutes = b.get("delay_min")
        require(b.get("action") == "delay" and type(minutes) is int and 0 <= minutes <= 1440,
                "Specify a delay of 0 to 1440 minutes.")
        require(not row and dep["status"] == "Open", "Only unclaimed open departures can be delayed.")
        con.execute("UPDATE departures SET delay_min=? WHERE id=?", (minutes, uid))
        event(con, uid, f"Delay {minutes} min", actor)


def mission(dep, g):
    s = dep["schedule"]
    o, d = (g["airport_obj"](s[k]) for k in ("origin", "destination"))
    return dict(id="SVC-" + dep["id"], category=s["classification"], priority="Normal",
                title=f'{s["number"]} · {s["origin"]} to {s["destination"]}', origin=o, destination=d,
                aircraft=[TYPE], types_only=True, reward=0, payload_lbs=0, cargo="None",
                target_block_min=(dep["arr_utc"] - dep["dep_utc"]) // 60,
                distance_nm=round(g["gc_distance_nm"](o["lat"], o["lon"], d["lat"], d["lon"])))


def pilot_problem(con, pid, dep, rules):
    pilot = con.execute("SELECT * FROM pilots WHERE id=?", (pid,)).fetchone()
    if not pilot or pilot["status"] != "Active" or pilot["checkride"] not in ("Passed", "Waived"):
        return "Active pilot with a passed or waived line check required."
    if rules.get("enforce_pilot_location", True) and va.pilot_location(pid, con) != dep["schedule"]["origin"]:
        return "Pilot is not at the origin."
    if rules.get("require_type_ratings") and va.rating_family(TYPE) not in va.type_ratings(pid):
        return "Type rating required."
    if rules.get("enforce_ranks") and TYPE not in va.career(pid, con)["unlocked"]:
        return "Rank not eligible."
    if dep["status"] != "Open":
        return "Departure is closed."
    if dep["arr_utc"] + 60 * dep["delay_min"] <= time.time():
        return "Scheduled arrival has passed."
    sub = group(con, dep["schedule"]["subfleet"])
    if not sub["active"] or not sub["enabled"]:
        return "Subfleet or variant is inactive."


def aircraft_problem(con, frame, dep, m, pid, starting=False):
    import aog
    if not frame or frame["type"] != TYPE or frame["subfleet"] != dep["schedule"]["subfleet"]:
        return "Aircraft is outside the eligible subfleet."
    reg, asset = frame["reg"], frame["asset_id"]
    if starting:
        if frame["status"] != "Booked":
            return "The aircraft is no longer held for this flight."
        # Evaluate dispatchability after excluding the caller's own hold.
        frame = dict(frame, status="Available")
    elif va.airframe_has_booking(con, reg):
        return "Aircraft is already booked."
    why = va.booking_airframe_problem(frame, m, TYPE, reg, {"enforce_airframes": True})
    if why:
        return why
    if (va.blocking_airframe_writeup(con, asset) or aog.open_case_for(con, reg)
            or frame["hours_since_check"] >= va.A_CHECK_HOURS):
        return "Maintenance restriction or overdue inspection."
    if frame.get("ownership") == "wet_lease" or (frame.get("lease_until") is not None and
            frame["lease_until"] < dep["arr_utc"] + dep["delay_min"] * 60):
        return "Lease does not cover this service."
    # A filed leg no longer holds a booking. Its scheduled interval still belongs to it.
    if con.execute("""SELECT 1 FROM departures WHERE pirep_id IS NOT NULL AND (asset_id=? OR pilot_id=?)
                      AND dep_utc+delay_min*60 < ? AND arr_utc+delay_min*60 > ?""",
                   (asset, pid, dep["arr_utc"] + 60 * dep["delay_min"], dep["dep_utc"] + 60 * dep["delay_min"])).fetchone():
        return "Conflicts with a flown sector."


def check_claim(con, pid, booking, rules, starting=False):
    """Run inside PAC's claim or start writer, after verifying the current booking on start."""
    dep = departure(con, booking["departure_id"])
    held = holding(con, dep["id"])
    require((held and held["pilot_id"] == pid) if starting else not held, "Departure is already held or changed.")
    require(booking["service"] == dep, "Departure changed. Refresh before booking.")
    row = con.execute("SELECT * FROM airframes WHERE asset_id=?", (booking["asset_id"],)).fetchone()
    require(row and row["reg"] == booking["airframe"], "Aircraft changed.")
    why = pilot_problem(con, pid, dep, rules) or aircraft_problem(con, dict(row), dep, booking["mission"], pid, starting)
    require(not why, why)
    event(con, dep["id"], "Started" if starting else "Reserved", pid, booking)


def finish(con, booking, pid, report_id, p):
    status = {"Diverted": "Diverted", "Failed": "Failed"}.get(p["status"], "Completed")
    changed = con.execute("""UPDATE departures SET status=?,pirep_id=?,pilot_id=?,asset_id=?,registration=?
                             WHERE id=? AND status='Open'""",
                          (status, report_id, pid, booking["asset_id"], booking["airframe"],
                           booking["departure_id"])).rowcount
    require(changed, "Departure already closed.")
    event(con, booking["departure_id"], status, pid, booking)


def board(con, pid, g, staff=False):
    rules = g["settings"]()
    own = con.execute("SELECT data FROM bookings WHERE pilot_id=?", (pid,)).fetchone()
    current = json.loads(own[0]) if own else None
    frames = [dict(r) for r in con.execute("SELECT * FROM airframes WHERE type=? ORDER BY reg", (TYPE,))]
    result = []
    for row in con.execute("SELECT * FROM departures ORDER BY dep_utc,service"):
        uid = row["id"]
        d = dict(row) | {"schedule": json.loads(row["schedule"])}
        held = holding(con, uid)
        if held:
            b = json.loads(held["data"])
            d.update(status="Started" if releases.started(b) else "Reserved", registration=b["airframe"],
                     pilot_id=held["pilot_id"], asset_id=b["asset_id"])
        if d["status"] == "Open":
            d["reason"] = "Release your current booking first." if current else pilot_problem(con, pid, d, rules)
            m = mission(d, g)
            d["choices"] = [dict(reg=f["reg"], reason=aircraft_problem(con, f, d, m, pid))
                            for f in frames if f["subfleet"] == d["schedule"]["subfleet"]]
        if staff:
            d["events"] = [dict(r) for r in con.execute(
                "SELECT * FROM departure_events WHERE departure_id=? ORDER BY id", (uid,))]
        else:
            d.pop("asset_id")
            d["mine"] = d.pop("pilot_id") == pid
        result.append(d)
    out = dict(departures=result, horizon=HORIZON, location=va.pilot_location(pid, con))
    if current and current.get("departure_id"):
        out["booking"] = dict(id=current["departure_id"], requested_at=current["requested_at"],
                              revision=releases.revision(current), signed=releases.valid_signature(current),
                              started=releases.started(current), release=current["dispatch"]["summary"])
    if staff:
        config = con.execute("SELECT active,profile FROM passenger_variants WHERE code=?", (TYPE,)).fetchone()
        out.update(variant=dict(VARIANT, code=TYPE, active=bool(config and config[0]),
                                profile=json.loads(config[1]) if config else {}),
                   groups=[dict(r) for r in con.execute("SELECT * FROM subfleets ORDER BY code")],
                   aircraft=[{k: f.get(k) for k in ("asset_id", "reg", "subfleet", "location", "status",
                                                    "ownership", "hours", "cycles")} for f in frames],
                   services=[dict(json.loads(r[2]), id=r[0], revision=r[1])
                             for r in con.execute("SELECT * FROM scheduled_services ORDER BY id")])
    return out


def reserve(g, uid, reg):
    with g["db"]() as con:
        dep = departure(con, uid)
        frame = con.execute("SELECT * FROM airframes WHERE reg=?", (reg,)).fetchone()
        require(frame, "Select an aircraft.")
    m = mission(dep, g)
    rules = g["settings"]()
    summary = dict(service_date=dep["service_date"], number=dep["schedule"]["number"], reg=reg,
                   origin=m["origin"]["icao"], destination=m["destination"]["icao"],
                   dep_utc=dep["dep_utc"], arr_utc=dep["arr_utc"], delay_min=dep["delay_min"],
                   subfleet=dep["schedule"]["subfleet"], variant=TYPE)
    booking = dict(departure_id=uid, service=dep, mission=m, aircraft=TYPE, airframe=reg,
                   asset_id=frame["asset_id"], requested_at=time.time(), flight_number=summary["number"],
                   ofp=None, dispatch=dict(version=2, summary=summary, shipments=[], dg=[]))
    require(not g["flight_zone"](m, None), "Route requires airspace review.")
    g["commit_booking"](booking, dict(frame), rules)


def demo(con, g, day, pilot):
    """Opt-in, one date only. Never repurpose an existing fleet or move an established pilot."""
    existing = con.execute("SELECT service_date FROM departures WHERE service='LAB-OUT'").fetchone()
    if existing:
        require(existing[0] == str(day) and con.execute(
            "SELECT 1 FROM departures WHERE service='LAB-BACK' AND service_date=?", (str(day),)).fetchone(),
                "This demonstration already has a different date or partial state.")
        return False
    for table in ("airframes", "passenger_variants", "scheduled_services", "departures", "bookings", "pireps"):
        require(not con.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone(), "Use a separate clean demonstration database.")
    require(con.execute("""UPDATE pilots SET location='KIAD' WHERE id=? AND status='Active'
                           AND checkride IN ('Passed','Waived') AND COALESCE(location,'') IN ('','KIAD')""",
                        (pilot,)).rowcount, "Choose an active, checked pilot at KIAD or without a station.")
    configure_variant(con, dict(active=True))
    save_group(con, dict(code="LAB", name="Simulation narrowbody", variant=TYPE, active=True, notes="Synthetic"))
    assign(con, dict(reg="TEST-738", location="KIAD", subfleet="LAB"), g["AIRPORTS"])
    east, central = "America/New_York", "America/Chicago"
    for key, num, orig, dest, tz1, tz2, dep, arr in [
            ("LAB-OUT", "DEV201", "KIAD", "KORD", east, central, "08:00", "09:15"),
            ("LAB-BACK", "DEV202", "KORD", "KIAD", central, east, "11:00", "14:00")]:
        save_service(con, dict(id=key, number=num, origin=orig, destination=dest, origin_zone=tz1,
                               destination_zone=tz2, departure=dep, arrival=arr, arrival_day=0, subfleet="LAB",
                               days=[day.isoweekday()], start=str(day), end=str(day), active=True), g)
        require(publish(con, key, pilot) == 1, "Choose a date inside both publication horizons.")
    return True


def register(app, g):
    bp = Blueprint("scheduled", __name__)

    @app.cli.command("init-round-trip")
    @click.option("--pilot-id", required=True)
    @click.option("--date", "day", help="Local service date, defaults to tomorrow at KIAD.")
    def initialize(pilot_id, day):
        try:
            target = date.fromisoformat(day) if day else datetime.now(ZoneInfo("America/New_York")).date() + timedelta(days=1)
            with g["db"]() as con:
                con.execute("BEGIN IMMEDIATE")
                created = demo(con, g, target, pilot_id.upper())
            click.echo(f"Synthetic round trip {target} " + ("created." if created else "already present."))
        except ValueError as e:
            raise click.ClickException(str(e)) from e

    @bp.errorhandler(ValueError)
    def conflict(exc):
        return jsonify(error=str(exc)), 409

    @bp.get("/api/departures")
    @bp.get("/api/staff/schedule")
    def listing():
        staff = request.path.startswith("/api/staff/")
        if staff and not g["auth"].is_staff():
            return jsonify(error="Staff only."), 403
        with g["db"]() as con:
            con.execute("BEGIN")
            return jsonify(board(con, va.current_pilot_id(), g, staff))

    @bp.post("/api/staff/schedule/<operation>")
    def edit(operation):
        if not g["auth"].is_staff():
            return jsonify(error="Staff only."), 403
        b = request.get_json()
        require(isinstance(b, dict), "Object expected.")
        actor = va.current_pilot_id()
        result = {"ok": True}
        with g["db"]() as con:
            con.execute("BEGIN IMMEDIATE")
            if operation == "variant":
                configure_variant(con, b)
            elif operation == "subfleet":
                save_group(con, b)
            elif operation == "aircraft":
                assign(con, b, g["AIRPORTS"])
            elif operation == "service":
                save_service(con, b, g)
            elif operation == "publish":
                result["published"] = publish(con, code(b, "id"), actor)
            elif operation == "departure":
                change_departure(con, field(b, "id"), b, actor, g)
            else:
                return jsonify(error="Unknown operation."), 404
        return jsonify(result)

    @bp.post("/api/departures/<uid>/reserve")
    @releases.serialized
    def book(uid):
        body = request.get_json()
        require(isinstance(body, dict), "Object expected.")
        reserve(g, uid, code(body, "reg"))
        return jsonify(ok=True)

    app.register_blueprint(bp)
