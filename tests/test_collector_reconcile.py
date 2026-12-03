"""v0.0.5 T3 — reconciler (對帳臂): messages.id cursor leg, sessions-table
enumeration leg (review F-4), dual-arm merge with count reconciliation,
crash convergence.

Grounding (brief STEP 0): the validation target is the SANDBOX'S OWN
Hermes — /root/replay-home/state.db (journal=delete, 9 sessions / 25
messages, local-* ids, measured 2026-12-02; task-3-report carries the
reality-vs-assumptions table). Machine-truth assertions skip if the file
is absent elsewhere; every other test runs on synthetic-but-schema-
faithful homes built by conftest.make_real_format_home (same table
shapes as the probe-verified format).

Door discipline: most tests drive the REAL door function
(argus.backend.ingest.ingest_events — importer CLI precedent
importer.py:120-126 makes it the sanctioned semantics path); one test
puts real uvicorn HTTP in between; the chaos test runs the backend in a
SEPARATE process so the collector's SIGKILL cannot take the store down.
"""
import json
import sqlite3
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
import uvicorn

from argus.backend import ingest
from argus.backend.app import create_app
from argus.backend.importer import import_home
from argus.backend.storage import Store
from argus.runtimes import hermes as hermes_reader
from collector.config import CollectorConfig
from collector.mapper import CollectorMapper
from collector.plugin_entry import Collector
from collector.reconciler import Reconciler, RUNNING_GRACE_TICKS

REPO = str(Path(__file__).resolve().parent.parent)
SANDBOX_DB = Path("/root/replay-home/state.db")


# ------------------------------------------------------------- helpers

def direct_door(store):
    """The callable front door (no HTTP): exactly what import_home's
    default door runs (ruling R-G)."""
    def post(events, origin):
        return ingest.ingest_events(store, {"events": events, "origin": origin})
    return post


def rec_config(tmp_path, **kw):
    return CollectorConfig(spool_path=tmp_path / "plugin-data" / "spool.jsonl",
                           base_url="http://door.invalid",   # never used
                           background=False,
                           hermes_home=tmp_path / "home", **kw)


def make_reconciler(tmp_path, home, store=None, door=None, **kw):
    cfg = CollectorConfig(spool_path=tmp_path / "plugin-data" / "spool.jsonl",
                          background=False, hermes_home=home, **kw)
    return Reconciler(cfg, home=home, post=door or direct_door(store))


def store_events(store_path):
    con = sqlite3.connect(store_path)
    try:
        return [json.loads(r[0]) for r in
                con.execute("SELECT event FROM canonical ORDER BY run_id, seq")]
    finally:
        con.close()


def slot_set(store_path):
    con = sqlite3.connect(store_path)
    try:
        return set(con.execute("SELECT run_id, seq FROM canonical"))
    finally:
        con.close()


_HOME_DDL = """CREATE TABLE sessions (id TEXT PRIMARY KEY, source TEXT,
    parent_session_id TEXT, started_at REAL, ended_at REAL, end_reason TEXT,
    model TEXT, title TEXT, archived INTEGER DEFAULT 0, hidden INTEGER DEFAULT 0);
CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT,
    role TEXT, content TEXT, tool_name TEXT, tool_call_id TEXT, tool_calls TEXT,
    timestamp REAL);"""


def blank_home(tmp_path, sessions=()):
    """A home whose SESSION rows exist but with NO message rows yet — the
    faithful starting point for interleaved (host-write + hook-fire)
    tests. sessions: [(id, started_at_epoch, parent|None)]."""
    home = tmp_path / "home"
    home.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(home / "state.db")
    con.executescript(_HOME_DDL)
    for sid, started, parent in sessions:
        con.execute("INSERT INTO sessions (id, source, parent_session_id,"
                    " started_at, model) VALUES (?,?,?,?, 'm')",
                    (sid, "subagent" if parent else "oneshot", parent,
                     started))
    con.commit()
    con.close()
    return home


def new_session(home, sid, started, parent=None):
    """Host creates a session row at session start (the moment the
    on_session_start hook fires)."""
    con = sqlite3.connect(home / "state.db")
    con.execute("INSERT INTO sessions (id, source, parent_session_id,"
                " started_at, model) VALUES (?,?,?,?, 'm')",
                (sid, "subagent" if parent else "oneshot", parent, started))
    con.commit()
    con.close()


def append_msg(home, sid, role, text, ts):
    con = sqlite3.connect(home / "state.db")
    con.execute("INSERT INTO messages (session_id, role, content, timestamp)"
                " VALUES (?,?,?,?)", (sid, role, text, ts))
    con.commit()
    con.close()


def finalize_session(home, sid, ended, reason="cli_close"):
    con = sqlite3.connect(home / "state.db")
    con.execute("UPDATE sessions SET ended_at=?, end_reason=? WHERE id=?",
                (ended, reason, sid))
    con.commit()
    con.close()


def two_run_home(tmp_path):
    """parent + child (FK only — the cron-dispatch shape), 5 msg rows,
    fully finalized."""
    from conftest import assistant, make_real_format_home, user
    return make_real_format_home(tmp_path / "home", sessions=[
        {"id": "p1", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:09:00", "end_reason": "cli_close",
         "model": "m", "messages": [
             user("do it", ts="2026-01-01T10:00:01"),
             assistant(calls=[{"name": "terminal",
                               "arguments": {"command": "x"},
                               "result": {"ok": True}, "id": "c1"}],
                       ts="2026-01-01T10:01:00"),
             assistant("done it", ts="2026-01-01T10:02:00"),
         ]},
        {"id": "k1", "parent": "p1", "started_at": "2026-01-01T10:03:00",
         "ended_at": "2026-01-01T10:05:00", "end_reason": "agent_close",
         "model": "m", "messages": [
             user("child task", ts="2026-01-01T10:03:01"),
             assistant("child done", ts="2026-01-01T10:04:00"),
         ]},
    ])


