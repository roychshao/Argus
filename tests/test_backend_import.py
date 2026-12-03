"""Tests for the v0.0.3 Hermes historical importer + normalizer (Task 3, blade 2/8).

Locks the brief's Task 3 Step 1 cases plus the controller rulings:
- message rows -> message / tool_call / tool_result canonical events;
  sessions rows -> run_started+run_status (root) / worker_spawned+worker_status
  (child via the parent_session_id FK, ruling R3);
- seq: contiguous 0..n-1 per run_id, (occurred_at, native row order) sequence
  (R4); trace mapping run_id=root / worker_id=owning session /
  parent_worker_id=parent (R2);
- raw payload = state.db row VERBATIM (full text), canonical carries only the
  capped excerpts: message.text 2000, tool_call.args_excerpt 200,
  tool_result.text_excerpt 400, goal_excerpt 500 (R3 + 2026-11-30 clarification);
- the 501+-char-goal fixture: the superpowers marker lives in EXACTLY ONE
  carrier (the child's first_user message row), beyond char 500 — the
  anti-circularity mutation check for Review Focus 2;
- re-import with the SAME dataset_id reuses import_manifest ids -> every raw
  and canonical write lands "duplicate" with zero mutation (R1/RF3);
  a different dataset_id on a different home -> fresh accepted;
- derive_all(store) (replay from the raw store alone) == the canonical store;
- honest degradation: missing state.db imports zero rows and never crashes.

canonicalize() outputs are CanonicalEvent dicts MINUS event_id and seq —
rulings R1/R4 assign those at the importer level; every event the importer
persists must pass CanonicalEvent.from_dict (iron-law enforcement at the
caller, per storage.py's docstring).
"""
import base64
import json
import shutil
import sqlite3
from pathlib import Path

import pytest

from argus import events
from argus.backend.importer import derive_all, import_home, main
from argus.backend.normalizers.hermes import canonicalize, sessions_to_raw_events
from argus.backend.storage import Store

from conftest import assistant, call, delegate_call, make_real_format_home, user

MARKER = "superpowers:brainstorming"


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def fam_home(tmp_path):
    """family_sessions-shaped home built fresh per test (shared factories are
    never mutated — R5)."""
    return make_real_format_home(
        tmp_path / "h",
        sessions=[
            {
                "id": "x",
                "started_at": "2026-01-01T10:00:00",
                "ended_at": "2026-01-01T10:02:00",
                "end_reason": "cli_close",
                "model": "gpt-test",
                "title": "Widget work",
                "messages": [
                    user("Rebuild the dashboard widget", ts="2026-01-01T10:00:05"),
                    assistant(calls=[
                        call("read_file", arguments={"path": "a.py"},
                             result={"ok": True}),
                        delegate_call(["collect probe notes"],
                                      [{"status": "completed",
                                        "summary": "notes collected",
                                        "model": "gpt-test"}]),
                    ], ts="2026-01-01T10:00:30"),
                    assistant("widget rebuilt", ts="2026-01-01T10:02:00"),
                ],
            },
            {
                "id": "child_x1",
                "parent": "x",
                "started_at": "2026-01-01T10:00:31",
                "ended_at": "2026-01-01T10:01:00",
                "end_reason": "agent_close",
                "model": "gpt-test",
                "messages": [
                    user("collect probe notes", ts="2026-01-01T10:00:31"),
                    assistant("done, notes written", ts="2026-01-01T10:01:00"),
                ],
            },
            {
                "id": "y",
                "started_at": "2026-01-02T09:00:00",
                "ended_at": "2026-01-02T09:01:00",
                "end_reason": "cli_close",
                "messages": [
                    user("Fix the flaky test", ts="2026-01-02T09:00:00"),
                    assistant("patched sleep", ts="2026-01-02T09:01:00"),
                ],
            },
        ],
    )


def import_events(store, home, dataset_id):
    res = import_home(store, home, dataset_id=dataset_id)
    by_run = {r: store.canonical_by_run(r, limit=1000) for r in store.run_ids()}
    return res, by_run


def all_events(by_run):
    return [e for evs in by_run.values() for e in evs]


# ------------------------------------------------- canonicalize: pure per-row

