"""v0.0.3 blade 8 — end-to-end acceptance convergence (Task 8 Step 1).

The ROADMAP acceptance points meeting in one file:

1. REAL fixtures/real home (git-ignored drop zone — skipped with a loud
   reason when absent, per house rule; copied with WAL discipline: every
   state.db* sidecar travels together, the repo original is never opened by
   the store) -> import_home -> GET /api/v1/runs + detail: every real run
   lists, methodology projection stays honest (real hermes sessions are
   overwhelmingly unrecognized; the marker-bearing run is superpowers —
   decided ONLY by fingerprint hits, per ADR-0002), and the optional
   dev_activity field rides the listing iff an interpretation record exists
   (absence is never a value — iron law 2).

2. Equivalence pin (「旁路 vs 正門」对帳, ADR-0003 §3 simplification): for a
   superpowers synthetic home, the backend-projected RunSummary fields
   (run_id/title/stages_done/stages_total/status/methodology) match the
   plugin-path trace.py summary_row on the SAME home. Stage *names* and
   *kinds* are deliberately NOT compared — the plugin labels stages with the
   superpowers adapter's vocabulary while the backend's fact-stream stages
   are worker groups (that migration is exactly what ADR-0003 §3 parks).
   Mutation check for this test: break _facts/_summary_row (e.g. drop the
   title, or flip the status precedence) and the comparison goes RED.

3. Revision chain via the API surface (Review Focus 4): a marker-free
   synthetic home imports -> current record projects unrecognized
   (methodology None); the same dataset re-imported after the home grew one
   message row, with declared.toml corroborating `superpowers` -> history
   len 2, latest supersedes the first, and GET /interpretation + GET /runs
   both expose the new judgment. A further identical re-import appends
   nothing (R-B replay stability: duplicate-only batches never re-judge).

4. SSE at the app level: POST /ingest one live event while GET /api/v1/stream
   is open -> exactly one frame, id: == event_id (helpers shared from
   test_backend_api; no new wire shapes).

5. CT1 pin: build_app() zero-arg factory — ARGUS_DB honored (parents
   created), ARGUS_DATA defaulted, web/dist served same-origin when built
   (index + asset), graceful 'web not built' JSON placeholder when not, and
   the API surface unchanged underneath (contract-missing /api/* keeps the
   ErrorEnvelope; GET /ingest keeps its 405).

Skips: chromium/playwright are NOT needed here — screenshots are captured by
the blade-8 smoke harness (.superpowers/sdd/task-8-report.md, CT5 discipline:
free-port assertion + flock + kill-on-exit trap), not by pytest.
"""
import os
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from argus.backend import app as app_module
from argus.backend.app import create_app
from argus.backend.importer import import_home
from argus.backend.interpretation import FINGERPRINTS
from argus.backend.query import list_runs_page
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from conftest import assistant, call, delegate_call, make_real_format_home, user
from dashboard import plugin_api
from test_backend_api import batch, frame_ids, mk_event, sse_read

MARKER = "superpowers:brainstorming"

