"""Independent startup and compatibility in separate processes, as in a real restart."""
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EXAMPLE = json.loads((ROOT / "docs/fusion/examples/airline.json").read_text())


def nonempty(con):
    return {t: n for t, in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            if (n := con.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0])}


def fresh(a):
    import company
    import discord_post
    import mailer
    import sayintentions
    import hoppie
    import hubs
    import mission_worker
    import online
    import relief
    import site_mode
    import unicom_atc
    import va
    import weather
    from werkzeug.security import check_password_hash, generate_password_hash

    assert not (a.MISSIONS or a.ROUTES or a.PARTNERS or hubs.names() or va.LIVE_HUBS)
    assert a.AIRPORTS and a.FLEET and all(not t["registrations"] and not t["simbrief_airframe"] for t in a.FLEET.values())
    assert not va.current_pilot_id() and not a.founder_pid() and not a.filing_icao()
    assert a.site_flight_number({"flight_number": "101"}, "") == "DEV101"
    with a.db() as con:
        assert nonempty(con) == {"airline_installation": 1}
        print(len(a.AIRPORTS), "airports", len(a.FLEET), "types", nonempty(con))
    c = a.app.test_client()
    assert c.get("/api/auth/me").json["setup_needed"]
    assert c.post("/api/auth/setup", json={}).status_code == 403
    assert c.get("/api/staff/overview").status_code == 401
    assert c.get("/api/bootstrap").json["profile"] == {}
    html = c.get("/").get_data(as_text=True)
    assert "Fusion Airways" in html and "pac-va.com" not in html and "preconnect" not in html
    assert site_mode.staging() and not hoppie.logon(a.DATA) and not a.staff_hoppie.STATIONS
    assert not a.settings()["bridge_enabled"] and not a.settings()["si_enabled"]
    assert discord_post.post("", {}, wait=True) == (False, site_mode.NOTE)
    assert mailer.send({}, "", "", "", wait=True) == (False, site_mode.NOTE)
    assert sayintentions._post("", "", {}) == (False, site_mode.NOTE)
    assert not mission_worker._run_once() and not online._feed("IVAO")
    assert not relief.fetch_gdacs() and not unicom_atc._fetch("VATSIM")
    for fetch, arg, error in [(a.fetch_simbrief, {}, ValueError), (a.fetch_simbrief_ofp_id, "1", ValueError),
                              (weather._get, "https://example.invalid", weather.WeatherError)]:
        try:
            fetch(arg)
        except error:
            continue
        raise AssertionError("External integration allowed")

    def setup(pw):
        return a.app.test_cli_runner().invoke(args=["init-admin", "--pilot-id", "LAB01", "--name", "Test Admin"],
                                              input=pw + "\n" + pw + "\n")

    pw = secrets.token_urlsafe(24)
    assert setup(pw[:5]).exit_code
    assert setup(pw).exit_code == 0 and setup(secrets.token_urlsafe(20)).exit_code
    assert not c.get("/api/auth/me").json["setup_needed"]
    assert c.post("/api/auth/login", json={"pilot_id": "LAB01", "password": pw}).status_code == 200
    assert c.post("/api/staff/mail/diagnose", json={}).status_code == 403
    for endpoint in ("bootstrap va/home pilot/dashboard jobs va/config va/board fleet staff/fleet-types airframes "
                     "staff/airframes stations maintenance live staff/overview staff/ceo finance cargo/overview "
                     "cargo/stations cargo/shipments staff/cargo-stock staff/hoppie/stations staff/hoppie/audit "
                     "ratings public/network crew-rest").split():
        response = c.get("/api/" + endpoint)
        assert response.status_code == 200, endpoint
        value = response.json
        if isinstance(value, dict):
            assert not value.get("partial"), endpoint
        if endpoint == "crew-rest":
            assert value["hq"] is None
        if endpoint == "staff/ceo":
            assert not value["hubs"] and "PAC" not in value["letter"]["draft"]
        if endpoint == "bootstrap":
            assert not any(value[k] for k in ("hubs", "routes", "airframes", "missions", "tours", "booking", "partners"))
        if endpoint in ("jobs", "airframes", "stations"):
            assert value == []
        if endpoint in ("finance", "staff/ceo"):
            assert value["cash"] == a.IDENTITY["opening_balance"]
    with a.db() as con:
        assert nonempty(con) == {"airline_installation": 1, "pilots": 1, "roles": 1}, nonempty(con)
        assert "ceo" in company.roles_of(con, "LAB01")
        stored = con.execute("SELECT password_hash FROM pilots WHERE staff=1").fetchone()[0]
        assert stored != pw and check_password_hash(stored, pw)
        other = secrets.token_urlsafe(24)
        con.execute("INSERT INTO pilots(id,name,status,staff,password_hash) VALUES ('LAB02','Other','Active',0,?)",
                    (generate_password_hash(other),))
    pilot = a.app.test_client()
    assert pilot.post("/api/auth/login", json={"pilot_id": "LAB02", "password": other}).status_code == 200
    assert pilot.get("/api/airframes").json == []
    assert pilot.get("/api/staff/overview").status_code == 403
    assert pilot.get("/api/staff/ceo").status_code == 403