def live_home(tmp_path):
    """One finalized run, chronological rows — the mirror of a
    fully hooks-driven session."""
    from conftest import assistant, make_real_format_home, user
    return make_real_format_home(tmp_path / "home", sessions=[
        {"id": "s1", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:00:05", "end_reason": "cli_close",
         "model": "m", "messages": [
             user("a", ts="2026-01-01T10:00:01"),
             assistant("b", ts="2026-01-01T10:00:02"),
             user("c", ts="2026-01-01T10:00:03"),
             assistant("d", ts="2026-01-01T10:00:04"),
         ]},
    ])


def post_llm(col, sid, role, text):
    col.handle("post_llm_call", session_id=sid,
               user_message=text if role == "user" else "",
               assistant_response=text if role == "assistant" else "")


# -- real-HTTP backend fixture (live arms need the WIRE; reconciler-only
#    tests use the callable door above) -------------------------------------

class _Server:
    def __init__(self, app):
        cfgu = uvicorn.Config(app, host="127.0.0.1", port=0,
                              log_level="warning", lifespan="on")
        self.server = uvicorn.Server(cfgu)
        self.t = threading.Thread(target=self.server.run, daemon=True)
        self.t.start()
        dl = time.time() + 10
        while not self.server.started and time.time() < dl:
            time.sleep(0.02)
        s = self.server.servers[0].sockets[0]
        self.base_url = f"http://{s.getsockname()[0]}:{s.getsockname()[1]}"

    def stop(self):
        self.server.should_exit = True
        self.t.join(timeout=10)


@pytest.fixture
def server_store(tmp_path):
    store = Store(tmp_path / "argus.db")
    server = _Server(create_app(store))
    yield server, store, tmp_path / "argus.db"
    server.stop()


# ------------------------------------------------------ STEP 0: grounding

@pytest.mark.skipif(not SANDBOX_DB.is_file(),
                    reason="sandbox replay-home not present on this machine")
def test_sandbox_hermes_reality_vs_assumptions():
    """Reality check for the report grounding table (machine truth, not a
    fixture): journal IS delete (the WAL citation does not hold HERE),
    messages.id IS the gapless AUTOINCREMENT append order, and the
    reader yields runs from the sandbox home — the design F3 note's '0
    runs' premise is STALE (fixed by the §5 annotation patch)."""
    con = sqlite3.connect(f"file:{SANDBOX_DB}?mode=ro", uri=True)
    try:
        assert con.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        ids = [r[0] for r in con.execute("SELECT id FROM messages ORDER BY id")]
        assert ids == list(range(1, len(ids) + 1)), "messages.id gapless"
        assert con.execute("SELECT count(*) FROM sessions").fetchone()[0] >= 2
    finally:
        con.close()
    runs = hermes_reader.list_runs(SANDBOX_DB.parent)
    assert runs, "the reader sees the sandbox home's runs"


@pytest.mark.skipif(not SANDBOX_DB.is_file(),
                    reason="sandbox replay-home not present on this machine")
def test_reconciler_converges_on_sandbox_snapshot(tmp_path):
    """The cursor legs aimed at the sandbox's OWN db shape: one tick
    imports every row fact, the next is silent (quiescence — mutation
    gate i's target), and the store converges to exactly the importer's
    terminal state, slot for slot."""
    home = tmp_path / "sandbox-copy"
    home.mkdir()
    (home / "state.db").write_bytes(SANDBOX_DB.read_bytes())   # read-only use
    db = tmp_path / "argus.db"
    ref = tmp_path / "ref.db"
    import_home(Store(ref), home)
    rec = make_reconciler(tmp_path, home, store=Store(db))
    s1 = rec.tick()
    assert s1["degraded"] is None and s1["pushed"] > 0 and s1["rejected"] == 0
    s2 = make_reconciler(tmp_path, home, store=Store(db)).tick()
    assert s2["pushed"] == 0, "quiescence on the real snapshot"
    assert slot_set(db) == slot_set(ref)


# ----------------------------------------------------- STEP 1: cursor leg

def test_cursor_pushes_all_once_and_quiesces(tmp_path):
    home = two_run_home(tmp_path)
    db = tmp_path / "argus.db"
    store = Store(db)
    rec = make_reconciler(tmp_path, home, store=store)
    s1 = rec.tick()
    assert s1["pushed"] == s1["accepted"] > 0
    assert s1["duplicate"] == s1["rejected"] == 0
    s2 = rec.tick()
    assert (s2["pushed"], s2["deferred"]) == (0, 0)
    st = json.loads(Path(rec.state_path).read_text())
    n_msgs = sqlite3.connect(home / "state.db").execute(
        "SELECT count(*) FROM messages").fetchone()[0]
    assert st["msg_watermark"] == n_msgs, "watermark == last consumed id"
    assert len(st["session_seen"]) == 2


def test_watermark_persists_across_restart(tmp_path):
    home = two_run_home(tmp_path)
    store = Store(tmp_path / "argus.db")
    make_reconciler(tmp_path, home, store=store).tick()
    rec2 = make_reconciler(tmp_path, home, store=store)   # same state paths
    assert rec2.tick()["pushed"] == 0, "restart replays nothing consumed"


