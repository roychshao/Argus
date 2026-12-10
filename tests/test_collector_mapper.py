"""v0.0.5 T1 — collector mapper: Hermes observer hooks -> Event Protocol.

Table-driven (red-first per plan Step 2). Every hook->event pair in the
brief's mapping table gets its own case; every produced dict must survive
``CanonicalEvent.from_dict`` (strict — the SAME door validation the
backend applies, argus/backend/ingest.py).

Doc anchors (fetched 2026-12-02, docs/superpowers/specs/2026-12-02-v005-
collector-recon.md §1.1):
- developer-guide/observer-hooks  (hook names, kwargs, status vocabulary)
- contracts/reliability-spec.md §ID (event_id source-side mint),
  §Ordering (per-run monotone seq), §Assignment Matrix (live route:
  event_id by the integrator, dataset constant 'live').
"""
import json
import re
import sqlite3
import threading
from datetime import datetime, timezone

import pytest

from argus.backend import runtimes_registry
from argus.events import KINDS, STATUSES, CanonicalEvent
from argus.backend.ingest import UUID7_RE
from collector.config import CollectorConfig
from collector.mapper import CollectorMapper, derive_run_id

_RT = runtimes_registry.runtime_module("hermes")


# ------------------------------------------------------------- utilities

def _mk_mapper(**kw):
    cfg = CollectorConfig(profile=kw.pop("profile", "default"),
                          tier=kw.pop("tier", "full"))
    return CollectorMapper(cfg)


def _assert_door_valid(ev):
    """The exact validation POST /ingest applies (from_dict + UUIDv7 +
    raw_ref grammar)."""
    CanonicalEvent.from_dict(ev)          # iron laws, strict
    assert UUID7_RE.match(ev["event_id"]), ev["event_id"]
    ref = ev["source"]["raw_ref"]
    assert ref == f"raw://live/{ev['event_id']}"


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


# ------------------------------------------------------------ run events

def test_session_start_maps_to_run_started():
    m = _mk_mapper()
    evs = m.map_hook("on_session_start", session_id="sess-A",
                     model="claude-test", telemetry_schema_version="hermes.observer.v1")
    assert [e["kind"] for e in evs] == ["run_started"]
    ev = evs[0]
    _assert_door_valid(ev)
    assert ev["trace"] == {"run_id": "sess-A"}
    assert ev["payload"] == {"model": "claude-test"}
    assert ev["seq"] == 0
    assert ev["source"]["runtime"] == "hermes"
    assert ev["source"]["native_type"] == "on_session_start"
    assert ev["metadata"]["origin"] == "live"
    assert ev["metadata"]["tier"] == "full"
    assert ev["metadata"]["hook"] == "on_session_start"
    # occurred_at: parseable UTC, close to now
    datetime.fromisoformat(ev["occurred_at"])


def test_session_end_maps_to_run_status_table():
    cases = [
        ({"completed": True, "reason": "cli_close"}, "done", "cli_close"),
        ({"interrupted": True}, "interrupted", None),
        ({"completed": False, "reason": "user_timed_out"}, "failed", "user_timed_out"),
        ({}, "unknown", None),
    ]
    for kwargs, want_status, want_reason in cases:
        m = _mk_mapper()
        m.map_hook("on_session_start", session_id="s1")
        evs = m.map_hook("on_session_end", session_id="s1", **kwargs)
        assert [e["kind"] for e in evs] == ["run_status"], kwargs
        ev = evs[0]
        _assert_door_valid(ev)
        # §Assignment Matrix completeness: run_status ALWAYS carries status
        assert ev["payload"]["status"] == want_status, kwargs
        assert ev["payload"].get("end_reason") == want_reason, kwargs
        assert ev["trace"] == {"run_id": "s1"}


def test_missing_session_id_is_a_mapper_error():
    # A hook we cannot root to a session produces NO event — the fail-open
    # wrapper in plugin_entry turns this raise into a spool record.
    m = _mk_mapper()
    with pytest.raises(ValueError):
        m.map_hook("on_session_start", model="x")


# ------------------------------------------------------------ tool pair

