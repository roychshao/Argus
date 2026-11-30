"""Task 5 (migrated v0.0.1.1): dashboard backend (dashboard/plugin_api.py) tests.

Composition contract (plan Task 5 + controller rulings in .superpowers/sdd/):
- module-level ``router = APIRouter()``; importable with NO dashboard present;
  no import-time side effects; HERMES_HOME read at REQUEST time (test below).
- GET /runs -> {"runs": [Run.summary_row()...], "warnings": [...]}
- GET /runs/{id} -> Run.to_dict(); unknown id -> 404 {"error": "unknown session"}
- Degradation contract: corrupt/missing db -> 200 {"runs": [], "warnings":
  [...]} — a read failure NEVER surfaces as a 500 (Review-Focus).
- Cache keyed by (home, max-mtime of state.db + sessions dir), invalidated on
  any change.

Schema facts are the VERIFIED real format (tests/conftest.py
make_real_format_home: state.db sessions+messages tables); family_home is the
fixture with db rows.
"""

import os
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from dashboard import plugin_api


@pytest.fixture(autouse=True)
def _clear_cache():
    plugin_api._CACHE.clear()
    yield
    plugin_api._CACHE.clear()


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(plugin_api.router)
    return TestClient(app)


def _insert_session(home, sid, parent=None, started=None):
    con = sqlite3.connect(home / "state.db")
    con.execute(
        "INSERT INTO sessions (id, parent_session_id, started_at) VALUES (?, ?, ?)",
        (sid, parent, started if started is not None else 1799000000.0),
    )
    con.commit()
    con.close()


# ------------------------------------------------------------- GET /runs