def test_read_your_commits_no_skip_when_rows_commit_during_tick(tmp_path):
    """STEP 1's proof, in-process dual connection. The sandbox target is
    journal=delete (no WAL snapshots to lean on — test_journal_delete
    asserts the mode): correctness rides on the monotone AUTOINCREMENT id
    + the contiguous-frontier advance rule. A row committed while tick #1
    is between its SELECT and its state save sits STRICTLY ABOVE the
    tick's watermark and is consumed by tick #2 exactly once."""
    home = two_run_home(tmp_path)
    db = tmp_path / "argus.db"
    store = Store(db)
    fired = {"n": 0}

    def spy_post(events, origin):
        fired["n"] += 1
        if fired["n"] == 1:                       # mid-tick host commit
            late = sqlite3.connect(home / "state.db")
            late.execute("INSERT INTO messages (session_id, role, content,"
                         " timestamp) VALUES (?,?,?,?)",
                         ("p1", "user", "late commit", 1767268800.0))
            late.commit()
            late.close()
        return ingest.ingest_events(store, {"events": events, "origin": origin})

    rec = Reconciler(rec_config(tmp_path), home=home, post=spy_post)
    s1 = rec.tick()
    late_id = sqlite3.connect(home / "state.db").execute(
        "SELECT id FROM messages WHERE content = 'late commit'").fetchone()[0]
    st_mid = json.loads(Path(rec.state_path).read_text())
    assert st_mid["msg_watermark"] < late_id, "cursor stayed below the late row"
    s2 = rec.tick()
    assert s2["pushed"] > 0, "the committed-during-tick row is NOT skipped"
    got = [e for e in store_events(db)
           if e["payload"].get("text") == "late commit"]
    assert len(got) == 1, "consumed exactly once, no duplicate"
    st = json.loads(Path(rec.state_path).read_text())
    assert st["msg_watermark"] == late_id


def test_journal_delete_cursor_note(tmp_path):
    """The fixture target measures journal=delete — same mode as the
    sandbox's own state.db (report grounding): delete-mode + single-writer
    append still gives the cursor its no-skip property (monotone ids)."""
    home = two_run_home(tmp_path)
    con = sqlite3.connect(home / "state.db")
    try:
        assert con.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    finally:
        con.close()


# ------------------------------------------ STEP 2: sessions leg (F-4)

def f4_home(tmp_path):
    """Reviewer F-4's constructed shape: a ZERO-MESSAGE child session
    spawned by a path that writes no delegate_task call row (cron/
    background dispatch). The messages cursor cannot see it (no message
    rows exist) and the hooks arm suppressed it (subagent_start missed —
    this home receives NO hook traffic at all in the test)."""
    home = tmp_path / "home"
    home.mkdir()
    con = sqlite3.connect(home / "state.db")
    con.executescript(_HOME_DDL)
    con.execute("INSERT INTO sessions (id, source, started_at, ended_at,"
                " end_reason, model) VALUES ('cron_parent','oneshot',100.0,"
                "200.0,'cli_close','m')")
    con.execute("INSERT INTO messages (session_id, role, content, timestamp)"
                " VALUES ('cron_parent','user','kickoff',101.0)")
    con.execute("INSERT INTO sessions (id, source, parent_session_id,"
                " started_at, ended_at, end_reason, model) VALUES"
                " ('zero_child','subagent','cron_parent',150.0,160.0,"
                "'agent_close','m')")        # ZERO message rows — invisible
    con.commit()                              # to the messages.id cursor
    con.close()
    return home


def test_f4_zero_message_child_caught_by_sessions_leg(tmp_path):
    home = f4_home(tmp_path)
    db = tmp_path / "argus.db"
    store = Store(db)
    s = make_reconciler(tmp_path, home, store=store).tick()
    evs = store_events(db)
    spawn = [e for e in evs if e["kind"] == "worker_spawned"
             and e["trace"].get("worker_id") == "zero_child"]
    status = [e for e in evs if e["kind"] == "worker_status"
              and e["trace"].get("worker_id") == "zero_child"]
    assert len(spawn) == 1 and len(status) == 1, \
        "the sessions-table leg is the ONLY arm that can see this child"
    assert spawn[0]["trace"]["run_id"] == "cron_parent", "rooted via the FK"
    assert status[0]["payload"]["status"] in ("done", "unknown")
    assert s["deferred"] == 0, "the finalized row settles in one tick"


def test_f4_child_appearing_mid_flight_caught(tmp_path):
    """The child row appears AFTER the parent's rows were consumed — the
    enumeration leg must catch rows that materialize late, without any
    message ids above the watermark existing for them."""
    home = blank_home(tmp_path, sessions=[("p2", 100.0, None)])
    append_msg(home, "p2", "user", "work", 101.0)
    db = tmp_path / "argus.db"
    store = Store(db)
    rec = make_reconciler(tmp_path, home, store=store)
    finalize_session(home, "p2", 110.0, "cli_close")   # parent closes
    rec.tick()
    con = sqlite3.connect(home / "state.db")            # late cron child,
    con.execute("INSERT INTO sessions (id, source, parent_session_id,"
                " started_at, ended_at, end_reason, model) VALUES"
                " ('late_kid','subagent','p2',105.0,106.0,'agent_close','m')")
    con.commit()
    con.close()
    s = rec.tick()
    assert any(e["trace"].get("worker_id") == "late_kid"
               for e in store_events(db))
    assert s["pushed"] > 0 or s["accepted"] > 0


def test_sessions_leg_running_grace_then_finalize(tmp_path):
    """A still-running session row defers for the grace window (the hooks
    arm owns live runs), then its snapshot is pushed; a later content
    change re-pushes and the seq-conflict dead-letter is the honest
    terminal (stored rows are never mutated — the importer's own re-import
    rule, ingest.py 'Re-import policy', has the same shape)."""
    home = f4_home(tmp_path)
    db = tmp_path / "argus.db"
    store = Store(db)
    con = sqlite3.connect(home / "state.db")
    con.execute("INSERT INTO sessions (id, source, started_at, model)"
                " VALUES ('still_running','oneshot',170.0,'m')")
    con.commit()
    con.close()
    rec = make_reconciler(tmp_path, home, store=store)
    rec.tick()
    assert not any(e["source"]["native_id"] == "still_running"
                   for e in store_events(db)), "grace: not yet pushed"
    for _ in range(RUNNING_GRACE_TICKS):
        rec.tick()
    assert any(e["source"]["native_id"] == "still_running"
               for e in store_events(db)), "grace expired -> snapshot pushed"
    finalize_session(home, "still_running", 190.0)
    s = rec.tick()
    assert s["rejected"] >= 1
    dl = Path(rec.config.dead_letter_path)
    lines = [json.loads(l) for l in dl.read_text().splitlines()]
    assert any(l["reason"].startswith("reconcile-seq-conflict") for l in lines)
    s2 = rec.tick()
    assert s2["pushed"] == 0, "the dead-letter is terminal, not a loop"


