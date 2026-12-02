"""v0.0.5 T4 — C2 delivered-ledger trim (task-3-report concern C2).

The rule (config.py comment + reconciler.trim_ledger docstring are the
single fact source): OPEN runs keep EVERY line (F-R1 defer evidence —
mutation gate (ii) makes this half bite); CLOSED runs (an accepted
live-origin run_status line exists — the hooks arm's own end-of-run
fact, which by construction sits in that run's tail, so the
classification is a fixed point) keep their last N lines. Compaction
fires from pump() only past a line-count trigger.

The no-lost-truth claim is tested, not asserted: after a forced trim,
the dual-arm convergence terminal is IDENTICAL to the importer's
(store slot-for-slot), with any extra pushes landing as VISIBLE
seq-conflict dead-letters that quiesce on the next tick — the cursor +
manifest + session-hash legs, not the ledger, are what guard coverage
(C2's own analysis).
"""
import json
from pathlib import Path

import pytest

from argus.backend.app import create_app
from argus.backend.importer import import_home
from argus.backend.storage import Store
from collector.config import CollectorConfig
from collector.mapper import CollectorMapper
from collector.plugin_entry import Collector
from collector.reconciler import (Reconciler, RUNNING_GRACE_TICKS,
                                 append_ledger, compact_ledger, trim_ledger)

from test_collector_reconcile import (_Server, append_msg, blank_home,
                                      finalize_session, new_session,
                                      post_llm, slot_set, store_events)


@pytest.fixture
def server_store(tmp_path):
    store = Store(tmp_path / "argus.db")
    server = _Server(create_app(store))
    yield server, store, tmp_path / "argus.db"
    server.stop()


def _ledger_lines(path):
    if not Path(path).exists():
        return []
    return [json.loads(ln) for ln in
            Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]


def _rec(run, kind, disp="accepted", origin="live", sig="s"):
    return {"run_id": run, "kind": kind, "disposition": disp,
            "origin": origin, "sig": sig}


# ------------------------------------------------------- the pure rule

def test_trim_ledger_rule_closed_tail_open_keep():
    records = ([_rec("open", "message") for _ in range(5)]
               + [_rec("closed", "message") for _ in range(20)]
               + [_rec("closed", "run_status")])
    out = trim_ledger(records, closed_tail=8)
    runs = {}
    for r in out:
        runs[r["run_id"]] = runs.get(r["run_id"], 0) + 1
    assert runs == {"open": 5, "closed": 8}          # open untouched
    # the surviving closed tail contains the run_status closer itself —
    # the fixed point that makes repeated compaction stable:
    assert trim_ledger(out, closed_tail=8) == out
    # a never-closed run can NEVER be trimmed even with one ancient line
    lone = [_rec("ghost", "run_started")] + [_rec("done", "message")
                                             for _ in range(30)] \
        + [_rec("done", "run_status")]
    assert trim_ledger(lone, closed_tail=2)[:1] == lone[:1]
    # order preserving across runs (file replay order kept deterministic)
    assert [r["run_id"] for r in out][:5] == ["open"] * 5


def test_legacy_lines_without_kind_never_trimmed():
    # pre-trim format (no kind on the line): classified OPEN forever —
    # safe direction (growth risk, zero correctness risk); a real closer
    # line with kind re-opens compaction for that run.
    recs = [_rec("old", "message") for _ in range(30)]
    assert trim_ledger(recs, closed_tail=2) == recs


# ------------------------------------------------- the file + pump face

def test_append_ledger_carries_kind(tmp_path):
    ev = {"event_id": "e1", "seq": 0, "kind": "run_status",
          "trace": {"run_id": "r"}, "payload": {"status": "done"}}
    n = append_ledger(tmp_path / "led.jsonl", [ev],
                      [{"event_id": "e1", "disposition": "accepted"}], "live")
    assert n == 1
    assert _ledger_lines(tmp_path / "led.jsonl")[0]["kind"] == "run_status"


def test_pump_compacts_past_trigger(server_store, tmp_path):
    """The production path: pump -> append_ledger -> compaction past the
    line trigger. Closed run B trims to its tail; open run C keeps all."""
    server, store, _ = server_store
    cfg = CollectorConfig(base_url=server.base_url, background=False,
                          spool_path=tmp_path / "pd" / "spool.jsonl",
                          reconcile_enabled=False,
                          ledger_compact_trigger_lines=10,
                          ledger_closed_tail_lines=4)
    col = Collector(cfg, mapper=CollectorMapper(cfg))
    led = cfg.ledger_path
    # run B: stream 8 messages + end (10 lines), then run C 5 messages
    col.handle("on_session_start", session_id="B", model="m")
    for i in range(7):
        post_llm(col, "B", "user", f"b-{i}")
        col.pump()
    col.handle("on_session_end", session_id="B", completed=True)
    col.pump()                                       # B closed -> compaction
    col.handle("on_session_start", session_id="C", model="m")
    for i in range(4):
        post_llm(col, "C", "user", f"c-{i}")
        col.pump()
    lines = _ledger_lines(led)
    by_run = {}
    for r in lines:
        by_run.setdefault(r["run_id"], []).append(r)
    assert len(by_run["C"]) == 5, "OPEN run C must never be trimmed"
    assert len(by_run["B"]) == 4, "CLOSED run B trims to exactly its tail"
    assert all(r["kind"] for r in by_run["B"]), "closed lines carry kind"
    # tail invariant: B's LAST 4 lines survive, including the closer
    b_tail = [r for r in lines if r["run_id"] == "B"]
    assert b_tail[-1]["kind"] == "run_status" and b_tail[-1]["disposition"] == "accepted"
    # below the trigger nothing rewrites (line count == writes, stable)
    before = led.read_text()
    compact_ledger(led, trigger=10 ** 6)
    assert led.read_text() == before


