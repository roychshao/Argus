"""Explicit run lifecycle — Task 1 (run declaration) + Task 2 (worker binding).

Roy 12/13 design (docs/design/2026-12-13-explicit-run-lifecycle-design.md):
a run exists ONLY when the main session declares it via `argus import-profile`
(which mints a UUIDv7 run_id + binds the profile); a subagent's import binds
that WORKER to an inner profile (never mints a run); undeclared-session events
drop at the door. These tests pin the new collector semantics.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig
from collector.hermes.mapper import CollectorMapper
from argus.events import CanonicalEvent

_UUID7 = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def _valid(ev):
    CanonicalEvent.from_dict(ev)
    assert ev["source"]["raw_ref"].startswith("raw://live/")
    assert _UUID7.match(ev["event_id"])
    return ev


def _profile(tmp_path, pid="prof-1", name="P"):
    p = tmp_path / f"{pid}.toml"
    p.write_text(f'[meta]\nid = "{pid}"\nname = "{name}"\n')
    return p


def _import(m, sid, path, tool="terminal"):
    return [_valid(e) for e in m.map_hook(
        "pre_tool_call", session_id=sid, tool_name=tool,
        args=f"argus import-profile {path}")]


# ---------------------------------------------------- Task 1: run declaration

def test_import_mints_a_new_run_and_binds_it(tmp_path):
    p = _profile(tmp_path)
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s1", model="gpt")  # caches, emits nothing
    evs = _import(m, "s1", p)
    kinds = [e["kind"] for e in evs]
    assert "run_started" in kinds and "profile_bound" in kinds
    bound = next(e for e in evs if e["kind"] == "profile_bound")
    started = next(e for e in evs if e["kind"] == "run_started")
    rid = bound["trace"]["run_id"]
    # run_id is a MINTED uuid7 — never the session id
    assert _UUID7.match(rid)
    assert rid != "s1"
    assert started["trace"]["run_id"] == rid
    assert bound["payload"]["profile_id"] == "prof-1"


def test_undeclared_session_events_are_dropped():
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s1", model="gpt")
    # no import yet -> no run declared -> the tool_call drops (never stored)
    assert m.map_hook("pre_tool_call", session_id="s1", tool_name="t",
                      args="ls") == []


def test_session_start_emits_nothing():
    m = CollectorMapper(CollectorConfig())
    assert m.map_hook("on_session_start", session_id="s1", model="gpt") == []


def test_session_end_without_a_run_is_silent():
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s1", model="gpt")
    assert m.map_hook("on_session_end", session_id="s1", completed=True) == []


def test_session_end_closes_the_current_run(tmp_path):
    p = _profile(tmp_path)
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s1", model="gpt")
    evs = _import(m, "s1", p)
    rid = next(e for e in evs if e["kind"] == "profile_bound")["trace"]["run_id"]
    end = [_valid(e) for e in m.map_hook("on_session_end", session_id="s1",
                                         completed=True)]
    assert [e["kind"] for e in end] == ["run_status"]
    assert end[0]["trace"]["run_id"] == rid


def test_root_events_carry_no_worker_id(tmp_path):
    p = _profile(tmp_path)
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s1", model="gpt")
    for e in _import(m, "s1", p):
        assert e["trace"].get("worker_id") is None


def test_second_import_mints_another_run(tmp_path):
    p = _profile(tmp_path, "prof-2", "Q")
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s1", model="gpt")
    first = _import(m, "s1", _profile(tmp_path, "prof-1", "P"))
    second = _import(m, "s1", p)
    r1 = next(e for e in first if e["kind"] == "profile_bound")["trace"]["run_id"]
    r2 = next(e for e in second if e["kind"] == "profile_bound")["trace"]["run_id"]
    assert r1 != r2  # each import = one task = one run


# -------------------------------------------------- Task 2: worker binding

def _run_of(m, evs):
    return next(e for e in evs if e["kind"] == "profile_bound")["trace"]["run_id"]


def test_child_import_binds_worker_not_run(tmp_path):
    # A child session's import binds that WORKER to an inner profile — it
    # never mints a run. The child rides the parent's declared run.
    outer = _profile(tmp_path, "outer")
    inner = _profile(tmp_path, "inner", "Inner")
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="root", model="gpt")
    R = _run_of(m, _import(m, "root", outer))
    m.map_hook("subagent_start", parent_session_id="root",
               child_session_id="w", child_goal="g")
    evs = [_valid(e) for e in m.map_hook(
        "pre_tool_call", session_id="w", tool_name="terminal",
        args=f"argus import-profile {inner}")]
    kinds = [e["kind"] for e in evs]
    assert "run_started" not in kinds           # child never mints a run
    bound = next(e for e in evs if e["kind"] == "profile_bound")
    assert bound["trace"]["run_id"] == R        # rides the parent's run
    assert bound["trace"]["worker_id"] == "w"   # binds the worker
    assert bound["payload"]["profile_id"] == "inner"


def test_child_of_an_undeclared_parent_drops():
    # A worker spawned when the parent has no run has nothing to ride —
    # its events drop (never stored, never fabricated).
    m = CollectorMapper(CollectorConfig())
    m.map_hook("subagent_start", parent_session_id="p", child_session_id="c",
               child_goal="g")
    assert m.map_hook("pre_tool_call", session_id="c", tool_name="t",
                      args="ls") == []


def test_spawn_pin_is_not_dragged_by_later_reimport(tmp_path):
    # The pin is taken at spawn time; a later parent re-import (new run)
    # does NOT drag an already-spawned worker along.
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="root", model="gpt")
    R1 = _run_of(m, _import(m, "root", _profile(tmp_path, "a")))
    m.map_hook("subagent_start", parent_session_id="root",
               child_session_id="w", child_goal="g")
    R2 = _run_of(m, _import(m, "root", _profile(tmp_path, "b", "B")))
    assert R1 != R2
    ev = _valid(m.map_hook("post_tool_call", session_id="w", tool_name="t",
                           status="ok")[0])
    assert ev["trace"]["run_id"] == R1  # still pinned to the spawn-time run


def test_grandchild_rides_through_inheritance(tmp_path):
    # Recursion: a sub-subagent inherits its parent's pin (the root's run),
    # riding the same run without re-walking any FK chain.
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="root", model="gpt")
    R = _run_of(m, _import(m, "root", _profile(tmp_path, "a")))
    m.map_hook("subagent_start", parent_session_id="root",
               child_session_id="mid", child_goal="g")
    m.map_hook("subagent_start", parent_session_id="mid",
               child_session_id="gc", child_goal="g")
    ev = _valid(m.map_hook("post_tool_call", session_id="gc", tool_name="t",
                           status="ok")[0])
    assert ev["trace"]["run_id"] == R
    assert ev["trace"]["worker_id"] == "gc"