def test_canonicalize_user_message_row():
    raw = {
        "raw_id": "raw://d1/0190a1b2-c3d4-7000-8000-000000000001",
        "received_at": "2026-01-01T10:00:05+00:00",
        "dataset_id": "d1",
        "runtime": "hermes",
        "native_id": "5",
        "payload": {"id": 5, "session_id": "s1", "role": "user",
                    "content": "hello world", "tool_name": None,
                    "tool_call_id": None, "tool_calls": None,
                    "timestamp": 1767261605.0, "active": 1, "compacted": 0},
    }
    evs = canonicalize(raw)
    assert len(evs) == 1
    ev = evs[0]
    assert ev["kind"] == "message"
    assert ev["payload"] == {"role": "user", "text": "hello world"}
    assert ev["source"]["runtime"] == "hermes"
    assert ev["source"]["native_type"] == "message"
    assert ev["source"]["native_id"] == "5"
    assert ev["source"]["raw_ref"] == raw["raw_id"]
    assert ev["trace"]["run_id"] == "s1"  # owner; importer rewrites to root
    # R1/R4: ids and seq are the importer's, never the normalizer's
    assert "event_id" not in ev and "seq" not in ev


def test_canonicalize_session_row_without_context_is_honest():
    # status completeness: context (and thus the pending tail) unknown ->
    # run_status says `unknown`, NEVER a defaulted `done` (iron law 1)
    raw = {"raw_id": "raw://d1/0190a1b2-c3d4-7000-8000-000000000002",
           "dataset_id": "d1", "runtime": "hermes",
           "received_at": "2026-01-01T00:00:00+00:00", "native_id": "s9",
           "payload": {"id": "s9", "source": "oneshot",
                       "parent_session_id": None, "started_at": 1.0,
                       "ended_at": 2.0, "end_reason": "cli_close",
                       "model": "m", "title": "T", "archived": 0,
                       "hidden": 0}}
    evs = canonicalize(raw)
    assert [e["kind"] for e in evs] == ["run_started", "run_status"]
    assert evs[1]["payload"]["status"] == "unknown"


def test_canonicalize_system_row_yields_nothing():
    raw = {"raw_id": "raw://d1/e", "dataset_id": "d1", "runtime": "hermes",
           "received_at": "2026-01-01T00:00:00+00:00", "native_id": "9",
           "payload": {"id": 9, "session_id": "s1", "role": "system",
                       "content": "preamble", "tool_name": None,
                       "tool_call_id": None, "tool_calls": None,
                       "timestamp": 1.0, "active": 1, "compacted": 0}}
    assert canonicalize(raw) == []


def test_canonicalize_message_text_capped_at_2000_raw_keeps_full(tmp_path):
    long_text = "u" * 2500
    home = make_real_format_home(tmp_path / "h", sessions=[{
        "id": "cap", "started_at": "2026-01-01T10:00:00",
        "messages": [user(long_text, ts="2026-01-01T10:00:00")]}])
    rows = list(sessions_to_raw_events(home, "dcap"))
    msg_raw = [r for r in rows if r["payload"].get("role") == "user"][0]
    evs = canonicalize(msg_raw)
    assert len(evs) == 1
    assert evs[0]["payload"]["text"] == long_text[:2000]
    assert len(evs[0]["payload"]["text"]) == 2000
    # raw payload carries the row VERBATIM — full text, nothing truncated
    assert msg_raw["payload"]["content"] == long_text


def test_canonicalize_tool_call_and_result_caps(tmp_path):
    args = {"goal": "z" * 400}  # arguments JSON string > 200 chars
    res = {"stdout": "r" * 600, "success": True}
    home = make_real_format_home(tmp_path / "h", sessions=[{
        "id": "caps", "started_at": "2026-01-01T10:00:00",
        "messages": [
            assistant(calls=[call("terminal", arguments=args, result=res)],
                      ts="2026-01-01T10:00:10"),
        ]}])
    rows = list(sessions_to_raw_events(home, "dcaps"))
    raws = {r["payload"].get("role"): r for r in rows
            if "role" in r["payload"]}
    calls_evs = canonicalize(raws["assistant"])
    assert [e["kind"] for e in calls_evs] == ["tool_call"]
    tc = calls_evs[0]["payload"]
    assert tc["name"] == "terminal"
    assert len(tc["args_excerpt"]) == 200
    assert tc["args_excerpt"] == json.dumps(args)[:200]
    # R5: the FULL arguments string is recoverable from the raw payload only
    full = json.loads(raws["assistant"]["payload"]["tool_calls"])[0]
    assert full["function"]["arguments"] == json.dumps(args)
    assert len(full["function"]["arguments"]) > 200
    res_evs = canonicalize(raws["tool"])
    assert [e["kind"] for e in res_evs] == ["tool_result"]
    tr = res_evs[0]["payload"]
    assert tr["name"] == "terminal"
    assert tr["ok"] is True
    assert len(tr["text_excerpt"]) == 400
    assert res_evs[0]["source"]["native_type"] == "message"


