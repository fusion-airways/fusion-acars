"""Loopback-free isolated human ACARS fixtures. No simulator or airline credentials."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

import pytest
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="module")
def site():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(ROOT / "docs/fusion/examples/airline.json", tmp)
        os.environ.update(PAC_DATA_DIR=tmp, PAC_PROFILE="fusion", PAC_STAGING="1")
        import app as a
        assert a.DATA == Path(tmp)
        a.app.testing = True
        yield a


def command(a, *args):
    pw = secrets.token_urlsafe(18)
    r = a.app.test_cli_runner().invoke(args=list(args), input=pw + "\n" + pw + "\n")
    if r.exception:
        raise r.exception
    return pw


def client(a, pid):
    c = a.app.test_client()
    with c.session_transaction() as session:
        session["pid"] = pid
    return c


def post(c, url, body, status=200):
    r = c.post("/api/" + url, json=body)
    assert r.status_code == status, (url, r.status_code, r.json.get("error"))
    return r.json


def board(c):
    r = c.get("/api/departures")
    assert r.status_code == 200, r.json
    return r.json


def book(c, d, status=200, reg="TEST-738"):
    return post(c, "departures/" + d["id"] + "/reserve", dict(reg=reg), status)


def sign(c):
    b = board(c)["booking"]
    post(c, "dispatch/sign", dict(requested_at=b["requested_at"], revision=b["revision"], reviewed=True))
    return dict(requested_at=b["requested_at"], source="Synthetic ACARS")


def fly(c, minutes):
    from tracker import FlightRecorder, Telemetry
    body = sign(c)
    post(c, "acars/app/start", body)
    booking = c.get("/api/acars/app/hello").json["booking"]
    rec = FlightRecorder(booking)
    t = time.time()
    rec.oooi = {"out": t - minutes * 60 - 900, "off": t - minutes * 60 - 300, "on": t - 300, "in": t}
    rec.fuel.update(start=18000, out=18000, off=17500, on=7500, **{"in": 7300})
    rec.last = Telemetry(t, rec.dest["lat"], rec.dest["lon"], rec.dest["elev_ft"], 0, 0, 0, 0,
                         0, True, False, True, 7300, 125000, True, 0, 1)
    rec.landing = {"rate_fpm": -160, "g": 1.1}
    rec.phase = "ARRIVED"
    rec.distance_nm = booking["mission"]["distance_nm"]
    rec.max_alt = 32000
    rec.complete = True
    post(c, "acars/app/complete", dict(body, record=rec.export()))
    result = post(c, "pirep", {})
    assert result["economics"]["deferred"] and result["economics"]["revenue"] == 0
    assert result["departure_id"] == booking["departure_id"]
    post(c, "pirep", {}, 400)


def restart(a, status):
    script = """import app, sys, json
assert app.app.test_client().get('/up').status_code == 200
with app.db() as con:
    assert con.execute('pragma integrity_check').fetchone()[0]=='ok'
    if sys.argv[1]=='reserved':
        assert con.execute("SELECT count(*) FROM bookings").fetchone()[0]==1
        assert con.execute("SELECT status FROM airframes").fetchone()[0]=='Booked'
    else:
        assert con.execute("SELECT count(*) FROM departures WHERE status='Completed'").fetchone()[0]==2
        assert con.execute("SELECT count(*) FROM bookings").fetchone()[0]==0
        assert con.execute("SELECT count(*) FROM pireps").fetchone()[0]==2
        assert not app.va.backpay()
        assert not con.execute("SELECT 1 FROM wallet").fetchone()
