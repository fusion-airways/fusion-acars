"""Exercise an isolated, empty operator in Chromium. Pass a directory for screenshots."""
import argparse
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def exercise(browser, url, password, output, scheduled=None):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(15000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("response", lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)

    def local(route):
        if route.request.url.startswith(url + "/"):
            route.continue_()
        else:
            errors.append(route.request.url)
            route.abort()

    page.route("**/*", local)

    def capture(name, selector):
        page.locator(selector).first.wait_for()
        page.wait_for_load_state("networkidle")
        content = " ".join(page.locator("body").inner_text().split())
        print(name, content[:100], flush=True)
        for hit in re.finditer(r"\b(?:PAC|Pagani|KCVG|PGI)\b", content):
            errors.append((name, content[hit.start()-20:hit.end()+20]))
        if output:
            page.screenshot(path=output / (name + ".png"), animations="disabled", full_page=bool(scheduled))

    try:
        page.goto(url)
        assert page.title() == "Fusion Airways · Flight Operations"
        page.locator("#consentOk").click()
        page.locator("#signInBtn").click()
        capture("login", "#si_id")
        page.fill("#si_id", "DEV01")
        page.fill("#si_pw", password)
        page.click("#signinForm button[type=submit]")
        capture("dashboard", "#pilotBriefing h1")
        if scheduled:
            scheduled(page, capture)
            assert not errors
            return
        for view, selector in [
            ("missions", "#boardEmpty h1"), ("fleet", "#fleetRoot h1"),
            ("fleetmgr", "#fleetMgrBody > *"), ("staff", "#staffBody > *"),
            ("finance", ".fin-hero"), ("live", "#liveRoot h1"),
            ("hoppie", "#hoppieRoot h1"), ("cargo", "#cargoRoot h1"),
            ("stations", "#stationsRoot h1"), ("interline", "#interlineRoot h1"), ("network", "#networkFrame"), ("track", "#trackFrame")]:
            page.evaluate("view => show(view)", view)
            if view in ("track", "network"):
                page.frame_locator(selector).locator("#kpis .kpi" if view == "network" else "h1").first.wait_for()
            capture(view, selector)
            if view == "fleetmgr":
                for tab in ("airframes", "mx"):
                    page.locator(f'[data-ftab="{tab}"]').click()
                    capture(tab, "#fleetMgrBody > *")
            if view == "staff":
                page.locator('[data-sg="Company"]').click()
                capture("hubs", "#hubOpenBtn")
    finally:
        print("Browser errors", errors, flush=True)
        page.close()
    assert not errors


def main(scheduled=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as data:
        shutil.copy(ROOT / "docs/fusion/examples/airline.json", data)
        os.environ.update(PAC_PROFILE="fusion", PAC_DATA_DIR=data, PAC_PUBLIC="0")
        import app
        password = secrets.token_urlsafe(24)
        result = app.app.test_cli_runner().invoke(
            args=["init-admin", "--pilot-id", "DEV01", "--name", "Demo Administrator"],
            input=f"{password}\n{password}\n")
        if result.exception:
            raise result.exception
        if scheduled:
            result = app.app.test_cli_runner().invoke(args=["init-round-trip", "--pilot-id", "DEV01"])
            if result.exception:
                raise result.exception
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        server = make_server("127.0.0.1", 0, app.app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                exercise(browser, f"http://127.0.0.1:{server.server_port}", password, args.output, scheduled)
                browser.close()
            with app.db() as con:
                assert not con.execute("SELECT * FROM company_ledger").fetchall()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