@pytest.mark.parametrize("status,want_ok", [
    # v0.0.10.2 Knife-3 (owner「H4做」12/10) RE-KEY: blocked/cancelled are
    # did-not-complete statuses — neither pass nor fail; ok goes ABSENT
    # (want_ok None), mirroring the R14' status law at the write face.
    # Previously asserted False (pessimistic claim that the old law made).
    ("ok", True), ("error", False), ("blocked", None), ("cancelled", None),
])
def test_tool_pre_post_pair_same_tool_call_id(status, want_ok):
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="s1")
    pre = m.map_hook("pre_tool_call", session_id="s1", tool_name="terminal",
                     args={"command": "ls"}, tool_call_id="call-42",
                     turn_id="t1")
    post = m.map_hook("post_tool_call", session_id="s1", tool_name="terminal",
                      args={"command": "ls"}, result="out:\n  a\nb",
                      status=status, duration_ms=17, tool_call_id="call-42",
                      turn_id="t1")
    assert [e["kind"] for e in pre + post] == ["tool_call", "tool_result"]
    call, result = pre[0], post[0]
    for ev in (call, result):
        _assert_door_valid(ev)
        # the SAME tool_call_id pairs the two events (brief) — payload is
        # schema-frozen {name,args_excerpt}/{name,ok,text_excerpt}, so the
        # pair key rides metadata (source-native mirror).
        assert ev["metadata"]["tool_call_id"] == "call-42"
    assert call["payload"]["name"] == "terminal"
    assert isinstance(call["payload"]["args_excerpt"], str)
    assert json.loads(call["payload"]["args_excerpt"]) == {"command": "ls"}
    if want_ok is None:
        assert "ok" not in result["payload"], result["payload"]
    else:
        assert result["payload"]["ok"] is want_ok
    assert "a b" in result["payload"]["text_excerpt"]      # _norm whitespace fold
    assert result["metadata"]["status"] == status           # closed hook vocab mirrored
    assert result["metadata"]["duration_ms"] == 17
    # pair shares one run; seq strictly increases within the run
    assert call["trace"]["run_id"] == result["trace"]["run_id"] == "s1"
    assert result["seq"] > call["seq"]


# ------------------------------------------------------------ artifact fan-out (v0.0.7 T1)


def test_pre_tool_call_write_file_returns_tool_call_then_artifacts():
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="s1")
    evs = m.map_hook("pre_tool_call", session_id="s1", tool_name="write_file",
                     args={"path": "notes.md", "content": "hello"},
                     tool_call_id="call-w1", turn_id="t1")
    assert [e["kind"] for e in evs] == ["tool_call", "artifact"]
    call, art = evs
    _assert_door_valid(call)
    _assert_door_valid(art)
    # payload == the canonical Artifact shape; summary stays absent
    assert art["payload"] == {"path": "notes.md", "artifact_kind": "file"}
    assert art["seq"] == call["seq"] + 1          # rides right behind
    assert art["trace"] == call["trace"]          # same worker, same run
    assert art["metadata"]["hook"] == "pre_tool_call"
    assert art["metadata"]["tool_call_id"] == "call-w1"


def test_pre_tool_call_artifact_path_complete_past_excerpt_cap():
    # Review Focus 2 (live arm): the grammar is fed the kwargs dict BEFORE
    # _json_args serializes it, so a long-content call still yields the
    # whole path while args_excerpt rides capped at 200.
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="s1")
    path = "/deep/dir/目标file.py"
    evs = m.map_hook("pre_tool_call", session_id="s1", tool_name="patch",
                     args={"old_string": "x" * 400, "new_string": "y",
                           "path": path},
                     tool_call_id="call-w2")
    call, art = evs
    assert len(call["payload"]["args_excerpt"]) == 200
    assert art["payload"]["path"] == path


def test_pre_tool_call_no_artifact_for_read_command_and_unknown_tools():
    # Review Focus 3 (live arm): table misses fan out NOTHING — a single
    # tool_call event, no exception path.
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="s1")
    for tool, args in (("read_file", {"path": "a.py"}),
                       ("terminal", {"command": "echo hi > /tmp/f"}),
                       ("execute_code", {"code": "echo hi > /tmp/f"}),
                       ("mystery_tool", {"path": "a.py"})):
        evs = m.map_hook("pre_tool_call", session_id="s1", tool_name=tool,
                         args=args, tool_call_id="c-" + tool)
        assert [e["kind"] for e in evs] == ["tool_call"], tool