"""
    subprocess.run([sys.executable, "-c", script, status], cwd=ROOT, check=True)


@pytest.fixture
def prepared(site, tmp_path, monkeypatch):
    a = site
    monkeypatch.setattr(a, "DB_PATH", tmp_path / "logbook.db")
    monkeypatch.setenv("PAC_DATA_DIR", str(tmp_path))
    shutil.copy(ROOT / "docs/fusion/examples/airline.json", tmp_path)
    a.SESSIONS.clear()
    command(a, "init-admin", "--pilot-id", "ADMIN", "--name", "Demo Staff")
    admin = client(a, "ADMIN")
    assert not board(admin)["departures"]
    with a.db() as con:
        for pid in ("TEST1", "TEST2"):
            con.execute("""INSERT INTO pilots(id,name,status,location,checkride,password_hash)
                           VALUES (?,?,'Active','KIAD','Waived',?)""", (pid, pid, generate_password_hash(secrets.token_urlsafe(20))))
    c, other = client(a, "TEST1"), client(a, "TEST2")
    post(c, "staff/schedule/variant", dict(active=True), 403)
    return a, admin, c, other


def test_round_trip(prepared):
    a, admin, c, other = prepared
    for _ in range(2):
        command(a, "init-round-trip", "--pilot-id", "TEST1")
    d, back = board(c)["departures"]
    assert not d["choices"][0]["reason"] and back["choices"][0]["reason"]
    book(c, back, 409)
    book(c, d)
    book(c, d, 409)
    book(other, d, 409)
    restart(a, "reserved")
    assert c.delete("/api/booking").status_code == 200
    assert c.delete("/api/booking").status_code == 200
    book(c, d)
    fly(c, 105)
    assert board(c)["location"] == "KORD"
    book(c, back)
    fly(c, 95)
    with a.db() as con:
        f = con.execute("SELECT * FROM airframes").fetchone()
        assert f["location"] == "KIAD" and f["status"] == "Available"
        assert f["cycles"] == 2 and f["hours"] == pytest.approx(200/60)
        assert all(r["asset_id"] == f["asset_id"] and r["pilot_id"] == "TEST1" and r["pirep_id"]
                   for r in con.execute("SELECT * FROM departures"))
        assert not con.execute("SELECT * FROM company_ledger").fetchone()
        assert not con.execute("SELECT * FROM wallet").fetchone()
    restart(a, "completed")
    print("Round trip", f["asset_id"], f["location"], f["cycles"], f["hours"])



def setup_fleet(admin):
    api = "staff/schedule/"
    post(admin, api + "variant", dict(active=True, platform="Offline", developer="Synthetic",
                                      model="B738", version="0", weight_notes="Reference only"))
    post(admin, api + "subfleet", dict(code="LAB", name="Demo group", active=True, variant="B738P"))
    post(admin, api + "aircraft", dict(reg="TEST-738", location="KIAD", subfleet="LAB"))
    return api


def service(ident="WEEK", **options):
    start = date.today() + timedelta(days=2)
    s = dict(id=ident, number="DEV203", subfleet="LAB", origin="KIAD", destination="KORD",
             origin_zone="America/New_York", destination_zone="America/Chicago", departure="23:30",
             arrival="00:45", arrival_day=1, days=list(range(1, 8)), start=str(start),
             end=str(start + timedelta(days=1)), active=True)
    return s | options


def test_schedule(prepared):
    a, admin, c, other = prepared
    api = setup_fleet(admin)
    s = service()
    for change in (dict(origin="NONE"), dict(days=[8]), dict(origin_zone="Unknown"), dict(arrival="24:77")):
        post(admin, api + "service", s | change, 409)
    for op in ("subfleet", "service", "publish", "aircraft", "departure"):
        post(c, api + op, s, 403)
    post(admin, api + "service", s)
    assert post(admin, api + "publish", s)["published"] == 2
    assert post(admin, api + "publish", s)["published"] == 0
    first, second = board(c)["departures"]
    assert first["id"] != second["id"] and second["dep_utc"] > first["dep_utc"]
    assert first["arr_utc"] - first["dep_utc"] == 8100
    book(c, first)
    post(admin, api + "service", dict(s, revision=1, active=False))
    post(admin, api + "publish", s, 409)
    post(admin, api + "service", dict(s, revision=2, departure="22:30", end=""))
    assert 0 < post(admin, api + "publish", s)["published"] <= 26
    rows = board(c)["departures"]
    assert len(rows) <= 28 and rows[0]["status"] == "Reserved"
    assert rows[0]["schedule"]["departure"] == "23:30" and rows[2]["revision"] == 3
    post(admin, api + "departure", dict(id=first["id"], action="delay", delay_min=10), 409)
    for _ in range(2):
        post(admin, api + "departure", dict(id=first["id"], action="cancel"))
    assert "booking" not in board(c)
    book(c, first, 409)
    post(admin, api + "departure", dict(id=second["id"], action="delay", delay_min=30))
    book(c, second)
    assert board(c)["booking"]["release"]["delay_min"] == 30
    assert c.delete("/api/booking").status_code == 200
    assert board(other)["departures"][1]["status"] == "Open"


def test_dst():
    import scheduled
    for day, clock in [(date(2027, 3, 14), "02:15"), (date(2027, 11, 7), "01:15")]:
        with pytest.raises(ValueError, match="ambiguous"):
            scheduled.local_time(day, clock, "America/New_York")
    times = [scheduled.local_time(date(2027, 3, d), "08:00", "America/New_York") for d in (13, 14)]
    assert times[1] - times[0] == 23 * 3600


def test_maintenance_and_reassignment(prepared):
    a, admin, c, other = prepared
    command(a, "init-round-trip", "--pilot-id", "TEST1")
    api = "staff/schedule/"
    d = board(c)["departures"][0]
    post(admin, api + "variant", dict(active=False))
    book(c, d, 409)
    post(admin, api + "variant", dict(active=True))
    post(admin, api + "subfleet", dict(code="OTHER", name="Other group", variant="B738P", active=True))
    tail = admin.get("/api/staff/schedule").json["aircraft"][0]
    assert tail["ownership"] == "owned"
    move = dict(reg=tail["reg"], asset_id=tail["asset_id"], subfleet="OTHER")
    post(admin, api + "aircraft", move)
    book(c, d, 409)
    post(admin, api + "aircraft", dict(move, subfleet="LAB"))
    book(c, d)
    post(admin, api + "aircraft", move, 409)
    body = sign(c)
    iid = post(c, "maintenance", dict(reg=tail["reg"], severity="grounding", description="Synthetic hold"))["id"]
    post(c, "acars/app/start", body, 409)
    post(c, "acars/app/complete", body, 409)
    assert c.delete("/api/booking").status_code == 200
    assert board(c)["departures"][0]["choices"][0]["reason"]
    book(c, d, 409)
    post(admin, f"staff/maintenance/{iid}", dict(action="clear", note="Test complete"))
    book(c, d)
    fly(c, 100)
    post(admin, api + "aircraft", move)
    post(admin, "staff/airframes/TEST-738/rename", dict(to="TEST-739"))
    get = admin.get("/api/staff/schedule").json
    assert get["aircraft"][0]["reg"] == "TEST-739" and get["aircraft"][0]["subfleet"] == "OTHER"
    flown = get["departures"][0]
    assert flown["registration"] == "TEST-738" and flown["asset_id"] == get["aircraft"][0]["asset_id"]
    assert flown["schedule"]["subfleet"] == "LAB" and flown["status"] == "Completed"
    post(admin, api + "departure", dict(id=d["id"], action="cancel"), 409)


@pytest.mark.parametrize("same_departure", [True, False])
def test_race(prepared, same_departure):
    import threading
    a, admin, c, other = prepared
    api = setup_fleet(admin)
    for key in ("A", "B"):
        s = service(key)
        post(admin, api + "service", s)
        post(admin, api + "publish", s)
    d1, d2 = board(c)["departures"][:2]
    post(admin, api + "aircraft", dict(reg="TEST-739", location="KIAD", subfleet="LAB"))
    barrier = threading.Barrier(2)

    def attempt(client, dep, reg):
        barrier.wait(timeout=10)
        return client.post("/api/departures/" + dep["id"] + "/reserve", json=dict(reg=reg)).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(attempt, c, d1, "TEST-738")
        second = pool.submit(attempt, other, d1 if same_departure else d2, "TEST-739" if same_departure else "TEST-738")
        assert sorted([first.result(), second.result()]) == [200, 409]
    with a.db() as con:
        assert con.execute("SELECT count(*) FROM bookings").fetchone()[0] == 1
        assert con.execute("SELECT count(*) FROM airframes WHERE status='Booked'").fetchone()[0] == 1
        assert con.execute("SELECT count(*) FROM departure_events WHERE action='Reserved'").fetchone()[0] == 1


def test_connection_loss(prepared, monkeypatch):
    a, admin, c, other = prepared
    command(a, "init-round-trip", "--pilot-id", "TEST1")
    d = board(c)["departures"][0]
    original = a.persist_booking

    def interrupt(con, *args, **kwargs):
        original(con, *args, **kwargs)
        con.close()
        raise sqlite3.OperationalError("Test connection loss")

    with monkeypatch.context() as patch:
        patch.setattr(a, "persist_booking", interrupt)
        book(c, d, 500)
    assert "booking" not in board(c)
    assert not board(other)["departures"][0]["choices"][0]["reason"]
    book(other, d)


def test_started_recovery(prepared):
    a, admin, c, other = prepared
    command(a, "init-round-trip", "--pilot-id", "TEST1")
    d = board(c)["departures"][0]
    book(c, d)
    post(c, "acars/app/start", dict(source="Synthetic ACARS"), 409)
    body = sign(c)
    post(c, "acars/app/start", dict(body, source="Demo"), 409)
    post(c, "acars/app/start", body)
    assert c.delete("/api/booking").status_code == 409
    post(admin, "staff/schedule/departure", dict(id=d["id"], action="cancel"), 409)
    # An independent application process starts with no in-memory recorder or session.
    script = """import app