REAL_FIXTURE = ROOT / "fixtures" / "real"


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def _superpowers_sessions():
    """One top-level superpowers run in the verified real format: the marker
    rides ONLY inside the skill_view call's JSON arguments (the v0.0.1.1
    lesson — one carrier, anti-circularity), plus two delegate children."""
    return [
        {"id": "e2e-root", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:10:00", "end_reason": "cli_close",
         "model": "m", "title": "Ship the thing",
         "messages": [
             user("start", ts="2026-01-01T10:00:00"),
             assistant(calls=[call("skill_view",
                                   arguments={"name": MARKER},
                                   result={"ok": True})],
                       ts="2026-01-01T10:00:10"),
             assistant(calls=[delegate_call(
                 [{"goal": "Task 1: do work"},
                  {"goal": "Review the work and file a VERDICT:"},
                  {"goal": "Task 3: fix the broken build"}],
                 results=[{"ok": True, "session_id": "e2e-w1"},
                          {"ok": True, "session_id": "e2e-w2"},
                          {"ok": False, "session_id": "e2e-w3"}])],
                 ts="2026-01-01T10:01:00"),
             assistant("all done", ts="2026-01-01T10:09:00")]},
        {"id": "e2e-w1", "parent": "e2e-root",
         "started_at": "2026-01-01T10:01:10", "ended_at": "2026-01-01T10:04:00",
         "model": "m", "messages": [
             user("Task 1: do work", ts="2026-01-01T10:01:10"),
             assistant(calls=[call("write_file",
                                   arguments={"path": "a.py", "content": "x"},
                                   result={"ok": True})],
                       ts="2026-01-01T10:02:00"),
             assistant("worked", ts="2026-01-01T10:03:00")]},
        {"id": "e2e-w2", "parent": "e2e-root",
         "started_at": "2026-01-01T10:04:10", "ended_at": "2026-01-01T10:07:00",
         "model": "m", "messages": [
             user("Review the work and file a VERDICT:",
                  ts="2026-01-01T10:04:10"),
             assistant("VERDICT: approve", ts="2026-01-01T10:06:00")]},
        # A failed worker keeps BOTH projections inside the failed/running
        # precedence ambiguity that the equivalence comparison must resolve
        # identically (mutation teeth for the status pin — blade 8 report).
        {"id": "e2e-w3", "parent": "e2e-root",
         "started_at": "2026-01-01T10:07:10", "ended_at": "2026-01-01T10:09:30",
         "end_reason": "failed", "model": "m", "messages": [
             user("Task 3: fix the broken build", ts="2026-01-01T10:07:10"),
             assistant(calls=[call("terminal",
                                   arguments={"command": "pytest"},
                                   result={"ok": False})],
                       ts="2026-01-01T10:08:00"),
             assistant("could not fix it", ts="2026-01-01T10:09:00")]},
    ]


def _copy_real_home(dst: Path) -> Path:
    """WAL discipline (fixtures/README): state.db plus EVERY sidecar travels
    together; never the original."""
    dst.mkdir(parents=True)
    for f in sorted(REAL_FIXTURE.glob("state.db*")):
        shutil.copy2(f, dst / f.name)
    sessions = REAL_FIXTURE / "sessions"
    if sessions.is_dir():
        shutil.copytree(sessions, dst / "sessions")
    return dst


# ------------------------------------------------- 1. real-data full replay

@pytest.mark.skipif(not (REAL_FIXTURE / "state.db").is_file(),
                    reason="real fixture home absent (fixtures/real is a "
                           "git-ignored drop zone; see fixtures/README.md)")
def test_real_home_replays_fully_through_the_api(tmp_path):
    home = _copy_real_home(tmp_path / "real")
    s = Store(tmp_path / "argus.db")
    try:
        res = import_home(s, home, dataset_id="dreal")
        assert res["rejected"] == 0, res

        con = sqlite3.connect(f"file:{home / 'state.db'}?mode=ro", uri=True)
        tops = {r[0] for r in con.execute(
            "SELECT id FROM sessions WHERE parent_session_id IS NULL "
            "OR parent_session_id = ''")}
        all_ids = {r[0] for r in con.execute("SELECT id FROM sessions")}
        con.close()

        with TestClient(create_app(s)) as c:
            items = c.get("/api/v1/runs", params={"limit": 100}).json()["items"]
            listed = {i["run_id"] for i in items}
            # every real top-level run lists; nothing lists that isn't a
            # session of this home (children ride their root's run_id, R2).
            assert tops <= listed
            assert listed <= all_ids
            for it in items:
                # methodology is honest: registered adapter id or the plain
                # projection — never an invented middle ground.
                assert it["methodology"] in set(FINGERPRINTS) | {"unrecognized"}
                rec = s.latest_interpretation(it["run_id"])
                assert it["methodology"] == ((rec or {}).get("methodology")
                                             or "unrecognized")
                # dev_activity comes ONLY from interpretation records
                assert ("dev_activity" in it) == (rec is not None)
                if rec is not None:
                    assert it["dev_activity"] == rec["dev_activity"]
                # a superpowers verdict on real data must carry fingerprint
                # evidence (ADR-0002: deterministic proof, no vibes).
                if it["methodology"] == "superpowers":
                    assert any(e["type"] == "fingerprint"
                               for e in rec["evidence"])
                d = c.get(f"/api/v1/runs/{it['run_id']}")
                assert d.status_code == 200
                detail = d.json()
                assert detail["methodology"] == it["methodology"]
                assert len(detail["stages"]) == it["stages_total"]
                # listing/detail projection convergence: the RunDetail shape
                # carries no top-level status (openapi R-L) — recomputing the
                # closed-enum precedence over its stage statuses must land on
                # the listed status.
                sts = [st["status"] for st in detail["stages"]]
                derived = ("failed" if "failed" in sts else
                           "running" if "running" in sts else
                           "done" if sts and all(s == "done" for s in sts)
                           else "unknown")
                assert derived == it["status"]
    finally:
        s.close()