def test_pre_tool_call_artifacts_carry_dispositions_through_the_door(tmp_path):
    """Chaos/ledger extension (plan Step 5): every artifact the live arm
    produces is a FIRST-CLASS door event — each produced event answers
    with exactly one terminal disposition."""
    from argus.backend import ingest
    from argus.backend.storage import Store
    m = _mk_mapper()
    produced = []
    produced += m.map_hook("on_session_start", session_id="s1")
    for i in range(10):
        produced += m.map_hook("pre_tool_call", session_id="s1",
                               tool_name="write_file" if i % 2 else "patch",
                               args={"path": f"f{i}.py", "content": "x",
                                     "old_string": "a", "new_string": "b"},
                               tool_call_id=f"k{i}")
        produced += m.map_hook("post_tool_call", session_id="s1",
                               tool_name="write_file" if i % 2 else "patch",
                               result="written", status="ok",
                               tool_call_id=f"k{i}")
    store = Store(tmp_path / "art.db")
    try:
        status, body = ingest.ingest_events(store, {
            "events": produced, "origin": "live"})
        assert status == 200
        assert [r["disposition"] for r in body["results"]] == \
            ["accepted"] * len(produced), "every event has a terminal state"
        arts = [e for e in produced if e["kind"] == "artifact"]
        assert len(arts) == 10, "artifacts counted in the produced ledger"
    finally:
        store.close()


def test_tool_events_carry_worker_trace_in_child_session():
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="root")
    m.map_hook("subagent_start", parent_session_id="root",
               child_session_id="child", child_goal="do it")
    evs = m.map_hook("pre_tool_call", session_id="child", tool_name="read_file",
                     args={}, tool_call_id="c1")
    assert evs[0]["trace"] == {"run_id": "root", "worker_id": "child",
                               "parent_worker_id": "root"}


# -------------------------------------------------------------- messages

def test_post_llm_call_maps_to_message_pair_with_caps():
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="s1")
    long_user = "u" * 3000
    long_asst = "a" * 3000
    evs = m.map_hook("post_llm_call", session_id="s1", turn_id="t1",
                     user_message=long_user, assistant_response=long_asst,
                     model="claude-test")
    assert [e["kind"] for e in evs] == ["message", "message"]
    user, asst = evs
    for ev in (user, asst):
        _assert_door_valid(ev)
    assert user["payload"] == {"role": "user", "text": "u" * 2000}   # MESSAGE_TEXT_CAP discipline
    assert asst["payload"] == {"role": "assistant", "text": "a" * 2000}
    assert asst["metadata"]["turn_id"] == "t1"


def test_post_llm_call_empty_side_is_omitted():
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="s1")
    evs = m.map_hook("post_llm_call", session_id="s1",
                     user_message="", assistant_response="hi")
    assert [e["payload"] for e in evs] == [{"role": "assistant", "text": "hi"}]


# ------------------------------------------------------------- subagents

def test_subagent_start_stop_map_to_worker_events():
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="root")
    start = m.map_hook("subagent_start", parent_session_id="root",
                       parent_turn_id="t1", child_session_id="kid",
                       child_role="worker", child_goal="survey " * 200)
    stop = m.map_hook("subagent_stop", parent_session_id="root",
                      child_session_id="kid", child_status="completed",
                      duration_ms=900)
    assert [e["kind"] for e in start] == ["worker_spawned"]
    assert [e["kind"] for e in stop] == ["worker_status"]
    for ev in start + stop:
        _assert_door_valid(ev)
        assert ev["trace"] == {"run_id": "root", "worker_id": "kid",
                               "parent_worker_id": "root"}
    assert len(start[0]["payload"]["goal_excerpt"]) == 500   # GOAL_CAP
    assert start[0]["payload"]["goal_excerpt"].startswith("survey ")
    assert stop[0]["payload"] == {"status": "done"}      # status_map: completed->done
    assert stop[0]["metadata"]["duration_ms"] == 900


@pytest.mark.parametrize("raw,want", [("completed", "done"), ("failed", "failed"),
                                      ("interrupted", "failed"), ("weird", "unknown")])