def restart(a):
    assert not a.app.test_client().get("/api/auth/me").json["setup_needed"]
    with a.db() as con:
        assert nonempty(con) == {"airline_installation": 1, "pilots": 2, "roles": 1}
        assert con.execute("SELECT administrator FROM airline_installation").fetchone()[0] == "LAB01"
    assert "Test &amp; Co" in a.app.test_client().get("/").get_data(as_text=True)


def legacy(a):
    import company
    from werkzeug.security import generate_password_hash
    with a.db() as con:
        company.migrate(con)
        con.execute("UPDATE pilots SET password_hash=? WHERE staff=1", (generate_password_hash(secrets.token_urlsafe(20)),))
        con.execute("INSERT INTO pireps (flight_number,pilot_id) VALUES ('T01','PAC0001')")
        company.post(con, "fixture", 17, "Preservation fixture")


def snapshot(data):
    with sqlite3.connect(data / "logbook.db") as db:
        return [db.execute("SELECT * FROM " + t + " ORDER BY rowid").fetchall()
                for t in ("airframes", "pilots", "pireps", "roles", "company_ledger")]


def run(data, task, profile="", reject=""):
    result = subprocess.run([sys.executable, __file__, task], cwd=ROOT, text=True, capture_output=True,
                            env=dict(os.environ, PAC_PROFILE=profile, PAC_DATA_DIR=str(data), PAC_STAGING="0"))
    if reject:
        assert result.returncode != 0 and reject in result.stderr, result.stderr
    else:
        assert result.returncode == 0, result.stderr
        print(result.stdout)


def test_fusion():
    with TemporaryDirectory() as tmp:
        data = Path(tmp)
        config = data / "airline.json"
        run(data, "start", "fusion", "requires airline.json")
        config.write_text(json.dumps(dict(EXAMPLE, opening_balance=-1)))
        run(data, "start", "fusion", "opening balance")
        config.write_text(json.dumps(EXAMPLE))
        (data / "settings.json").write_text("{}")
        run(data, "start", "fusion", "clean data directory")
        (data / "settings.json").unlink()
        run(data, "fresh", "fusion")
        config.write_text(json.dumps(dict(EXAMPLE, name="Test & Co")))
        run(data, "restart")
        for change in (dict(identifier="another"), dict(opening_balance=1234), dict(currency="CAD")):
            config.write_text(json.dumps(dict(EXAMPLE, **change)))
            run(data, "start", "fusion", "Installed airline")
        config.unlink()
        run(data, "start", "", "Installed airline")
    with TemporaryDirectory() as tmp:
        data = Path(tmp)
        (data / "airline.json").write_text(json.dumps(dict(EXAMPLE, currency="CAD", opening_balance=9876)))
        run(data, "fresh", "fusion")


def test_preserve_populated_pac():
    with TemporaryDirectory() as tmp:
        data = Path(tmp)
        run(data, "legacy", "pac")
        before = snapshot(data)
        assert all(before)
        config = data / "airline.json"
        config.write_text(json.dumps(EXAMPLE))
        run(data, "start", "fusion", "existing logbook")
        config.unlink()
        run(data, "start")
        assert snapshot(data) == before


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=AssertionError("Network access")) as connect:
        import app
        {"fresh": fresh, "legacy": legacy, "restart": restart, "start": lambda a: a.db().close()}[sys.argv[1]](app)
        connect.assert_not_called()