# -------------------------------------------- no-lost-truth: convergence

def test_trimmed_ledger_still_converges_to_importer(tmp_path, server_store):
    """C2's claim on the REAL plumbing: after a forced trim of a fully
    delivered run, the reconcile arm converges the store to the
    importer's terminal slot-for-slot — trimmed lines that mattered were
    re-derivable from cursor/manifest (conflicts visible, quiescent
    after one tick), trimmed prose bodies were never the truth carrier."""
    server, store, db_path = server_store
    home = blank_home(tmp_path, sessions=[])
    cfg = CollectorConfig(base_url=server.base_url, background=False,
                          spool_path=tmp_path / "pd" / "spool.jsonl",
                          hermes_home=home)
    col = Collector(cfg, mapper=CollectorMapper(cfg),
                    reconciler=Reconciler(cfg, home=home))
    new_session(home, "w", 1767261600.0)
    col.handle("on_session_start", session_id="w", model="m")
    for i, (role, text) in enumerate([("user", "pre-1"), ("assistant", "pre-2")]):
        append_msg(home, "w", role, text, 1767261601.0 + i)
        post_llm(col, "w", role, text)
    finalize_session(home, "w", 1767261700.0)
    col.handle("on_session_end", session_id="w", completed=True,
               reason="cli_close")
    stats = col.pump()
    assert not stats["failed"] and stats["rejected"] == 0
    # FORCE the trim past the point any ledger help survives (closed_tail=1)
    dropped = compact_ledger(cfg.ledger_path, trigger=1, closed_tail=1)
    assert dropped >= 2, "the test must actually have trimmed lines"
    first = col.reconcile_tick()
    second = col.reconcile_tick()
    assert second["pushed"] == second["rejected"] == 0, "quiescent after one tick"
    ref = tmp_path / "ref.db"
    import_home(Store(ref), home)
    assert slot_set(db_path) == slot_set(ref), \
        "trimmed coverage must land the SAME terminal as the importer"


# ------------------------------- mutation gate (ii) target: defer survives

def test_f_r1_defer_survives_ledger_compaction(tmp_path, server_store):
    """F-R1 evidence is trim-immune: run A goes QUIET after a few lines
    (never ends), run B floods and closes; compaction MUST keep every
    open-run line. If a trim ever evicts A's live-origin lines, the
    grace-expired unended snapshot slips through the defer, steals A's
    next slot, and A's next hook event dies as a seq-conflict — this
    test goes RED under that rule (gate ii)."""
    server, store, db_path = server_store
    home = blank_home(tmp_path, sessions=[("a", 1767261600.0, None)])
    cfg = CollectorConfig(base_url=server.base_url, background=False,
                          spool_path=tmp_path / "pd" / "spool.jsonl",
                          hermes_home=home,
                          ledger_compact_trigger_lines=10,
                          ledger_closed_tail_lines=4)
    col = Collector(cfg, mapper=CollectorMapper(cfg),
                    reconciler=Reconciler(cfg, home=home))
    # A streams a few lines, then goes quiet — db row exists, UNENDED
    col.handle("on_session_start", session_id="a", model="m")
    append_msg(home, "a", "user", "a-1", 1767261601.0)
    post_llm(col, "a", "user", "a-1")
    col.pump()
    # B floods past the trigger and closes (NO db rows for B — pure
    # hooks; its ledger lines are the compaction pressure)
    col.handle("on_session_start", session_id="b", model="m")
    for i in range(10):
        post_llm(col, "b", "user", f"b-{i}")
        col.pump()
    col.handle("on_session_end", session_id="b", completed=True)
    col.pump()
    led_lines = _ledger_lines(cfg.ledger_path)
    assert any(r["run_id"] == "a" for r in led_lines), \
        "C2 rule: the OPEN run a keeps every line past compaction"
    # ticks past grace: the defer must hold on trimmed evidence
    for _ in range(RUNNING_GRACE_TICKS + 2):
        col.reconcile_tick()
    assert not any(e["kind"] == "run_status"
                   and (e["trace"]["run_id"] == "a")
                   and "running" in json.dumps(e["payload"])
                   for e in store_events(db_path)), \
        "grace expiry must NOT snapshot-push a's unended status after trim"
    append_msg(home, "a", "user", "a-2", 1767261650.0)
    post_llm(col, "a", "user", "a-2")
    stats = col.pump()
    assert stats["rejected"] == 0, \
        "gate ii: trimmed-away defer evidence poisoned a's next slot"
    texts = {e["payload"].get("text") for e in store_events(db_path)
             if e["trace"]["run_id"] == "a"}
    assert {"a-1", "a-2"} <= texts