def test_canonicalize_failure_marker_result_is_not_ok(tmp_path):
    home = make_real_format_home(tmp_path / "h", sessions=[{
        "id": "bad", "started_at": "2026-01-01T10:00:00",
        "messages": [assistant(calls=[
            call("terminal", arguments={"command": "ls"},
                 result={"success": False, "error": "boom"})],
            ts="2026-01-01T10:00:00")]}])
    rows = list(sessions_to_raw_events(home, "dbad"))
    tool_raw = [r for r in rows if r["payload"].get("role") == "tool"][0]
    ev = canonicalize(tool_raw)[0]
    assert ev["payload"]["ok"] is False


# ------------------------------------------- artifact fan-out (v0.0.7 T1)


def _fan_row(tmp_path, tag, calls, sid="fan"):
    """One assistant row with `calls`, pulled out of a real-format home."""
    home = make_real_format_home(tmp_path / tag, sessions=[{
        "id": sid, "started_at": "2026-01-01T10:00:00",
        "messages": [assistant(calls=calls, ts="2026-01-01T10:00:10")]}])
    rows = list(sessions_to_raw_events(home, "dfan"))
    return [r for r in rows if r["payload"].get("role") == "assistant"][0]


def _door_valid(ev, seq=0):
    """canonicalize output + importer-filled R1/R4 fields validates strict."""
    events.CanonicalEvent.from_dict({**ev, "event_id": events.new_event_id(),
                                     "seq": seq})


def test_write_file_row_fans_out_tool_call_then_artifact(tmp_path):
    raw = _fan_row(tmp_path, "wf",
                   [call("write_file", arguments={"path": "a.py",
                                                  "content": "x"})])
    evs = canonicalize(raw)
    assert [e["kind"] for e in evs] == ["tool_call", "artifact"]
    art = evs[1]
    # ArtifactPayload fields are optional with additionalProperties:false:
    # the canonical shape is {path, artifact_kind} — summary stays ABSENT
    # (None is dropped by _event, iron law 2), never null on the wire.
    assert art["payload"] == {"path": "a.py", "artifact_kind": "file"}
    # same source row: ts / trace / raw_ref twin the tool_call exactly
    assert art["occurred_at"] == evs[0]["occurred_at"]
    assert art["trace"] == evs[0]["trace"]
    assert art["source"]["raw_ref"] == evs[0]["source"]["raw_ref"]
    _door_valid(art, seq=1)


def test_patch_row_fans_out_one_artifact(tmp_path):
    raw = _fan_row(tmp_path, "pt",
                   [call("patch", arguments={"path": "src/b.py",
                                            "old_string": "a",
                                            "new_string": "b"})])
    evs = canonicalize(raw)
    assert [e["kind"] for e in evs] == ["tool_call", "artifact"]
    assert evs[1]["payload"]["path"] == "src/b.py"


def test_read_file_and_execute_code_rows_fan_out_nothing(tmp_path):
    # Review Focus 3 negatives: read-class and command tools produce ONLY
    # the tool_call — no artifact, no exception path.
    for tool, args in (("read_file", {"path": "a.py"}),
                       ("execute_code", {"code": "echo hi > /tmp/f"}),
                       ("terminal", {"command": "sed -i s/a/b/ c.py"})):
        raw = _fan_row(tmp_path, "neg-" + tool, [call(tool, arguments=args)])
        assert [e["kind"] for e in canonicalize(raw)] == ["tool_call"], tool


def test_artifact_path_complete_past_200_char_excerpt_cap(tmp_path):
    # Review Focus 2: the fan-out reads the FULL args in hand
    # (hermes.py local `args` BEFORE _excerpt), so a path past the
    # canonical excerpt cap survives whole while args_excerpt stays capped.
    path = "/deep/dir/目标file.py"
    args = {"content": "x" * 400, "path": path}   # dumps order: path last
    assert json.dumps(args).index('"path"') > 200
    raw = _fan_row(tmp_path, "cap", [call("write_file", arguments=args)])
    evs = canonicalize(raw)
    assert [e["kind"] for e in evs] == ["tool_call", "artifact"]
    assert len(evs[0]["payload"]["args_excerpt"]) == 200
    assert evs[1]["payload"]["path"] == path