def test_list_returns_the_two_runs(client, family_home, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    body = res.json()
    assert [r["session_id"] for r in body["runs"]] == ["y", "x"]  # newest first
    assert body["warnings"] == []
    row = body["runs"][0]
    assert set(row) == {"session_id", "title", "started", "methodology",
                        "stages_done", "stages_total", "status"}
    assert row["status"] == "done"


# ---------------------------------------------------------- GET /runs/{id}


def test_detail_has_stages(client, family_home, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs/x")
    assert res.status_code == 200
    run = res.json()
    assert run["session_id"] == "x"
    assert len(run["stages"]) == 2  # main + the delegate child (Task-3 ruling)
    assert run["stages"][1]["worker"]["session_id"] == "child_x1"
    assert run["stages"][0]["worker"]["tools"][1]["name"] == "delegate_task"
    assert run["stages"][1]["worker"]["tools"] == []  # child made no tool calls
    assert "args" in run["stages"][0]["worker"]["tools"][0]  # v0.0.1.1 field passthrough
    assert run["methodology"] == "unrecognized"  # no superpowers marker in family fixture
    assert client.get("/runs/y").json()["stages"][0]["name"] == "main"


def test_unknown_id_404s(client, family_home, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs/nope")
    assert res.status_code == 404
    assert res.json() == {"error": "unknown session"}


# ------------------------------------------------- degradation: never 500


def test_corrupt_db_yields_200_empty_with_warning(client, family_home, monkeypatch):
    (family_home / "state.db").write_bytes(b"not a sqlite database at all")
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    body = res.json()
    assert body["runs"] == []
    assert body["warnings"] and "unreadable" in " ".join(body["warnings"]).lower()
    # detail must not 500 either (UnknownSession carries 'unreadable')
    assert client.get("/runs/x").status_code == 404


def test_missing_db_yields_200_empty(client, family_home, monkeypatch):
    (family_home / "state.db").unlink()
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    assert res.json()["runs"] == []
    assert isinstance(res.json()["warnings"], list)


def test_detail_failure_degrades_not_500(client, family_home, monkeypatch):
    """Per-row read failure (e.g. a messages-table I/O error) must degrade to
    an honest summary-only row + warning — never a 500 (Review-Focus)."""
    _insert_session(family_home, "w")
    real = plugin_api.get_run_detail

    def flaky(home=None, session_id=None):
        if session_id == "w":
            raise sqlite3.OperationalError("disk I/O error (simulated)")
        return real(home, session_id)

    monkeypatch.setattr(plugin_api, "get_run_detail", flaky)
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    body = res.json()
    assert len(body["runs"]) == 3
    w = next(r for r in body["runs"] if r["session_id"] == "w")
    assert w["status"] == "unknown"  # honest degraded row, never vacuous done
    x = next(r for r in body["runs"] if r["session_id"] == "x")
    assert x["title"] == "Rebuild the dashboard widget"  # healthy rows survive
    assert any("w" in msg and "unavailable" in msg for msg in body["warnings"])
    assert client.get("/runs/w").json()["stages"][0]["status"] == "unknown"


# ------------------------------------------------------------- env + cache


def test_home_read_at_request_time(client, family_home, tmp_path, home_builder, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    assert len(client.get("/runs").json()["runs"]) == 2
    other = home_builder.make(tmp_path / "other_home", sessions=[])  # valid, empty
    monkeypatch.setenv("HERMES_HOME", str(other))
    assert client.get("/runs").json()["runs"] == []
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    assert len(client.get("/runs").json()["runs"]) == 2  # no env captured at import


def test_cache_hit_and_mtime_invalidation(client, family_home, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    calls = []
    real = plugin_api.list_runs
    monkeypatch.setattr(plugin_api, "list_runs",
                        lambda home=None: (calls.append(1), real(home))[1])
    client.get("/runs"); client.get("/runs"); client.get("/runs/x")
    assert len(calls) == 1  # repeat GETs served from cache
    # a db write (fixture db, allowed) bumps the fingerprint -> re-load
    _insert_session(family_home, "z", started=1899000000.0)  # newest first
    res = client.get("/runs")
    assert len(calls) == 2
    assert res.json()["runs"][0]["session_id"] == "z"


def test_gets_are_strictly_read_only(client, family_home, monkeypatch):
    """Plan constraint: never write state.db/transcripts, never create files
    (mode=ro URI cannot journal either — asserted via inode+mtime lock)."""
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    db = family_home / "state.db"

    def snap():
        return (db.stat().st_mtime_ns, db.stat().st_ino,
                sorted((f.name, f.stat().st_mtime_ns)
                       for f in (family_home / "sessions").iterdir()))

    before = snap()
    for url in ("/runs", "/runs/x", "/runs/child_x1", "/runs/nope"):
        client.get(url)
    assert snap() == before
    assert not list(family_home.glob("*.db-*"))  # no -wal/-journal sidecars


def test_salvage_shape_change_never_500(client, family_home, monkeypatch):
    """Salvage mirrors sources' dict-row shape (v0.0.1.1 reconciliation).
    A shape drift (here: stale 3-tuples) raises TypeError on subscript —
    NOT sqlite3.Error — the widened Exception catch must still degrade to
    200 + honest warning, never a 500."""
    from argus import sources as argus_sources

    def boom(home):
        raise OSError("simulated read failure")
    monkeypatch.setattr(plugin_api, "list_runs", boom)
    monkeypatch.setattr(argus_sources, "_query_sessions",
                        lambda home: [("x", None, 1767000000.0)])  # pre-v0.0.1.1 tuples
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    body = res.json()
    assert body["runs"] == []
    assert any("salvage failed" in w and "TypeError" in w
               for w in body["warnings"])


def test_salvage_success_path_rebuilt(client, family_home, monkeypatch):
    """The reconciled salvage mirror must actually WORK on the new row shape:
    when list_runs blows up but the db is readable, per-row detail rebuilds
    the full listing (never an empty answer on recoverable data)."""
    from argus import sources as argus_sources

    def boom(home):
        raise OSError("simulated read failure")
    monkeypatch.setattr(plugin_api, "list_runs", boom)
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    body = res.json()
    assert [r["session_id"] for r in body["runs"]] == ["y", "x"]
    assert body["runs"][1]["stages_total"] == 2  # x rebuilt with its delegate
    assert any("degraded" in w for w in body["warnings"])


def test_cache_stamp_follows_mapped_transcripts_dir(tmp_path, home_builder, monkeypatch):
    """Final-review wave 4: _stamp/_db_warnings must not hardcode 'state.db'/
    'sessions' — with the dir renamed via sources._mapping, a hardcoded path
    freezes the stamp and the cache would NEVER invalidate. (v0.0.1.1: the
    dir is cache-stamp-only — sources reads nothing from it anymore.)"""
    from argus import sources
    home = home_builder.make(tmp_path / "renamed", sessions=[
        {"id": "z", "started_at": 1767000000.0, "end_reason": "cli_close",
         "messages": [home_builder.user("mapped dir")]},
    ])
    (home / "sessions").rename(home / "chats")
    monkeypatch.setitem(sources._mapping, "transcripts_dir", "chats")
    s1 = plugin_api._stamp(home)
    assert s1 > 0.0, "stamp must see the mapped dir, not the literal 'sessions'"
    tf = home / "chats" / "request_dump_z.json"
    tf.write_text("{}", encoding="utf-8")
    os.utime(tf, (s1 + 1000, s1 + 1000))
    assert plugin_api._stamp(home) > s1, "dir content change must move the stamp"


def test_router_is_module_level_and_import_pure():
    from fastapi import APIRouter
    assert isinstance(plugin_api.router, APIRouter)
    # defining must not have required env or touched a home:
    assert callable(plugin_api._load_classified)
