"""Task 5: dashboard backend (dashboard/plugin_api.py) tests.

Composition contract (plan Task 5 + controller rulings in .superpowers/sdd/):
- module-level ``router = APIRouter()``; importable with NO dashboard present;
  no import-time side effects; HERMES_HOME read at REQUEST time (test below).
- GET /runs -> {"runs": [Run.summary_row()...], "warnings": [...]}
- GET /runs/{id} -> Run.to_dict(); unknown id -> 404 {"error": "unknown session"}
- Degradation contract: corrupt/missing db -> 200 {"runs": [], "warnings":
  [...]} — a read failure NEVER surfaces as a 500 (Review-Focus).
- Cache keyed by (home, max-mtime of state.db + sessions dir), invalidated on
  any change.

Schema facts are SYNTHETIC-home facts (tests/conftest.py); family_home is the
fixture with db rows (plain fake_home's list_runs is empty by design).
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


# ------------------------------------------------------------- GET /runs


def test_list_returns_the_two_synthetic_runs(client, family_home, monkeypatch):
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


def test_unreadable_transcript_degrades_not_500(client, family_home, monkeypatch):
    """Task-3 parked minor: sources._run_row opens transcripts unguarded; a
    read error (here: path is a directory) must degrade, never 500."""
    con = sqlite3.connect(family_home / "state.db")
    con.execute("INSERT INTO sessions (id, parent_id, created_at) "
                "VALUES ('w', NULL, '2026-01-03T09:00:00')")
    con.commit()
    con.close()
    (family_home / "sessions" / "20260103_w.jsonl").mkdir()  # open() -> OSError
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    body = res.json()
    assert len(body["runs"]) == 3
    w = next(r for r in body["runs"] if r["session_id"] == "w")
    assert w["status"] == "unknown"  # honest degraded row, never vacuous done
    x = next(r for r in body["runs"] if r["session_id"] == "x")
    assert x["title"] == "Rebuild the dashboard widget"  # healthy rows survive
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
    con = sqlite3.connect(family_home / "state.db")
    con.execute("INSERT INTO sessions (id, parent_id, created_at) "
                "VALUES ('z', NULL, '2026-01-04T09:00:00')")
    con.commit()
    con.close()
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
    """Task 5 fix round 1: salvage mirrors sources' UNVERIFIED row shape.
    A shape drift (here: 2-tuples instead of 3) raises ValueError on unpack,
    NOT sqlite3.Error — the widened Exception catch must still degrade to
    200 + honest warning, never a 500."""
    from argus import sources as argus_sources
    def boom(home):  # drive us into the salvage branch
        raise OSError("simulated unreadable transcript")
    monkeypatch.setattr(plugin_api, "list_runs", boom)
    monkeypatch.setattr(argus_sources, "_query_sessions",
                        lambda home: [("x", "2026-01-02T09:00:00")])  # 2-tuple drift
    monkeypatch.setenv("HERMES_HOME", str(family_home))
    res = client.get("/runs")
    assert res.status_code == 200
    body = res.json()
    assert body["runs"] == []
    assert any("salvage failed" in w and "ValueError" in w
               for w in body["warnings"])


def test_cache_stamp_follows_mapped_transcripts_dir(tmp_path, home_builder, monkeypatch):
    """Final-review wave 4: _stamp/_db_warnings must not hardcode 'state.db'/
    'sessions' — with the transcripts dir renamed via sources._mapping, a
    hardcoded path freezes the stamp and the cache would NEVER invalidate."""
    from argus import sources
    home = home_builder.make(tmp_path / "renamed", sessions=[
        {"id": "z", "created_at": "2026-01-07T00:00:00",
         "lines": [home_builder.user_turn("renamed dir"),
                   home_builder.gpt_turn(content="one", ts="2026-01-07T00:00:10")]},
    ])
    (home / "sessions").rename(home / "chats")
    monkeypatch.setitem(sources._mapping, "transcripts_dir", "chats")
    tf = home / "chats" / "20260107_z.jsonl"
    s1 = plugin_api._stamp(home)
    assert s1 > 0.0, "stamp must see the mapped dir, not the literal 'sessions'"
    os.utime(tf, (s1 + 1000, s1 + 1000))
    assert plugin_api._stamp(home) > s1, "transcript change must move the stamp"


def test_router_is_module_level_and_import_pure():
    from fastapi import APIRouter
    assert isinstance(plugin_api.router, APIRouter)
    # defining must not have required env or touched a home:
    assert callable(plugin_api._load_classified)