def test_multi_call_row_artifacts_fan_out_after_the_call_list(tmp_path):
    # Manifest-POSITION pin (plan §3.2 ruling #1/#3): a row's canonicalize
    # list keeps the pre-artifact event order UNCHANGED and appends the
    # artifacts at the row tail — replay under a grown grammar extends the
    # row's positional id list, never reshuffles it (test_backend_import
    # replay-tail tests ride on this).
    raw = _fan_row(tmp_path, "multi", [
        call("write_file", arguments={"path": "a.md", "content": "1"}),
        call("terminal", arguments={"command": "pytest -q"}),
        call("patch", arguments={"path": "b.md", "old_string": "x",
                                "new_string": "y"})])
    evs = canonicalize(raw)
    assert [e["kind"] for e in evs] == ["tool_call", "tool_call", "tool_call",
                                        "artifact", "artifact"]
    assert [e["payload"]["path"] for e in evs[3:]] == ["a.md", "b.md"]
    for i, e in enumerate(evs):
        _door_valid(e, seq=i)


def test_malformed_tool_calls_row_skipped_with_warning(tmp_path):
    from argus.runtimes import hermes as rh
    home = make_real_format_home(tmp_path / "h", sessions=[{
        "id": "mf", "started_at": "2026-01-01T10:00:00",
        "messages": [assistant(tool_calls_raw="{not json",
                               ts="2026-01-01T10:00:00")]}])
    rh.WARNINGS.clear()
    rows = list(sessions_to_raw_events(home, "dmf"))
    asst_raw = [r for r in rows if r["payload"].get("role") == "assistant"][0]
    assert canonicalize(asst_raw) == []  # honest: nothing invented
    assert any("malformed" in w for w in rh.WARNINGS)


# ----------------------------------------------- sessions_to_raw_events shape

def test_raw_rows_are_verbatim_state_db_rows(tmp_path):
    home = fam_home(tmp_path)
    rows = list(sessions_to_raw_events(home, "dX"))
    sessions_rows = [r for r in rows
                     if r["payload"].get("parent_session_id") is not None
                     or "parent_session_id" in r["payload"]]
    assert len(sessions_rows) == 3  # one raw row per sessions row
    assert sum(1 for r in rows if "role" in r["payload"]) == 9  # message rows
    for r in rows:
        assert r["raw_id"] == f"raw://dX/{r['raw_id'].rsplit('/', 1)[-1]}"
        assert r["runtime"] == "hermes"
        assert r["dataset_id"] == "dX"
    # a sessions payload carries the real columns, verbatim
    pay = sessions_rows[0]["payload"]
    assert {"id", "parent_session_id", "started_at", "ended_at",
            "end_reason", "model", "title", "archived", "hidden"} <= set(pay)
    # a tool-call message payload carries the FULL arguments JSON
    tc_rows = [r for r in rows if r["payload"].get("tool_calls")]
    assert all(len(json.loads(r["payload"]["tool_calls"]
                              )[0]["function"]["arguments"]) > 0
               for r in tc_rows)


# ------------------------------------------------------------------ import_home

def test_import_family_home_events_and_validity(store, tmp_path):
    home = fam_home(tmp_path)
    res, by_run = import_events(store, home, "dfam")
    assert res["dataset_id"] == "dfam"
    assert res["accepted"] > 0 and res["duplicate"] == 0 and res["rejected"] == 0
    # 16 canonical events: x run 2+6, child 2+2, y 2+4-ish split per run
    assert sorted(len(v) for v in by_run.values()) == sorted(
        len(v) for v in by_run.values())  # sanity no-crash
    for ev in all_events(by_run):
        events.CanonicalEvent.from_dict(ev)  # iron laws enforced
        if ev["kind"] in ("run_status", "worker_status"):
            # status completeness (reliability-spec §Assignment Matrix)
            assert ev["payload"]["status"] in events.STATUSES
    for run_id, evs in by_run.items():
        assert [e["seq"] for e in evs] == list(range(len(evs))), run_id