# --------------------------------------------- STEP 3: dual-arm merge

def test_live_first_reconcile_skips_covered_zero_rejected(tmp_path, server_store):
    """Hooks-first arm delivered everything and pump settled it into the
    LEDGER (interleaved host writes, faithful to the real host): the
    reconcile pass pushes NOTHING for covered slots — rejected minimized
    to ZERO, no dead-letter storm, cursor still advances."""
    server, store, db_path = server_store
    home = blank_home(tmp_path, sessions=[])              # empty db at start
    cfg = CollectorConfig(spool_path=tmp_path / "p" / "spool.jsonl",
                          base_url=server.base_url, background=False,
                          hermes_home=home)
    col = Collector(cfg, mapper=CollectorMapper(cfg),
                    reconciler=Reconciler(cfg, home=home))
    col.handle("on_session_start", session_id="s1", model="m")
    new_session(home, "s1", 1767261600.0)
    for i, (role, text) in enumerate([("user", "a"), ("assistant", "b"),
                                      ("user", "c"), ("assistant", "d")]):
        append_msg(home, "s1", role, text, 1767261601.0 + i)
        post_llm(col, "s1", role, text)
    finalize_session(home, "s1", 1767261610.0)
    col.handle("on_session_end", session_id="s1", completed=True,
               reason="cli_close")
    stats = col.pump()
    assert stats["failed"] is False and stats["posted"] == 6
    tick = col.reconcile_tick()
    assert tick["rejected"] == 0
    assert tick["pushed"] == 0 and tick["skipped_covered"] >= 6
    s2 = col.reconcile_tick()
    assert s2["pushed"] == 0


def test_f_r1_grace_expiry_under_live_stream_poisons_nothing(tmp_path,
                                                             server_store):
    """F-R1 regression — RED at BASE e90e5d0 (proven in /tmp with the
    reviewer's control hash), GREEN with the ledger-live defer rule.
    The run OUTLIVES RUNNING_GRACE_TICKS reconcile ticks while the hooks
    arm keeps delivering it. At BASE the grace-expired unended snapshot's
    tail rank == the live mapper's next seq slot, so the next hook event
    answers rejected (seq-conflict), dead-letters, and the fact is lost
    from canonical until a full importer re-run — the design §1「讓位
    hooks arm」guarantee, violated structurally. Now: zero seq-conflict
    dead-letters, and the final canonical table is importer-slot-exact."""
    server, store, db_path = server_store
    home = blank_home(tmp_path, sessions=[])
    cfg = CollectorConfig(spool_path=tmp_path / "p" / "spool.jsonl",
                          base_url=server.base_url, background=False,
                          hermes_home=home)
    col = Collector(cfg, mapper=CollectorMapper(cfg),
                    reconciler=Reconciler(cfg, home=home))
    col.handle("on_session_start", session_id="w", model="m")
    new_session(home, "w", 1767261600.0)
    for i, (role, text) in enumerate([("user", "pre-1"),
                                       ("assistant", "pre-2")]):
        append_msg(home, "w", role, text, 1767261601.0 + i)
        post_llm(col, "w", role, text)
    stats = col.pump()
    assert stats["failed"] is False and stats["rejected"] == 0
    # the run stays OPEN past the grace line — no on_session_end yet
    for _ in range(RUNNING_GRACE_TICKS + 1):
        col.reconcile_tick()
    assert not any(e["kind"] == "run_status"
                   and "running" in json.dumps(e["payload"])
                   for e in store_events(db_path)), \
        "grace expiry with a live arm must NOT snapshot-push the unended status"
    # hooks arm keeps streaming the SAME open run
    append_msg(home, "w", "assistant", "during-open", 1767261650.0)
    post_llm(col, "w", "assistant", "during-open")
    stats = col.pump()
    assert stats["rejected"] == 0, "F-R1: the grace-expired snapshot " \
        "poisoned the live arm's next slot"
    # close the run normally: db finalizes AND the live arm fires end
    finalize_session(home, "w", 1767261700.0)
    col.handle("on_session_end", session_id="w", completed=True,
               reason="cli_close")
    stats = col.pump()
    assert stats["rejected"] == 0
    for _ in range(3):
        col.reconcile_tick()
    dl = Path(cfg.dead_letter_path)
    assert not dl.exists() or not dl.read_text().strip(), \
        "zero dead-letters across the whole grace-crossing shape"
    ref = tmp_path / "ref.db"
    import_home(Store(ref), home)
    assert slot_set(db_path) == slot_set(ref), \
        "dual-arm terminal canonical == importer, slot for slot"
    texts = {e["payload"].get("text") for e in store_events(db_path)}
    assert {"pre-1", "pre-2", "during-open"} <= texts, "no live fact lost"


def test_plugin_down_gap_filled_by_reconcile(tmp_path):
    """The design §1 promise: sessions that happened while the plugin
    arm was down are completed by the reconciler — db-native content,
    origin='reconcile' provenance, every event accepted."""
    home = live_home(tmp_path)
    db = tmp_path / "argus.db"
    store = Store(db)
    s = make_reconciler(tmp_path, home, store=store).tick()
    assert s["accepted"] == s["pushed"] > 0 and s["rejected"] == 0
    evs = store_events(db)
    assert all(e["metadata"]["origin"] == "reconcile" for e in evs), \
        "provenance marker on EVERY reconcile-pushed event (gate iii)"
    assert all(e["source"]["raw_ref"].startswith("raw://reconcile/")
               for e in evs), "own dataset per ruling R-H"