c = app.app.test_client()
with c.session_transaction() as session:
    session['pid'] = 'TEST1'
b = c.get('/api/departures').json['booking']
assert b['started'] and b['signed']
r = c.post('/api/acars/app/live', json=dict(requested_at=b['requested_at'], status=dict(phase='CRUISE',connected=True)))
assert r.status_code == 200 and r.json['uplinks_last'] is None
assert c.get('/api/acars/status').json['tracking']
"""
    subprocess.run([sys.executable, "-c", script], cwd=ROOT, check=True)
    post(c, "acars/app/abort", body)
    assert c.delete("/api/booking", json=body).status_code == 200
    book(c, d)
    assert c.delete("/api/booking", json=body).status_code == 409
    assert board(c)["booking"]["id"] == d["id"]


def test_conflicts_and_eligibility(prepared):
    a, admin, c, other = prepared
    command(a, "init-round-trip", "--pilot-id", "TEST1")
    d, back = board(c)["departures"]
    assert a.app.test_client().get("/api/departures").status_code == 401
    assert c.get("/api/staff/schedule").status_code == 403
    post(admin, "staff/fleet-types/B738P/retire", {}, 409)
    post(admin, "staff/schedule/variant", dict(active=True, platform="Offline"), 409)
    with a.db() as con:
        con.execute("UPDATE pilots SET checkride='Pending' WHERE id='TEST1'")
    book(c, d, 409)
    with a.db() as con:
        con.execute("UPDATE pilots SET checkride='Waived' WHERE id='TEST1'")
        con.execute("UPDATE airframes SET status='Maintenance'")
    book(c, d, 409)
    with a.db() as con:
        con.execute("UPDATE airframes SET status='Available',hours_since_check=?", (a.va.A_CHECK_HOURS,))
    book(c, d, 409)
    with a.db() as con:
        con.execute("UPDATE airframes SET hours_since_check=0")
    # A delayed outbound sector occupies part of the return window even after an early simulation.
    post(admin, "staff/schedule/departure", dict(id=d["id"], action="delay", delay_min=120))
    book(c, d)
    fly(c, 105)
    assert "Conflicts" in board(c)["departures"][1]["choices"][0]["reason"]
    book(c, back, 409)