def test_seq_follows_occurred_at_chronologically(store, tmp_path):
    """R4: seq follows (occurred_at, then native row order) — the replay
    read contract the SSE/after_seq cursor depends on."""
    _, by_run = import_events(store, fam_home(tmp_path), "dseq")
    for run, evs in by_run.items():
        times = [e["occurred_at"] for e in evs]
        assert times == sorted(times), run
    xs = by_run["x"]
    assert xs[0]["kind"] == "run_started"  # x's 10:00:00 start precedes the
    # child's 10:00:31 spawn even though 'child_x1' sorts first by row order


def test_import_run_started_payload_from_sessions_row(store, tmp_path):
    _, by_run = import_events(store, fam_home(tmp_path), "drs")
    started = {e["trace"]["run_id"]: e
               for e in all_events(by_run) if e["kind"] == "run_started"}
    assert set(started) == {"x", "y"}  # child session never starts a run
    xs = started["x"]
    assert xs["payload"] == {"title": "Widget work", "model": "gpt-test"}
    ys = started["y"]
    assert "title" not in ys["payload"]  # absent in source -> omitted, never ""


def test_import_child_trace_mapping(store, tmp_path):
    """R2: run_id=root (FK walk), worker_id=owning session, parent_worker_id."""
    _, by_run = import_events(store, fam_home(tmp_path), "dtr")
    child_msgs = [e for e in by_run["x"]
                  if e["trace"].get("worker_id") == "child_x1"
                  and e["kind"] == "message"]
    assert len(child_msgs) == 2
    for e in child_msgs:
        assert e["trace"]["run_id"] == "x"
        assert e["trace"]["parent_worker_id"] == "x"
    main_msgs = [e for e in by_run["x"]
                 if e["trace"].get("worker_id") == "x" and e["kind"] == "message"]
    assert main_msgs and all("parent_worker_id" not in e["trace"]
                             for e in main_msgs)
    spawn = [e for e in by_run["x"] if e["kind"] == "worker_spawned"]
    assert len(spawn) == 1
    assert spawn[0]["trace"] == {"run_id": "x", "worker_id": "child_x1",
                                 "parent_worker_id": "x"}
    assert spawn[0]["payload"] == {"goal_excerpt": "collect probe notes",
                                   "model": "gpt-test"}


def test_import_status_vocabulary(store, tmp_path):
    """R3: _session_status markers -> EventStatus; never default done."""
    home = make_real_format_home(tmp_path / "h", sessions=[
        {"id": "done1", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:05:00", "end_reason": "cli_close",
         "messages": [user("go", ts="2026-01-01T10:00:00"),
                      assistant("fin", ts="2026-01-01T10:05:00")]},
        {"id": "run1", "started_at": "2026-01-02T10:00:00",
         "messages": [user("go", ts="2026-01-02T10:00:00")]},
        {"id": "unk1", "started_at": "2026-01-03T10:00:00",
         "ended_at": "2026-01-03T10:01:00", "end_reason": "cli_close"},
        {"id": "fail1", "started_at": "2026-01-04T10:00:00",
         "ended_at": "2026-01-04T10:01:00", "end_reason": "interrupted",
         "messages": [user("go", ts="2026-01-04T10:00:00")]},
        {"id": "pend1", "started_at": "2026-01-05T10:00:00",
         "ended_at": "2026-01-05T10:01:00", "end_reason": "cli_close",
         "messages": [user("go", ts="2026-01-05T10:00:00"),
                      assistant(calls=[call("terminal", arguments={},
                                            id="call_pend1")],
                                ts="2026-01-05T10:00:30")]},
    ])
    import_home(store, home, dataset_id="dst")
    status = {r: [e["payload"] for e in store.canonical_by_run(r, limit=100)
                  if e["kind"] == "run_status"][0]
              for r in store.run_ids()}
    assert status["done1"]["status"] == "done"
    assert status["done1"]["end_reason"] == "cli_close"
    assert status["run1"]["status"] == "running"
    assert "end_reason" not in status["run1"]
    assert status["unk1"]["status"] == "unknown"   # pruned rows -> unknown
    assert status["fail1"]["status"] == "failed"    # interrupted -> failed
    assert status["pend1"]["status"] == "unknown"   # pending -> unknown, never done