def test_provenance_batches_carry_historical_import_origin(tmp_path):
    """Gate iii's wire twin: the BATCH-level origin stays inside the
    door's existing enum (historical_import — replays of durable state);
    'reconcile' rides event metadata (F2 ruling), never a new field."""
    seen = []
    home = live_home(tmp_path)

    def spy(events, origin):
        seen.append(origin)
        return (200, {"results": [{"index": i, "event_id": e["event_id"],
                                   "disposition": "accepted"}
                                  for i, e in enumerate(events)]})
    cfg = CollectorConfig(spool_path=tmp_path / "p" / "spool.jsonl",
                          background=False, hermes_home=home)
    Reconciler(cfg, home=home, post=spy).tick()
    assert seen and set(seen) == {"historical_import"}


def test_importer_onboarded_home_overlap_dead_letters_terminal(tmp_path):
    """THE CHOSEN SHAPE (report §shape): importer first (onboarding), the
    reconcile arm meets an EMPTY ledger -> every overlap slot refuses as
    seq-conflict ONCE, dead-letters, and the cursor advances — the second
    tick is silent (no retry storm, dead-letter file stops growing)."""
    home = live_home(tmp_path)
    db = tmp_path / "argus.db"
    store = Store(db)
    import_home(store, home)
    rec = make_reconciler(tmp_path, home, store=store)
    s1 = rec.tick()
    assert s1["rejected"] == s1["pushed"] > 0
    assert s1["dead_lettered"] == s1["rejected"]
    s2 = rec.tick()
    assert s2["pushed"] == 0, "dead-letter is terminal, not a loop"
    dl = Path(rec.config.dead_letter_path)
    assert sum(1 for _ in dl.read_text().splitlines()) == s1["dead_lettered"]
    ref = tmp_path / "ref.db"
    import_home(Store(ref), home)
    assert slot_set(db) == slot_set(ref)      # store rows untouched


def test_run_id_derivation_identical_across_arms(tmp_path):
    """Design §1 identity clause: same session -> same run_id for both
    arms (root FK walk == importer _root_of; pinned by T1 for the live
    arm, pinned HERE between importer and reconcile arms)."""
    home = two_run_home(tmp_path)
    db = tmp_path / "argus.db"
    ref_db = tmp_path / "ref.db"
    import_home(Store(ref_db), home)
    import sqlite3 as sq
    imp_runs = {r[0] for r in sq.connect(ref_db).execute(
        "SELECT DISTINCT run_id FROM canonical")}
    make_reconciler(tmp_path, home, store=Store(db)).tick()
    rec_runs = {r[0] for r in sq.connect(db).execute(
        "SELECT DISTINCT run_id FROM canonical")}
    assert imp_runs == rec_runs == {"p1"}
    assert all(e["trace"]["run_id"] == "p1" for e in store_events(db))


# ------------------------------------------- dual-arm artifact equality


def _artifact_home(tmp_path):
    """One root + one child: write_file (root), patch (child), negatives
    (read_file in root, execute_code redirect in child)."""
    from conftest import (assistant, call, make_real_format_home, user)
    return make_real_format_home(tmp_path / "home", sessions=[
        {"id": "root", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:09:00", "end_reason": "cli_close",
         "model": "m", "messages": [
             user("produce the note", ts="2026-01-01T10:00:01"),
             assistant(calls=[
                 call("write_file", arguments={"path": "notes/root.md",
                                               "content": "hi"},
                      result={"ok": True}),
                 call("read_file", arguments={"path": "x.py"},
                      result={"ok": True})],
                 ts="2026-01-01T10:01:00"),
         ]},
        {"id": "kid", "parent": "root", "started_at": "2026-01-01T10:02:00",
         "ended_at": "2026-01-01T10:05:00", "end_reason": "agent_close",
         "model": "m", "messages": [
             user("patch the config", ts="2026-01-01T10:02:01"),
             assistant(calls=[
                 call("execute_code",
                      arguments={"code": "echo hi > /tmp/trap"},
                      result={"ok": True}),
                 call("patch", arguments={"path": "cfg/app.toml",
                                          "old_string": "a",
                                          "new_string": "b"},
                      result={"ok": True})],
                 ts="2026-01-01T10:03:00"),
         ]},
    ])


def _artifact_multiset(events):
    """The convergence key (design §3.2): path x artifact_kind x worker —
    ids/seq positions are path-dependent and deliberately NOT compared."""
    from collections import Counter
    return Counter((e["payload"]["path"], e["payload"]["artifact_kind"],
                    e["trace"].get("worker_id"))
                   for e in events if e["kind"] == "artifact")


def test_dual_arm_artifact_multisets_are_equal(tmp_path):
    """REVIEW FOCUS 5: one session driven through the importer arm vs the
    collector (hooks) arm -> the artifact multisets converge equal.
    The grammar table is the shared single source; this test is the
    convergence proof, not another table test."""
    home = _artifact_home(tmp_path)
    ref_db = tmp_path / "ref.db"
    res = import_home(Store(ref_db), home)
    assert res["rejected"] == 0

    db = tmp_path / "live.db"
    store = Store(db)
    m = CollectorMapper(rec_config(tmp_path))
    door = direct_door(store)
    live_events = []
    live_events += m.map_hook("on_session_start", session_id="root",
                              model="m")
    live_events += m.map_hook("post_llm_call", session_id="root",
                              user_message="produce the note",
                              assistant_response="")
    live_events += m.map_hook("pre_tool_call", session_id="root",
                              tool_name="write_file",
                              args={"path": "notes/root.md", "content": "hi"},
                              tool_call_id="l1")
    live_events += m.map_hook("post_tool_call", session_id="root",
                              tool_name="write_file", result="written",
                              status="ok", tool_call_id="l1")
    live_events += m.map_hook("pre_tool_call", session_id="root",
                              tool_name="read_file", args={"path": "x.py"},
                              tool_call_id="l2")
    live_events += m.map_hook("subagent_start", parent_session_id="root",
                              child_session_id="kid",
                              child_goal="patch the config")
    live_events += m.map_hook("pre_tool_call", session_id="kid",
                              tool_name="execute_code",
                              args={"code": "echo hi > /tmp/trap"},
                              tool_call_id="l3")
    live_events += m.map_hook("pre_tool_call", session_id="kid",
                              tool_name="patch",
                              args={"path": "cfg/app.toml", "old_string": "a",
                                    "new_string": "b"},
                              tool_call_id="l4")
    live_events += m.map_hook("post_tool_call", session_id="kid",
                              tool_name="patch", result="patched",
                              status="ok", tool_call_id="l4")
    live_events += m.map_hook("subagent_stop", parent_session_id="root",
                              child_session_id="kid",
                              child_status="completed")
    live_events += m.map_hook("on_session_end", session_id="root",
                              completed=True, reason="cli_close")
    status, body = door(live_events, "live")
    assert status == 200
    assert all(r["disposition"] == "accepted" for r in body["results"])
    store.close()

    imp = _artifact_multiset(store_events(ref_db))
    liv = _artifact_multiset(store_events(db))
    assert imp == liv
    # both arms saw the same positives AND the same negatives (redirect
    # execute_code + read_file produced nothing on either path)
    assert imp == {("notes/root.md", "file", "root"): 1,
                   ("cfg/app.toml", "file", "kid"): 1}