# ------------------------------------------- 2. plugin-path equivalence pin

def test_backend_projection_equals_plugin_trace(tmp_path, monkeypatch):
    home = make_real_format_home(tmp_path / "h",
                                 sessions=_superpowers_sessions())
    s = Store(tmp_path / "argus.db")
    try:
        res = import_home(s, home, dataset_id="deq")
        assert res["rejected"] == 0 and res["accepted"] > 0

        monkeypatch.setenv("HERMES_HOME", str(home))
        plugin_api._CACHE.clear()
        runs, warnings = plugin_api._load_cached(Path(home))
        plugin_api._CACHE.clear()
        assert warnings == []
        assert len(runs) == 1 and runs[0].summary_row()["session_id"] == "e2e-root"

        api_rows = {i["run_id"]: i
                    for i in list_runs_page(s, limit=100)["items"]}
        plugin_rows = {r.summary_row()["session_id"]: r.summary_row()
                       for r in runs}
        assert set(api_rows) == set(plugin_rows)
        for rid, prow in plugin_rows.items():
            arow = api_rows[rid]
            # counts + status + ids + verdict — names/kinds tolerated per
            # ADR-0003 §3 (backend stages are worker groups; plugin stages
            # carry the adapter vocabulary).
            for field in ("title", "stages_done", "stages_total", "status",
                          "methodology"):
                assert arow[field] == prow[field], (rid, field,
                                                    arow[field], prow[field])
    finally:
        s.close()


# ---------------------------------------------- 3. revision chain via API

def test_revision_chain_over_the_api_surface(tmp_path):
    """marker-free home -> unrecognized; re-import of the SAME home grown by
    one message row, with declared.toml corroborating `superpowers` ->
    history len 2 with supersedes, exposed by GET /interpretation and
    GET /runs. A pure duplicate-only replay re-judges nothing (R-B,
    ingest.py 'a duplicate-only replay leaves touched empty') — that is why
    the re-import carries the one new fact, exactly like a continued
    session's backfill in production. Then an identical re-import (all
    duplicate) proves the chain stays frozen at 2."""
    def sessions():
        return [{"id": "cx", "started_at": "2026-01-01T10:00:00",
                 "ended_at": "2026-01-01T10:05:00", "end_reason": "cli_close",
                 "model": "m", "title": "Plain run",
                 "messages": [
                     user("just work, no methodology",
                         ts="2026-01-01T10:00:00"),
                     assistant(calls=[call("terminal",
                                           arguments={"command": "pytest"},
                                           result={"ok": True})],
                               ts="2026-01-01T10:01:00"),
                     assistant("finished", ts="2026-01-01T10:04:00")]}]

    home = make_real_format_home(tmp_path / "h", sessions=sessions())
    s = Store(tmp_path / "argus.db")
    try:
        res = import_home(s, home, dataset_id="dchain")
        assert res["rejected"] == 0
        with TestClient(create_app(s)) as c:
            first = c.get("/api/v1/runs/cx/interpretation").json()
            assert first["current"]["methodology"] is None
            assert len(first["history"]) == 1
            assert c.get("/api/v1/runs").json()["items"][0][
                "methodology"] == "unrecognized"

            # the home grows ONE message row (same session id, unchanged
            # sessions row) and is re-imported under the same dataset with
            # the declared channel (semantic-pipeline §Declared) naming the
            # registered methodology. The row's timestamp trails the run's
            # run_status fact ON PURPOSE: R4 renumbering stays purely
            # additive, so the replay is duplicate+1-accepted, not the
            # honest seq-conflict refusals an out-of-order backfill earns
            # (re-import policy, README v0.0.3).
            con = sqlite3.connect(home / "state.db")
            con.execute(
                "INSERT INTO messages (session_id, role, content, timestamp,"
                " active) VALUES ('cx', 'user', 'follow-up question', ?, 1)",
                (datetime.fromisoformat("2026-01-01T10:05:30").timestamp(),))
            con.commit()
            con.close()
            again = import_home(s, home, dataset_id="dchain",
                                declared={"dchain": "superpowers"})
            assert again["rejected"] == 0
            assert again["accepted"] > 0 and again["duplicate"] > 0

            second = c.get("/api/v1/runs/cx/interpretation").json()
            assert len(second["history"]) == 2
            assert second["current"]["methodology"] == "superpowers"
            assert second["current"]["supersedes"] == \
                second["history"][0]["interpretation_id"]
            assert second["history"][-1]["interpretation_id"] == \
                second["current"]["interpretation_id"]
            assert second["history"][0]["interpretation_id"] == \
                first["current"]["interpretation_id"]      # immutable
            assert any(e["type"] == "declared"
                       for e in second["current"]["evidence"])
            assert c.get("/api/v1/runs").json()["items"][0][
                "methodology"] == "superpowers"

            # replay stability: an identical re-import is duplicate-only,
            # touches nothing, re-judges nothing — the chain stays at 2.
            third = import_home(s, home, dataset_id="dchain",
                                declared={"dchain": "superpowers"})
            assert third["accepted"] == 0 and third["rejected"] == 0
            assert len(c.get("/api/v1/runs/cx/interpretation").json()
                       ["history"]) == 2
    finally:
        s.close()