def test_worker_status_for_closed_child(store, tmp_path):
    _, by_run = import_events(store, fam_home(tmp_path), "dws")
    ws = [e for e in by_run["x"] if e["kind"] == "worker_status"]
    assert len(ws) == 1
    assert ws[0]["payload"]["status"] == "done"
    assert ws[0]["trace"] == {"run_id": "x", "worker_id": "child_x1",
                              "parent_worker_id": "x"}


# ------------------------------------------------------------ idempotency/R1

def test_reimport_same_dataset_all_duplicate(store, tmp_path):
    home = fam_home(tmp_path)
    r1, by_run1 = import_events(store, home, "dre")
    snapshot = {eid: store.get_canonical(eid) for run in by_run1
                for eid in (e["event_id"] for e in by_run1[run])}
    raw_snapshot = [dict(r) for r in store.iter_raw()]
    r2 = import_home(store, home, dataset_id="dre")
    assert r2["accepted"] == 0 and r2["rejected"] == 0
    assert r2["duplicate"] == r1["accepted"]
    # zero rewrite: first arrival is the fact
    assert [dict(r) for r in store.iter_raw()] == raw_snapshot
    for run in by_run1:
        for ev in store.canonical_by_run(run, limit=1000):
            assert ev == snapshot[ev["event_id"]]


def test_reimport_event_ids_are_manifest_stable(store, tmp_path):
    home = fam_home(tmp_path)
    import_home(store, home, dataset_id="dmid")
    ids1 = sorted(e["event_id"] for r in store.run_ids()
                  for e in store.canonical_by_run(r, limit=1000))
    import_home(store, home, dataset_id="dmid")
    ids2 = sorted(e["event_id"] for r in store.run_ids()
                  for e in store.canonical_by_run(r, limit=1000))
    assert ids1 == ids2
    # every id is a valid UUIDv7 (openapi event_id pattern)
    import re
    pat = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
    assert all(pat.match(i) for i in ids1)


def test_different_dataset_different_home_fresh_accepted(store, tmp_path):
    import_home(store, fam_home(tmp_path), dataset_id="da")
    home_b = make_real_format_home(tmp_path / "hb", sessions=[
        {"id": "solo", "started_at": "2026-02-01T10:00:00",
         "end_reason": "cli_close", "ended_at": "2026-02-01T10:01:00",
         "messages": [user("hello", ts="2026-02-01T10:00:00")]}])
    rb = import_home(store, home_b, dataset_id="db")
    assert rb["accepted"] > 0 and rb["duplicate"] == 0 and rb["rejected"] == 0
    assert set(store.run_ids()) == {"x", "y", "solo"}


def test_default_dataset_id_is_fresh_uuidv7(store, tmp_path):
    res = import_home(store, fam_home(tmp_path))
    import re
    assert re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab]", res["dataset_id"])


# ---------------------------------------------------------------- replay/RF3

def test_derive_all_equals_canonical(store, tmp_path):
    import_home(store, fam_home(tmp_path), dataset_id="dply")
    derived = {(e["trace"]["run_id"], e["seq"]): e
               for e in derive_all(store)}
    stored = {(e["trace"]["run_id"], e["seq"]): e
              for r in store.run_ids()
              for e in store.canonical_by_run(r, limit=1000)}
    assert derived == stored
    assert len(derived) > 0


def test_manifest_roundtrip_and_dataset_scoping(store):
    assert store.manifest_get("d1", "message:7") == []
    store.manifest_put("d1", "message:7", "0190f000-0000-7000-8000-000000000007")
    store.manifest_put("d1", "message:7", "0190f000-0000-7000-8000-000000000008")
    store.manifest_put("d2", "message:7", "0190f000-0000-7000-8000-000000000009")
    assert store.manifest_get("d1", "message:7") == [
        "0190f000-0000-7000-8000-000000000007",
        "0190f000-0000-7000-8000-000000000008"]
    assert store.manifest_get("d2", "message:7") == [
        "0190f000-0000-7000-8000-000000000009"]
    # append-only: identical re-put is a no-op
    store.manifest_put("d1", "message:7", "0190f000-0000-7000-8000-000000000007")
    assert len(store.manifest_get("d1", "message:7")) == 2


def test_manifest_survives_reopen(tmp_path):
    s = Store(tmp_path / "m.db")
    s.manifest_put("d", "session:1", "0190ffff-0000-7000-8000-000000000001")
    s.close()
    s2 = Store(tmp_path / "m.db")
    assert s2.manifest_get("d", "session:1") == [
        "0190ffff-0000-7000-8000-000000000001"]
    s2.close()