def test_reconcile_arm_artifacts_flow_and_quiesce(tmp_path):
    """builder-check #8 (third arm): the Reconciler shares spec.canonicalize
    with the importer, so artifacts flow through its door automatically —
    the same multiset as the importer arm, and the second tick quiesces
    (no dead-letter/conflict surface once the ledger covers the rows)."""
    home = _artifact_home(tmp_path)
    ref_db = tmp_path / "ref.db"
    import_home(Store(ref_db), home)

    db = tmp_path / "rec.db"
    store = Store(db)
    rec = make_reconciler(tmp_path, home, store=store)
    st1 = rec.tick()
    assert st1["pushed"] > 0 and st1["rejected"] == 0
    store.close()
    assert _artifact_multiset(store_events(db)) == \
        _artifact_multiset(store_events(ref_db))
    st2 = make_reconciler(tmp_path, home, store=Store(db)).tick()
    assert st2["pushed"] == 0, "artifact facts included, the arm quiesces"


# ------------------------------------------------- chaos + SIGKILL (S3)

BACKEND_SCRIPT = '''
import sys, threading, time
from pathlib import Path
sys.path.insert(0, {repo!r})
import uvicorn
from argus.backend.app import create_app
from argus.backend.storage import Store
port_file, db_path = sys.argv[1], sys.argv[2]
store = Store(Path(db_path))
server = uvicorn.Server(uvicorn.Config(create_app(store), host="127.0.0.1",
                                       port=0, log_level="error"))
t = threading.Thread(target=server.run, daemon=True)
t.start()
deadline = time.time() + 25
while not server.started and time.time() < deadline:
    time.sleep(0.02)
Path(port_file).write_text(str(server.servers[0].sockets[0].getsockname()[1]))
while True:
    time.sleep(0.1)
'''

DRIVER_SCRIPT = '''
import json, sqlite3, sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, {repo!r})
from collector.config import CollectorConfig
from collector.mapper import CollectorMapper
from collector.plugin_entry import Collector
from collector.reconciler import Reconciler

home_dir, tally, marker, phase = (Path(p) for p in sys.argv[1:5])
phase = str(phase)   # Path("1") == "1" is False — compare as text
port = Path(sys.argv[5]).read_text().strip()
base_url = f"http://127.0.0.1:{{port}}"
plan = json.loads((home_dir / "plan.json").read_text())
con = sqlite3.connect(home_dir / "state.db")

def epoch(iso):
    return datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).timestamp()

def record(entry):
    with tally.open("a") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\\n")

def cfg_for(spdir):
    return CollectorConfig(base_url=base_url, background=False,
                           spool_path=spdir / "spool.jsonl", hermes_home=home_dir)

if phase == "1":
    cfg = cfg_for(home_dir.parent / "p1")
    col = Collector(cfg, mapper=CollectorMapper(cfg))   # db: session row only,
    # runA predates the plugin load: NO on_session_start in this window
    for i, (sid, role, text, ts) in enumerate(plan[:20]):
        con.execute("INSERT INTO messages (session_id, role, content,"
                    " timestamp) VALUES (?,?,?,?)", (sid, role, text, epoch(ts)))
        con.commit()
        if i < 14:                       # hooks covered only the first 14
            col.handle("post_llm_call", session_id=sid,
                       user_message=text if role == "user" else "",
                       assistant_response=text if role == "assistant" else "")
    res = col.pump()
    record({{"arm": "live", "results": res["results"]}})
    marker.write_text("MID")
    # deterministic crash window: the reconcile tick POSTs chunk #1 to the
    # door, waits for GO the parent will NEVER send (SIGKILL instead) ->
    # door-acked, state file NOT saved.
    rec = Reconciler(cfg, home=home_dir)
    orig = rec._post
    state = {{"n": 0}}
    def post(events, origin):
        state["n"] += 1
        out = orig(events, origin)
        if state["n"] == 1:
            (home_dir.parent / "tick1done").write_text("x")
            while not (home_dir.parent / "GO").exists():
                time.sleep(0.01)
        return out
    rec._post = post
    rec.tick()
    while True:
        time.sleep(0.05)
else:
    cfg = cfg_for(home_dir.parent / "p1")   # SAME state dir as phase 1:
    # the restart continuity the reconciler is all about (manifest ids +
    # ledger persist; the door-acked pre-kill batch must replay as
    # DUPLICATE, never as fresh event_ids).
    col = Collector(cfg, mapper=CollectorMapper(cfg))
    for sid, role, text, ts in plan[20:]:     # host keeps talking while the
        con.execute("INSERT INTO messages (session_id, role, content,"    # plugin
                    " timestamp) VALUES (?,?,?,?)", (sid, role, text, epoch(ts)))
        con.commit()                            # arm was OFF
    for sid, role, text, ts in plan[20:]:
        col.handle("post_llm_call", session_id=sid,
                   user_message=text if role == "user" else "",
                   assistant_response=text if role == "assistant" else "")
    now = time.time()
    con.execute("UPDATE sessions SET ended_at=?, end_reason='cli_close'"
                " WHERE id='runA'", (now + 5,))
    con.commit()
    col.handle("on_session_end", session_id="runA", completed=True,
               reason="cli_close")
    res = col.pump()
    record({{"arm": "live", "results": res["results"]}})
    rec = Reconciler(cfg, home=home_dir)
    for i in range(12):
        st = rec.tick()
        record({{"arm": "reconcile", "tick": i, **st}})
        if st["pushed"] == 0 and st["deferred"] == 0:
            break
    marker.write_text("DONE")
'''


