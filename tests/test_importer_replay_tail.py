"""v0.0.7 T1 — replay tail-append (plan Step 7; builder-check #2 defect).

The measured defect this blade kills: a store imported BEFORE the artifact
grammar arrived, replayed under the SAME dataset_id afterwards. The grown
canonicalize makes _assign_seq renumber the whole run (R4 as written before
v0.0.7), so stored events get new seq bytes under their old ids ->
`id-conflict` refusals + landed increments in flipped positions (the 12/03
measurement: 0/2 landed + 6 flips). AC-2 pins the fix:

  * every PRE-EXISTING event keeps its stored seq and its stored bytes —
    canonical hash-set identity over the pre-existing id set;
  * the re-import lands zero `rejected` (counts.rejected == 0);
  * the artifact increment tail-appends: every new event's seq > the run's
    previous max(stored seq);
  * chronology still rides occurred_at: sorting the non-artifact events by
    occurred_at reproduces their seq order (timeline reconstructable).

The "legacy" first import is simulated by emptying ARTIFACT_TOOLS (the one
grammar read point both arms share) — exactly the code-versions-apart
situation the real replay faces; the second import runs the REAL v0.0.7
fan-out end to end through the door.
"""
import contextlib
import hashlib
import json
import sqlite3

import pytest

from argus import artifacts_grammar
from argus.backend.importer import derive_all, import_home
from argus.backend.storage import Store, stored_event_seqs

from conftest import assistant, call, make_real_format_home, user


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def replay_home(tmp_path):
    """A run the pre-grammar importer already projected fully: two calls
    in ONE assistant row (the manifest-position stress), a terminal call
    (negative), and a child session patching one file."""
    return make_real_format_home(tmp_path / "h", sessions=[
        {"id": "rx", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:09:00", "end_reason": "cli_close",
         "model": "m", "title": "Replay me", "messages": [
             user("do the work", ts="2026-01-01T10:00:01"),
             assistant(calls=[
                 call("write_file", arguments={"path": "notes/a.md",
                                               "content": "y" * 300},
                      result={"ok": True}),
                 call("terminal", arguments={"command": "pytest -q"},
                      result={"ok": True})],
                 ts="2026-01-01T10:01:00"),
             assistant("done", ts="2026-01-01T10:02:00"),
         ]},
        {"id": "rk", "parent": "rx", "started_at": "2026-01-01T10:03:00",
         "ended_at": "2026-01-01T10:05:00", "end_reason": "agent_close",
         "model": "m", "messages": [
             user("fix the config", ts="2026-01-01T10:03:01"),
             assistant(calls=[call("patch",
                                   arguments={"path": "cfg/app.toml",
                                              "old_string": "a",
                                              "new_string": "b"},
                                   result={"ok": True})],
                       ts="2026-01-01T10:04:00"),
         ]},
    ])