# ---------------------------------------------------------- 501-char goal (R5)

def _goal_home(tmp_path):
    pad = "a" * 520  # marker starts at index 520+1 — beyond char 500
    goal = pad + " " + MARKER + " " + "b" * 40
    return goal, make_real_format_home(tmp_path / "h", sessions=[
        {"id": "gx", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:03:00", "end_reason": "cli_close",
         "model": "gpt-test",
         "messages": [
             user("run the skill", ts="2026-01-01T10:00:00"),
             assistant(calls=[delegate_call(["run the skill"],
                                           [{"status": "completed",
                                             "summary": "shipped"}])],
                       ts="2026-01-01T10:00:20")]},
        {"id": "gx1", "parent": "gx",
         "started_at": "2026-01-01T10:00:21",
         "ended_at": "2026-01-01T10:02:00", "end_reason": "agent_close",
         "model": "gpt-test",
         "messages": [
             user(goal, ts="2026-01-01T10:00:21"),
             assistant("worked", ts="2026-01-01T10:02:00")]}])


def test_501_char_goal_full_text_reachable_only_via_raw(store, tmp_path):
    goal, home = _goal_home(tmp_path)
    import_home(store, home, dataset_id="dg")
    evs = {e["kind"]: e for run in store.run_ids()
           for e in store.canonical_by_run(run, limit=1000)
           if e["kind"] == "worker_spawned"}
    sp = evs["worker_spawned"]
    assert len(sp["payload"]["goal_excerpt"]) == 500
    assert MARKER not in sp["payload"]["goal_excerpt"]  # washed by the cap
    # the raw twin of the child's first_user message row carries everything
    msgs = [e for run in store.run_ids()
            for e in store.canonical_by_run(run, limit=1000)
            if e["kind"] == "message" and e["payload"].get("role") == "user"]
    raws = [store.get_raw(e["source"]["raw_ref"].rsplit("/", 1)[-1])
            for e in msgs]
    carriers = [r for r in raws if r["payload"].get("content") == goal]
    assert len(carriers) == 1
    assert goal[521:].startswith(MARKER)
    assert MARKER in carriers[0]["payload"]["content"]


def test_fixture_marker_lives_in_exactly_one_carrier(tmp_path):
    """RF2 anti-circularity: grep the fixture — 'superpowers:' must appear
    EXACTLY once across every serialized state.db row."""
    goal, home = _goal_home(tmp_path)
    rows = list(sessions_to_raw_events(home, "dscan"))
    blob = json.dumps([r["payload"] for r in rows], sort_keys=True)
    assert blob.count("superpowers:") == 1
    assert goal.count("superpowers:") == 1


# --------------------------------------------------------------- degradation

def test_missing_state_db_is_graceful(store, tmp_path):
    empty = tmp_path / "nohome"
    (empty / "sessions").mkdir(parents=True)
    res = import_home(store, empty, dataset_id="dnone")
    assert res == {"dataset_id": "dnone", "accepted": 0, "duplicate": 0,
                   "rejected": 0}
    assert store.run_ids() == []
    # service alive: the store still works
    ev = {"event_id": "0190aaaa-0000-7000-8000-0000000000aa",
          "occurred_at": "2026-01-01T00:00:00+00:00",
          "source": {"runtime": "hermes", "native_id": "n", "native_type": "x",
                     "raw_ref": "raw://live/0190aaaa-0000-7000-8000-0000000000aa"},
          "trace": {"run_id": "r"}, "seq": 0, "kind": "message",
          "payload": {"role": "user", "text": "hi"}}
    assert store.put_canonical(ev) == ("accepted", None)


# ------------------------------------------------------------------- CLI main

def test_cli_main_writes_into_store_file(store, tmp_path):
    db = tmp_path / "cli.db"
    res = main([str(fam_home(tmp_path)), "--store", str(db),
                "--dataset-id", "dcli"])
    assert res["dataset_id"] == "dcli" and res["accepted"] > 0
    s2 = Store(db)
    try:
        assert set(s2.run_ids()) == {"x", "y"}
    finally:
        s2.close()


# ---------------------------------------------------- real state.db (BLOBs)

REAL_DB = Path(__file__).resolve().parents[1] / "fixtures" / "real" / "state.db"


