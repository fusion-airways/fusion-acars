"""A fresh PAC logbook should not need a second writer to seed its founder."""
import sqlite3
import tempfile
from pathlib import Path


def test_initial_writer(monkeypatch):
    with tempfile.TemporaryDirectory() as temp:
        data = Path(temp) / "new"
        monkeypatch.setenv("PAC_DATA_DIR", str(data))
        monkeypatch.setenv("PAC_STAGING", "1")
        original = sqlite3.connect
        writers = []

        def connect(*args, **kwargs):
            con = original(*args, **kwargs)
            con.set_trace_callback(lambda sql: writers.append(sql) if sql == "BEGIN IMMEDIATE" else None)
            return con

        monkeypatch.setattr(sqlite3, "connect", connect)
        import app
        assert app.DATA == data
        assert writers == ["BEGIN IMMEDIATE"]
        with app.db() as con:
            assert con.execute("SELECT name FROM pilots WHERE staff=1").fetchone()[0] == app.DEFAULT_PROFILE["name"]