def canonical_state(db_path):
    """{(event_id): (run_id, seq, sha256(stored event JSON))} verbatim."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT event_id, run_id, seq, event FROM canonical").fetchall()
    finally:
        con.close()
    return {eid: (run, seq, hashlib.sha256(event.encode("utf-8")).hexdigest())
            for eid, run, seq, event in rows}


def events_of(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return [json.loads(r[0]) for r in
                con.execute("SELECT event FROM canonical ORDER BY run_id, seq")]
    finally:
        con.close()


@contextlib.contextmanager
def _empty_grammar():
    """The legacy code face: fan-out exists but the table declares nothing
    — one shared read point serves BOTH arms, so this is the exact
    code-versions-apart situation the real replay faces."""
    real = artifacts_grammar.ARTIFACT_TOOLS
    artifacts_grammar.ARTIFACT_TOOLS = {}
    try:
        yield
    finally:
        artifacts_grammar.ARTIFACT_TOOLS = real


def test_replay_after_grammar_arrives_tail_appends_cleanly(store, tmp_path):
    home = replay_home(tmp_path)
    with _empty_grammar():
        r1 = import_home(store, home, dataset_id="dtail")
    assert r1["rejected"] == 0 and r1["accepted"] > 0
    assert not [e for e in events_of(store.path) if e["kind"] == "artifact"]
    before = canonical_state(store.path)
    max_seq = {}
    for run, seq, _ in before.values():
        max_seq[run] = max(max_seq.get(run, -1), seq)

    # the v0.0.7 replay: same dataset id, grammar now live
    r2 = import_home(store, home, dataset_id="dtail")
    assert r2["rejected"] == 0, \
        f"builder-check #2 defect: replay noise {r2}"
    after = canonical_state(store.path)

    # (1) pre-existing events: byte-identical AND seq-identical
    for eid, snap in before.items():
        assert eid in after, f"stored event vanished on replay: {eid}"
        assert after[eid] == snap, f"stored event rewritten on replay: {eid}"

    # (2) the increment is EXACTLY the artifacts, tail-appended
    new_ids = set(after) - set(before)
    added = [e for e in events_of(store.path) if e["event_id"] in new_ids]
    assert all(e["kind"] == "artifact" for e in added), \
        "replay increment must be artifact-only"
    assert len(added) == r2["accepted"] == 2      # write_file row + patch row
    for e in added:
        run = e["trace"]["run_id"]
        assert e["seq"] > max_seq[run], "new events land after max(stored)"

    # (3) per-run seq stays UNIQUE (no flip, no double booking)
    slots = [(v[0], v[1]) for v in after.values()]
    assert len(slots) == len(set(slots))

    # (4) timeline reconstructable from occurred_at: the NON-artifact
    # events, ordered by occurred_at, keep their stored seq order per run
    # (chronology carries on, exactly as the pre-replay store had it).
    plain = {}
    for e in events_of(store.path):
        if e["kind"] != "artifact":
            plain.setdefault(e["trace"]["run_id"], []).append(e)
    for run, evs in plain.items():
        by_ts = sorted(evs, key=lambda e: (e["occurred_at"], e["seq"]))
        assert [e["seq"] for e in by_ts] == sorted(e["seq"] for e in evs), run


def test_replay_increment_is_then_idempotent(store, tmp_path):
    """After the tail-append the store is at the new baseline: a THIRD
    import (same code, same dataset id) is duplicate-only — zero accepted,
    zero rejected, zero rewrite."""
    home = replay_home(tmp_path)
    with _empty_grammar():
        import_home(store, home, dataset_id="didem")
    import_home(store, home, dataset_id="didem")          # increment lands
    snap = canonical_state(store.path)
    r3 = import_home(store, home, dataset_id="didem")
    assert r3["accepted"] == 0 and r3["rejected"] == 0
    assert r3["duplicate"] == len(snap)
    assert canonical_state(store.path) == snap


def test_replay_derive_all_equals_canonical_after_tail(store, tmp_path):
    """RF3 rides the tail world: a full replay-read after the increment
    still equals the stored canonical plane (event_id-wise)."""
    home = replay_home(tmp_path)
    with _empty_grammar():
        import_home(store, home, dataset_id="drr")
    import_home(store, home, dataset_id="drr")
    stored = {e["event_id"]: e for e in events_of(store.path)}
    replayed = {e["event_id"]: e for e in derive_all(store)}
    assert set(replayed) == set(stored)
    for eid, ev in replayed.items():
        assert ev["seq"] == stored[eid]["seq"], eid


def test_stored_event_seqs_helper_is_read_only(store, tmp_path):
    home = replay_home(tmp_path)
    r = import_home(store, home, dataset_id="dseq")
    assert r["rejected"] == 0
    before = canonical_state(store.path)
    for run in {v[0] for v in before.values()}:
        seqs = stored_event_seqs(store, run)
        assert seqs == {eid: v[1] for eid, v in before.items() if v[0] == run}
        assert seqs, run
    # read-only: the query rewrote nothing
    assert canonical_state(store.path) == before
    assert stored_event_seqs(store, "no-such-run") == {}


def test_fresh_import_seq_identical_to_pure_chronology(store, tmp_path):
    """Zero-loss guard: with NOTHING stored, tail-append degenerates to
    the classic R4 chronological 0..n-1 numbering — byte-for-byte what a
    plain import always produced (baseline discipline)."""
    home = replay_home(tmp_path)
    r = import_home(store, home, dataset_id="dfresh")
    assert r["accepted"] > 0 and r["rejected"] == 0
    evs = events_of(store.path)
    by_run = {}
    for e in evs:
        by_run.setdefault(e["trace"]["run_id"], []).append(e)
    for run, ev_list in by_run.items():
        assert sorted(e["seq"] for e in ev_list) == \
            list(range(len(ev_list))), run


# ------------------------------------------- F-T1-R2: out-of-order backfill

def test_out_of_order_backfill_same_dataset_tail_appends(store, tmp_path):
    """LEDGER F-T1-R2 PIN (ruling R8 on the import face): a row that
    APPEARS in state.db later (higher messages.id) but carries an EARLIER
    timestamp — re-imported under the SAME dataset_id — is not an
    id/seq-conflict event. Everything already stored duplicates cleanly
    (byte + seq identity), and the late row's events TAIL-APPEND after
    max(stored)+1 even though their occurred_at predates the run's first
    seq. Chronology rides occurred_at; the seq ledger never churns
    (the pre-v0.0.7 honest-refusal path stays retired on THIS face)."""
    import json as _json
    from datetime import datetime, timezone
    home = replay_home(tmp_path)
    r1 = import_home(store, home, dataset_id="dooo")
    assert r1["rejected"] == 0
    before = canonical_state(store.path)
    max_rx = max(seq for run, seq, _ in before.values() if run == "rx")

    # the backfill row: fresh AUTOINCREMENT id (lands last in row order)
    # with a timestamp BEFORE the run's first event
    bf_ts = datetime(2025, 12, 31, 23, 0,
                      tzinfo=timezone.utc).timestamp()
    con = sqlite3.connect(home / "state.db")
    con.execute(
        "INSERT INTO messages (session_id, role, content, tool_calls,"
        " timestamp) VALUES (?,?,?,?,?)",
        ("rx", "assistant", None, _json.dumps([{
            "id": "call_bf01", "call_id": "call_bf01", "type": "function",
            "function": {"name": "write_file", "arguments": _json.dumps(
                {"path": "notes/backfill.md", "content": "bf"})}}]), bf_ts))
    # the call's result row TOO — a backfill that leaves the run's tail
    # PENDING legitimately re-derives run_status (the door's honest
    # id-conflict is correct there, not tail-append policy; this pin is
    # about seq churn on COMPLETED backfill)
    con.execute(
        "INSERT INTO messages (session_id, role, content, tool_name,"
        " tool_call_id, timestamp) VALUES (?,?,?,?,?,?)",
        ("rx", "tool", _json.dumps({"ok": True}), "write_file",
         "call_bf01", bf_ts + 0.5))
    con.commit()
    con.close()

    r2 = import_home(store, home, dataset_id="dooo")
    assert r2["rejected"] == 0, f"backfill churned the door: {r2}"
    after = canonical_state(store.path)

    # (1) everything pre-existing: stored bytes AND stored seq untouched
    for eid, snap in before.items():
        assert after[eid] == snap, f"backfill rewrote stored event {eid}"

    # (2) the backfill increment = tool_call + artifact, tail-appended
    new_ids = set(after) - set(before)
    new_evs = [e for e in events_of(store.path) if e["event_id"] in new_ids]
    assert sorted(e["kind"] for e in new_evs) == ["artifact", "tool_call",
                                                  "tool_result"]
    for e in new_evs:
        assert e["trace"]["run_id"] == "rx"
        assert e["seq"] > max_rx, "out-of-order row must TAIL-append"
        assert e["occurred_at"].startswith("2025-12-31"), \
            "the backfill stamp must stay earlier (chronology rides ts)"

    # (3) the seq ledger stays unique, and the timeline still sorts out
    #     by occurred_at — the tail position is bookkeeping, not history
    slots = [(v[0], v[1]) for v in after.values()]
    assert len(slots) == len(set(slots))
    rx = [e for e in events_of(store.path) if e["trace"]["run_id"] == "rx"]
    earliest = min(rx, key=lambda e: e["occurred_at"])
    assert earliest["seq"] > max_rx, \
        "earliest event is the LAST seq — the documented tail-append face"

    # (4) the artifact of the backfilled call is queryable
    assert any(e["kind"] == "artifact"
               and e["payload"]["path"] == "notes/backfill.md" for e in new_evs)