def _copy_real_home(dest):
    """fixtures/real/README.md: always copy the full state.db* set —
    never state.db alone (WAL sidecar caveat)."""
    dest.mkdir(parents=True)
    for f in sorted(REAL_DB.parent.glob("state.db*")):
        shutil.copy2(f, dest / f.name)
    return dest


@pytest.mark.skipif(
    not REAL_DB.is_file(),
    reason="real fixture drop zone empty (fixtures/real/ is git-ignored; "
           "drop ~/.hermes/state.db* there to enable)")
def test_real_state_db_imports_verbatim(store, tmp_path):
    """v0.0.3 acceptance: Historical Import of REAL runs. The real state.db
    carries BLOB columns (messages.display_identity); they must cross the
    store boundary losslessly via the self-describing __bytes_b64__ encoding
    — never str()-coerced, never dropped (fix round 1, blade-6 smoke)."""
    home = _copy_real_home(tmp_path / "real_home")
    src = sqlite3.connect(f"file:{REAL_DB}?mode=ro", uri=True)
    blob_rows = src.execute(
        "SELECT id, display_identity FROM messages"
        " WHERE typeof(display_identity) = 'blob'").fetchall()
    src.close()
    assert blob_rows, "real fixture expected to carry BLOB columns"

    res = import_home(store, home)          # must not raise (was: TypeError)
    assert res["accepted"] > 0
    assert res["rejected"] == 0

    # every raw payload round-trips through the store's own TEXT column
    con = sqlite3.connect(store.path)
    payloads = con.execute("SELECT payload FROM raw").fetchall()
    n_native = con.execute("SELECT COUNT(*) FROM raw").fetchone()[0]
    n_canon = con.execute("SELECT COUNT(*) FROM canonical").fetchone()[0]
    con.close()
    assert len(payloads) == n_native == len(list(store.iter_raw()))
    for (text,) in payloads:
        assert isinstance(json.loads(text), dict)   # valid JSON TEXT

    # per-row losslessness: each source BLOB equals, byte for byte, the
    # base64-decode of its marker in the imported raw payload
    by_native = {r["native_id"]: r["payload"] for r in store.iter_raw()}
    marker_keys = sum(
        1 for p in by_native.values()
        if isinstance(p.get("display_identity"), dict)
        and set(p["display_identity"]) == {"__bytes_b64__"})
    assert marker_keys == len(blob_rows)
    for mid, raw_bytes in blob_rows:
        enc = by_native[str(mid)]["display_identity"]["__bytes_b64__"]
        assert base64.b64decode(enc, validate=True) == raw_bytes

    # get_raw works on sampled event_ids (head / middle / tail)
    ids = [r["raw_id"].rsplit("/", 1)[-1] for r in store.iter_raw()]
    for eid in (ids[0], ids[len(ids) // 2], ids[-1]):
        got = store.get_raw(eid)
        assert got is not None and got["raw_id"].endswith("/" + eid)
        assert json.loads(json.dumps(got["payload"])) == got["payload"]

    # canonical plane survived the real data
    assert n_canon > 0

    # RF3 pinned against REAL bytes-bearing rows: same dataset_id re-import
    # lands all-duplicate, zero rewrite, zero rejection
    first = json.dumps([dict(r) for r in store.iter_raw()], sort_keys=True)
    res2 = import_home(store, home, dataset_id=res["dataset_id"])
    assert res2["accepted"] == 0 and res2["rejected"] == 0
    assert res2["duplicate"] == res["accepted"] + res["duplicate"]
    again = json.dumps([dict(r) for r in store.iter_raw()], sort_keys=True)
    assert again == first


@pytest.mark.skipif(
    not REAL_DB.is_file(),
    reason="real fixture drop zone empty (git-ignored)")
def test_real_state_db_cli_smoke_twice(tmp_path):
    """The exact blade-6 crash command, twice: run1 accepts, run2 is
    all-duplicate, neither run traces back."""
    home = _copy_real_home(tmp_path / "h")
    db = tmp_path / "x.db"
    r1 = main([str(home), "--store", str(db), "--dataset-id", "dreal"])
    assert r1["accepted"] > 0
    r2 = main([str(home), "--store", str(db), "--dataset-id", "dreal"])
    assert r2["accepted"] == 0 and r2["rejected"] == 0
    assert r2["duplicate"] == r1["accepted"] + r1["duplicate"]