# ------------------------------------------------------------- 4. live SSE

def test_live_ingest_frame_observed_at_the_app_stream():
    """One POST /ingest while the app-level stream is open -> exactly one
    frame whose id: is the event_id (helpers are test_backend_api's verified
    TestClient streaming pattern — no second implementation)."""
    import tempfile
    db = Path(tempfile.mkdtemp()) / "argus.db"
    s = Store(db)
    try:
        with TestClient(create_app(s, EventBus())) as c:
            e = mk_event("e2e-live", 0)
            frames = sse_read(c, 1, hook=lambda: c.post(
                "/ingest", json=batch(e)))
            assert frame_ids(frames) == [e["event_id"]]
            payload = next(json_line(f) for f in frames if "data:" in f)
            assert payload["run_id"] == "e2e-live"
            assert payload["kind"] == "message"
            assert isinstance(payload["seq"], int)
    finally:
        s.close()


def json_line(frame):
    import json
    for line in frame.splitlines():
        if line.startswith("data: "):
            return json.loads(line[len("data: "):])
    raise AssertionError(f"frame has no data line: {frame!r}")


# ------------------------------------------------- 5. CT1 factory + statics

def test_build_app_factory_static_mount_and_env(tmp_path, monkeypatch):
    db = tmp_path / "deep" / "nested" / "argus.db"
    monkeypatch.setenv("ARGUS_DB", str(db))
    monkeypatch.delenv("ARGUS_DATA", raising=False)
    monkeypatch.delenv("ARGUS_WEB_DIST", raising=False)

    # dist NOT built -> honest JSON placeholder, API unaffected
    monkeypatch.setattr(app_module, "WEB_DIST", tmp_path / "no-dist")
    with TestClient(app_module.build_app()) as c:
        assert db.is_file()                     # ARGUS_DB honored, parents made
        assert "ARGUS_DATA" in os.environ       # defaulted at boot
        w = c.get("/")
        assert w.status_code == 200
        assert w.json()["web"] == app_module.NOT_BUILT_NOTE
        assert c.get("/api/v1/instance").status_code == 200

    # dist built -> index + hashed assets same-origin
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>argus-built</html>",
                                     encoding="utf-8")
    (dist / "assets" / "index-abc.js").write_text("console.log(1)",
                                                  encoding="utf-8")
    monkeypatch.setattr(app_module, "WEB_DIST", dist)
    with TestClient(app_module.build_app()) as c:
        assert c.get("/").text == "<html>argus-built</html>"
        assert c.get("/assets/index-abc.js").status_code == 200
        assert c.get("/assets/index-abc.js").text == "console.log(1)"
        # API precedence: contract routes never hit the static fallback
        r = c.get("/api/v1/not-a-route")
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "not-found"
        assert c.get("/ingest").status_code == 405   # zero API behaviour drift
        assert c.get("/whoops").status_code == 404   # honest miss
        # traversal cannot escape the dist root
        assert c.get("/..%2f..%2fetc%2fpasswd").status_code == 404