def _spawn_backend(tmp_path):
    port_file = tmp_path / "backend.port"
    script = tmp_path / "backend.py"
    script.write_text(BACKEND_SCRIPT.format(repo=REPO))
    proc = subprocess.Popen(
        [sys.executable, str(script), str(port_file), str(tmp_path / "argus.db")],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env={**__import__("os").environ, "PYTHONPATH": REPO})
    deadline = time.time() + 30
    while not port_file.exists() and time.time() < deadline:
        time.sleep(0.05)
    assert port_file.exists(), "test backend did not start"
    return proc


def test_40_event_dual_arm_chaos_with_sigkill_converges(tmp_path):
    t0 = datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc).timestamp()
    plan = [["runA", "user" if i % 2 == 0 else "assistant",
             f"event-{i:03d}",
             datetime.fromtimestamp(t0 + i * 2, timezone.utc).isoformat()]
            for i in range(46)]
    backend = _spawn_backend(tmp_path)
    try:
        home = tmp_path / "home"
        home.mkdir()
        con = sqlite3.connect(home / "state.db")
        con.executescript(_HOME_DDL)
        con.execute("INSERT INTO sessions (id, source, started_at, model)"
                    " VALUES ('runA','oneshot',?,'m')", (t0,))
        con.commit()
        con.close()
        (home / "plan.json").write_text(json.dumps(plan))
        driver = tmp_path / "driver.py"
        driver.write_text(DRIVER_SCRIPT.format(repo=REPO))
        tally = tmp_path / "tally.jsonl"

        d1 = subprocess.Popen(
            [sys.executable, str(driver), str(home), str(tally),
             str(tmp_path / "m1"), "1", str(tmp_path / "backend.port")],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            env={**__import__("os").environ, "PYTHONPATH": REPO})
        deadline = time.time() + 60
        while not (tmp_path / "tick1done").exists() and time.time() < deadline:
            time.sleep(0.02)
        assert (tmp_path / "tick1done").exists(), "kill window never opened"
        d1.kill()                           # SIGKILL mid-reconcile-push
        d1.wait(timeout=10)                 # (F-R4b: the old
        # `!= 0 or True` was tautological — the kill's FACT is proven by
        # every assert below riding on the crashed-mid-push state file.)

        d2 = subprocess.Popen(
            [sys.executable, str(driver), str(home), str(tally),
             str(tmp_path / "m2"), "2", str(tmp_path / "backend.port")],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            env={**__import__("os").environ, "PYTHONPATH": REPO})
        rc2 = d2.wait(timeout=120)
        assert rc2 == 0 and (tmp_path / "m2").read_text().strip() == "DONE"

        # ---- count reconciliation over BOTH arms across the crash
        submitted = {"accepted": 0, "duplicate": 0, "rejected": 0}
        reconcile_ticks = []
        for line in tally.read_text().splitlines():
            rec = json.loads(line)
            if rec["arm"] == "live":
                for res in rec["results"]:
                    submitted["produced"] = submitted.get("produced", 0) + 1
                    d = res["disposition"]
                    submitted[d] = submitted.get(d, 0) + 1
            else:
                reconcile_ticks.append(rec)
                submitted["produced"] = submitted.get("produced", 0) + rec["pushed"]
                for k in ("accepted", "duplicate", "rejected"):
                    submitted[k] = submitted.get(k, 0) + rec[k]
        assert submitted["produced"] >= 40, f"chaos scale: {submitted}"
        assert (submitted["accepted"] + submitted["duplicate"]
                + submitted["rejected"] == submitted["produced"]), \
            f"every produced event lands a terminal door disposition: {submitted}"
        assert (submitted["produced"], submitted["accepted"],
                submitted["duplicate"], submitted["rejected"]) == (48, 42, 6, 0), \
            (f"F-R2: this kill window is marker-gated and was measured "
             f"5/5 deterministic at this tally; a move means the "
             f"reconcile/live interplay changed: {submitted}")

        # ---- no row lost: every event text exists in the store
        texts = {e["payload"].get("text") for e in store_events(tmp_path / "argus.db")}
        missing = [row[2] for row in plan if row[2] not in texts]
        assert not missing, f"rows skipped across the crash: {missing}"

        # ---- quiescence: the FINAL reconcile tick saw an empty world
        assert reconcile_ticks[-1]["pushed"] == 0
        assert reconcile_ticks[-1]["deferred"] == 0
        print("CHAOS-COUNTS", json.dumps(submitted, sort_keys=True))

        # ---- the store's facts converge to the importer's terminal state
        ref = tmp_path / "ref.db"
        import_home(Store(ref), home)
        ref_texts = {e["payload"].get("text") for e in store_events(ref)}
        assert texts == ref_texts, "dual-arm terminal state == importer state"
        # EXACT fact count (no double-fact slipped through the sig dedup,
        # nothing silently dropped): canonical rows == importer's.
        assert len(store_events(tmp_path / "argus.db")) == len(store_events(ref))
        dl_file = tmp_path / "p1" / "dead_letter.jsonl"
        dl_n = sum(1 for _ in dl_file.read_text().splitlines()) if dl_file.exists() else 0
        assert dl_n == submitted["rejected"], "dead-letter == rejected, bounded"
    finally:
        backend.kill()
        backend.wait(timeout=10)


