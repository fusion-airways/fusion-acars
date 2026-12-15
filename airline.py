"""Public operator configuration. Only new, dedicated data directories opt in."""
import json
import os
import re


def load(data):
    path = data / "airline.json"
    required = os.environ.get("PAC_PROFILE", "")
    if required not in ("", "pac", "fusion"):
        raise ValueError("Unknown PAC_PROFILE")
    if not path.exists():
        if required == "fusion":
            raise ValueError("Fusion requires airline.json in PAC_DATA_DIR")
        return None
    if not os.environ.get("PAC_DATA_DIR") or required == "pac":
        raise ValueError("Use a dedicated Fusion PAC_DATA_DIR")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    # This file is public. Reject stray settings instead of returning them to clients.
    patterns = {
        "profile": "fusion", "identifier": r"[a-z0-9][a-z0-9_-]{1,39}",
        "name": r"[^<>]{1,80}", "short_name": r"[^<>]{1,28}", "title": r"[^<>]{1,100}",
        "acars_company": r"[^<>]{1,48}", "flight_prefix": r"[A-Z]{2,5}",
        "icao": r"(?:[A-Z]{3})?", "iata": r"(?:[A-Z0-9]{2})?",
        "callsign": r"[A-Z0-9 -]{0,32}", "currency": r"[A-Z]{3}",
        "contact": r"(?:[\w.+-]+@[\w.-]+)?",
        "logo": r"(?:/static/[\w/-]+\.(?:png|webp|jpg|svg))?",
        "icon": r"(?:/static/[\w/-]+\.(?:png|ico|svg))?",
    }
    if not isinstance(cfg, dict) or set(cfg) != set(patterns) | {"opening_balance"}:
        raise ValueError("airline.json fields must match the documented example")
    for key, pattern in patterns.items():
        v = cfg[key]
        if not isinstance(v, str) or v != v.strip() or not v.isprintable() or not re.fullmatch(pattern, v):
            raise ValueError(f"Invalid airline.json field: {key}")
    amount = cfg["opening_balance"]
    if type(amount) is not int or not 0 <= amount <= 10**12:
        raise ValueError("Expected a nonnegative whole opening balance up to 10^12")
    # No initial sidecars (saved credentials, bookings, operator overrides).
    db = data / "logbook.db"
    if not db.exists() or not db.stat().st_size:
        allowed = {"airline.json", "logbook.db", "logbook.db-journal", "runways.json"}
        if any(item.name not in allowed for item in data.iterdir()):
            raise ValueError("Start Fusion in a clean data directory containing only airline.json")
    return cfg


def bind(con, cfg):
    """Called inside the existing migration writer, before any seeds or upgrades."""
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "airline_installation" in tables:
        row = con.execute("SELECT identifier,currency,opening_balance FROM airline_installation WHERE id=1").fetchone()
        if not row or not cfg or tuple(row) != (cfg["identifier"], cfg["currency"], cfg["opening_balance"]):
            raise ValueError("Installed airline or opening terms differ. Restore its original airline.json.")
    elif cfg:
        if tables:
            raise ValueError("Refusing to initialize Fusion over an existing logbook")
        con.execute("""CREATE TABLE airline_installation (
            id INTEGER PRIMARY KEY CHECK (id=1), identifier TEXT NOT NULL, currency TEXT NOT NULL,
            opening_balance INTEGER NOT NULL, administrator TEXT)""")
        con.execute("INSERT INTO airline_installation VALUES (1,?,?,?,NULL)",
                    (cfg["identifier"], cfg["currency"], cfg["opening_balance"]))


def reference_types(fleet, cfg):
    """Keep performance and simulator references, never shared account IDs or operator media."""
    return {code: dict(ac, registrations=[], simbrief_airframe="", simbrief_airframe_xp="",
                       division=cfg["short_name"], photo=cfg["logo"], thumb=cfg["logo"], description=ac.get("role", ""))
            for code, ac in fleet.items()}


def register_setup(app, db):
    import click
    import company
    from werkzeug.security import generate_password_hash

    @app.cli.command("init-admin")
    @click.option("--pilot-id", prompt=True)
    @click.option("--name", prompt=True)
    def init_admin(pilot_id, name):
        """Provision the initial staff account from a trusted local terminal."""
        pilot_id, name = pilot_id.strip().upper(), name.strip()
        if not re.fullmatch(r"[A-Z][A-Z0-9_-]{2,19}", pilot_id) or not name.isprintable() or not 1 <= len(name) <= 80:
            raise click.ClickException("Supply a pilot ID (3–20 letters, digits, _ or -) and a name.")
        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
        if not 12 <= len(password) <= 256 or not password.strip():
            raise click.ClickException("Use a password of 12–256 characters.")
        password_hash = generate_password_hash(password)
        import time
        now = time.time()
        with db() as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute("SELECT 1 FROM pilots LIMIT 1").fetchone() or not con.execute(
                    "UPDATE airline_installation SET administrator=? WHERE id=1 AND administrator IS NULL",
                    (pilot_id,)).rowcount:
                raise click.ClickException("An administrator has already been provisioned.")
            con.execute("""INSERT INTO pilots(id,name,joined,status,staff,checkride,password_hash,password_set,
                           hub,location,email,transfer_hours) VALUES (?,?,?,'Active',1,'Waived',?,?,'','','',0)""",
                        (pilot_id, name, now, password_hash, now))
            company.assign(con, pilot_id, "ceo", "Initial administrator")
        click.echo("Administrator created. Sign in with the supplied pilot ID.")


def render_index(source, cfg):
    """Replace marked operator blocks before the browser can request PAC resources."""
    from html import escape

    name = escape(cfg["name"])
    title = escape(cfg["title"])
    logo = f'<img src="{cfg["logo"]}" alt="{name}">' if cfg["logo"] else f'<strong>{name}</strong>'
    icon = f'<link rel="icon" href="{cfg["icon"]}">' if cfg["icon"] else ""
    blocks = {
        "metadata": f'<title>{title}</title><meta name="description" content="{name}">'
                    f'<meta name="airline" content="{escape(json.dumps(cfg))}">{icon}',
        "preconnect": "",
        "brand": f'<a class="brand" href="#home" aria-label="{name} home" style="color:inherit;text-decoration:none">{logo}</a>',
        "badges": "",
        "cargohead": f'<header><a class="hdr-home" href="/">{name}</a></header>',
        "illustration": "",
        "help": '<p class="muted">For account access, contact your administrator.</p>',
        "academy": "",
    }
    return re.sub(r"<!-- operator:(\w+) -->.*?<!-- /operator -->",
                  lambda match: blocks[match[1]], source, flags=re.S)