def test_worker_status_uses_importer_status_map(raw, want):
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="root")
    m.map_hook("subagent_start", parent_session_id="root",
               child_session_id="kid", child_goal="g")
    evs = m.map_hook("subagent_stop", parent_session_id="root",
                     child_session_id="kid", child_status=raw)
    assert evs[0]["payload"] == {"status": want}
    assert want in STATUSES


def test_child_session_hooks_do_not_emit_run_events():
    # A child session that also fires on_session_start/end must NOT get a
    # second run_started / run_status: the importer arm maps child session
    # rows to worker_* (normalizers/hermes.py _session_events), and
    # subagent_start/stop already own those facts here (documented rule).
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="root")
    m.map_hook("subagent_start", parent_session_id="root",
               child_session_id="kid", child_goal="g")
    assert m.map_hook("on_session_start", session_id="kid") == []
    assert m.map_hook("on_session_end", session_id="kid", completed=True) == []


# ----------------------------------------------------- seq / identity core

def test_seq_monotone_per_run_and_event_ids_unique():
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="A")
    m.map_hook("on_session_start", session_id="B")
    a = [m.map_hook("pre_tool_call", session_id="A", tool_name="t", args={},
                    tool_call_id=f"a{i}")[0] for i in range(5)]
    b = [m.map_hook("pre_tool_call", session_id="B", tool_name="t", args={},
                    tool_call_id=f"b{i}")[0] for i in range(5)]
    assert [e["seq"] for e in a] == [1, 2, 3, 4, 5]   # run_started took 0
    assert [e["seq"] for e in b] == [1, 2, 3, 4, 5]   # independent counters
    ids = [e["event_id"] for e in a + b]
    assert len(set(ids)) == 10                        # §ID source-side mint, no reuse


def test_derive_run_id_matches_importer_root_walk():
    # CROSS-CHECK (brief): the collector's derivation equals the importer's
    # rule — normalizers.hermes._root_of over the FK sessions map — on the
    # same parent chain. This is the anti-mutation pin: if derive_run_id
    # ever stops being deterministic-in-session-identity, this test goes RED.
    chain = {"c3": "c2", "c2": "c1", "c1": None}     # c1 is root
    parents = {k: v for k, v in chain.items() if v}
    sessions_map = {k: {"parent_session_id": v} for k, v in chain.items()}
    from argus.backend.normalizers import hermes as norm
    for sid in chain:
        assert derive_run_id(sid, parents) == norm._root_of(sid, sessions_map), sid


def test_derive_run_id_cycle_guard():
    parents = {"a": "b", "b": "a"}                    # pathological map
    rid = derive_run_id("a", parents)                 # must terminate
    assert rid in ("a", "b")


def test_all_produced_kinds_are_in_contract_kinds():
    m = _mk_mapper()
    produced = []
    produced += m.map_hook("on_session_start", session_id="s")
    produced += m.map_hook("post_llm_call", session_id="s",
                           user_message="hi", assistant_response="yo")
    produced += m.map_hook("pre_tool_call", session_id="s", tool_name="x",
                           args={}, tool_call_id="k")
    produced += m.map_hook("post_tool_call", session_id="s", tool_name="x",
                           result="r", status="ok", tool_call_id="k")
    produced += m.map_hook("subagent_start", parent_session_id="s",
                           child_session_id="k2", child_goal="g")
    produced += m.map_hook("subagent_stop", parent_session_id="s",
                           child_session_id="k2", child_status="completed")
    produced += m.map_hook("on_session_end", session_id="s", completed=True)
    assert produced and all(e["kind"] in KINDS for e in produced)
    # every event validates through the door rules
    for ev in produced:
        _assert_door_valid(ev)


def test_mapper_thread_lock_serializes_hook_entries():
    # The SDK fires hooks from any host thread; per-run seq stays unique.
    m = _mk_mapper()
    m.map_hook("on_session_start", session_id="s1")

    def hammer():
        for i in range(20):
            m.map_hook("pre_tool_call", session_id="s1", tool_name="t",
                       args={}, tool_call_id=f"x{threading.get_ident()}{i}")

    ts = [threading.Thread(target=hammer) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    # seqs are internal; verify via the store-visible invariant instead:
    evs = [m.map_hook("post_tool_call", session_id="s1", tool_name="t",
                     result="r", status="ok", tool_call_id=f"y{i}")[0]
           for i in range(3)]
    assert sorted(e["seq"] for e in evs) == list(range(81, 84))