# ------------------------------------------------------ STEP 4: degrade

def test_importer_only_fallback_is_the_untouched_path(tmp_path):
    """reconcile_enabled=False: the collector opens NO door from the
    reconcile side — importer-only == v0.0.4.x behavior, untouched."""
    home = live_home(tmp_path)
    calls = []
    cfg = CollectorConfig(spool_path=tmp_path / "p" / "spool.jsonl",
                          background=False, hermes_home=home,
                          reconcile_enabled=False)
    rec = Reconciler(cfg, home=home,
                     post=lambda ev, org: (calls.append(org),
                                           (200, {"results": []}))[1])
    s = rec.tick()
    assert s["disabled"] is True and calls == []
    col = Collector(cfg)
    assert col.reconciler is None
    store = Store(tmp_path / "argus.db")
    out = import_home(store, home)            # pure importer path still works
    assert out["accepted"] > 0 and out["rejected"] == 0


def test_hooks_only_db_unreachable_spool_chain_untouched(tmp_path, server_store):
    """state.db missing: tick() degrades softly (a string, not a raise);
    the hooks arm — T2's spool + dead-letter chain — keeps delivering;
    nothing about v0.0.4.x behavior changes except the reconcile summary."""
    server, store, db_path = server_store
    missing_home = tmp_path / "no-home"
    missing_home.mkdir()
    cfg = CollectorConfig(spool_path=tmp_path / "p" / "spool.jsonl",
                          base_url=server.base_url, background=False,
                          hermes_home=missing_home)
    col = Collector(cfg, mapper=CollectorMapper(cfg),
                    reconciler=Reconciler(cfg, home=missing_home))
    col.handle("on_session_start", session_id="z", model="m")
    s = col.reconcile_tick()
    assert s["degraded"] == "db-unreachable"
    stats = col.pump()
    assert stats["posted"] == 1 and stats["failed"] is False
    assert col.status()["reconcile"]["enabled"] is True     # status wiring
    assert col.status()["dead_letter"] == 0


def test_seed_mapper_seq_closes_post_drain_crash_window(tmp_path, server_store):
    """task-2-report concern closure, the F-4-adjacent window: after the
    full drain + crash the fresh Collector's mapper continues PAST the
    db-side high water, so post-restart hooks land on FREE slots
    (accepted) instead of dead-lettering the run's tail."""
    server, store, db_path = server_store
    home = live_home(tmp_path)
    make_reconciler(tmp_path, home, store=store).tick()  # arm-2 filled slots
    cfg = CollectorConfig(spool_path=tmp_path / "p2" / "spool.jsonl",
                          base_url=server.base_url, background=False,
                          hermes_home=home)
    col = Collector(cfg, mapper=CollectorMapper(cfg),
                    reconciler=Reconciler(cfg, home=home))
    assert col.mapper._seq.get("s1", 0) >= 6, "seeded past the db run size"
    append_msg(home, "s1", "user", "e", 1767261700.0)
    post_llm(col, "s1", "user", "e")
    stats = col.pump()
    assert stats["rejected"] == 0
    assert any(r["disposition"] == "accepted" for r in stats["results"])


def test_pump_writes_ledger_slots_reconcile_reads(tmp_path, server_store):
    server, store, db_path = server_store
    home = blank_home(tmp_path, sessions=[])
    cfg = CollectorConfig(spool_path=tmp_path / "p" / "spool.jsonl",
                          base_url=server.base_url, background=False,
                          hermes_home=home)
    col = Collector(cfg, mapper=CollectorMapper(cfg),
                    reconciler=Reconciler(cfg, home=home))
    col.handle("on_session_start", session_id="s1", model="m")
    new_session(home, "s1", 1767261600.0)
    for i, (role, text) in enumerate([("user", "a"), ("assistant", "b")]):
        append_msg(home, "s1", role, text, 1767261601.0 + i)
        post_llm(col, "s1", role, text)
    col.pump()
    lines = [json.loads(l) for l in
             Path(cfg.ledger_path).read_text().splitlines()]
    assert len(lines) == 3
    assert all(l["origin"] == "live" and l["disposition"] == "accepted"
               for l in lines)
    assert {(l["run_id"], l["seq"]) for l in lines} == {("s1", 0), ("s1", 1),
                                                        ("s1", 2)}
    st = col.status()
    assert st["reconcile"]["enabled"] is True
    assert "msg_watermark" in st["reconcile"]


def test_real_http_end_to_end(tmp_path):
    """One test over the ACTUAL wire: uvicorn port 0; reconcile batches
    arrive through POST /ingest — the door's HTTP twin end to end."""
    home = two_run_home(tmp_path)
    store = Store(tmp_path / "argus.db")

    class _S:
        def __init__(self, app):
            cfgu = uvicorn.Config(app, host="127.0.0.1", port=0,
                                  log_level="warning", lifespan="on")
            self.server = uvicorn.Server(cfgu)
            self.t = threading.Thread(target=self.server.run, daemon=True)
            self.t.start()
            dl = time.time() + 10
            while not self.server.started and time.time() < dl:
                time.sleep(0.02)
            s = self.server.servers[0].sockets[0]
            self.url = f"http://{s.getsockname()[0]}:{s.getsockname()[1]}"

        def stop(self):
            self.server.should_exit = True
            self.t.join(timeout=10)

    srv = _S(create_app(store))
    try:
        cfg = CollectorConfig(spool_path=tmp_path / "pd" / "spool.jsonl",
                              base_url=srv.url, background=False,
                              hermes_home=home)
        rec = Reconciler(cfg, home=home)              # DEFAULT transport
        s = rec.tick()
        assert s["degraded"] is None and s["pushed"] > 0
        assert slot_set(tmp_path / "argus.db")
        assert rec.tick()["pushed"] == 0
    finally:
        srv.stop()
