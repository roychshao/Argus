"""Collector check-match tests — check-evidence-progress Task 3.

At ``post_tool_call``, when the hook args hit a flat ``match`` token
list on a check row of the run's bound profile AND the host's typed
status is ``"ok"``, the collector emits a ``stage_marker`` with
``{stage_kind: "gate", stage_name: <check id>}``. Ruling 4a: reuse the
EXISTING stage_marker wire kind — no new kind, no openapi change.

Matching semantics equal argus/check_tokens.py's word-boundary regex
(case-sensitive; multi-word phrases need exact word order) — v1 limits
accepted, not widened. The flat token list comes from Task 2's
``workflow.checks[].match`` field; the collector stays standalone (no
``argus`` import at runtime).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig
from collector.hermes.mapper import CollectorMapper
from argus.events import CanonicalEvent


_PROFILE = '''\
[meta]
id = "prof-checks"
name = "P"

[[workflow.checks]]
id = "unit-tests"
statement = "Unit tests pass"
match = ["pytest", "unittest"]

[[workflow.checks]]
id = "lint"
statement = "Lint is clean"
match = ["ruff"]

[[workflow.checks]]
id = "no-anchor"
statement = "Row without a match anchor"
'''


def _declared(tmp_path, sid="s"):
    """A mapper with a run DECLARED on `sid` (root import of a profile
    carrying workflow.checks rows: two anchored, one without)."""
    p = tmp_path / "checks.toml"
    p.write_text(_PROFILE)
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id=sid, model="gpt")
    m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                args=f"argus import-profile {p}")
    return m


def _markers(evs):
    return [e for e in evs if e["kind"] == "stage_marker"]


def test_match_token_with_ok_status_emits_gate_marker(tmp_path):
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="pytest -q tests/")
    marks = _markers(evs)
    assert len(marks) == 1
    mark = marks[0]
    assert mark["payload"] == {"stage_kind": "gate",
                               "stage_name": "unit-tests"}
    # the wire contract accepts it (ruling 4a: existing kind, no schema change)
    CanonicalEvent.from_dict(mark)
    assert mark["source"]["raw_ref"].startswith("raw://live/")


def test_error_status_emits_no_gate_marker(tmp_path):
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="error", args="pytest -q")
    assert _markers(evs) == []


def test_args_matching_nothing_emits_no_gate_marker(tmp_path):
    # also pins the no-anchor row: a row WITHOUT a match anchor can never
    # hit (absence is not a wildcard).
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="ls -la")
    assert _markers(evs) == []


def test_undeclared_run_drops_gate_marker():
    # iron law: no declared run -> every event drops, marker included.
    m = CollectorMapper(CollectorConfig())
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="pytest -q")
    assert evs == []


def test_word_boundary_and_case_sensitivity(tmp_path):
    # v1 limits (carried from Task 1 review, accepted): case-sensitive,
    # word-boundary — "pytestx" and "PYTEST" never hit; "python -m
    # pytest tests" does.
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="python -m pytest tests/")
    assert [e["payload"]["stage_name"] for e in _markers(evs)] == ["unit-tests"]
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="pytestx")
    assert _markers(evs) == []
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="PYTEST -q")
    assert _markers(evs) == []


def test_only_the_hit_check_emits_its_gate(tmp_path):
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="ruff check .")
    assert [e["payload"]["stage_name"] for e in _markers(evs)] == ["lint"]


def test_multi_word_phrase_needs_exact_word_order(tmp_path):
    # v1 limit pinned (Task 1 carry-forward): a multi-word token matches
    # only with exact single-space word order — "npm run test" never hits
    # the "npm test" family; "npm test" does.
    p = tmp_path / "phrase.toml"
    p.write_text('[meta]\nid = "prof-phrase"\nname = "P"\n\n'
                 '[[workflow.checks]]\nid = "node-pkg"\n'
                 'statement = "Package scripts pass"\n'
                 'match = ["npm test"]\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                args=f"argus import-profile {p}")
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="npm run test")
    assert _markers(evs) == []
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="npm test")
    assert [e["payload"]["stage_name"] for e in _markers(evs)] == ["node-pkg"]


# ---- Task 1 (progress-markers): the mark-gate convention command ----------

_MARK_GATE_PROFILE = '''\
[meta]
id = "prof-mark-gate"
name = "P"

[[workflow.checks]]
id = "suite-green"
statement = "Full suite green"
match = ["pytest"]
'''


def _suite_green_declared(tmp_path, sid="s"):
    """A mapper with a run DECLARED on `sid` whose bound profile carries a
    `suite-green` check (the mark-gate convention target). Mirrors
    `_declared`'s fixture shape."""
    p = tmp_path / "mark_gate.toml"
    p.write_text(_MARK_GATE_PROFILE)
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id=sid, model="gpt")
    m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                args=f"argus import-profile {p}")
    return m


def test_mark_gate_ok_emits_gate_marker(tmp_path):
    # tool-call args command "argus mark-gate suite-green", status "ok"
    # -> exactly one stage_marker {stage_kind:"gate", stage_name:"suite-green"}
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-gate suite-green")
    marks = _markers(evs)
    assert len(marks) == 1
    mark = marks[0]
    assert mark["payload"] == {"stage_kind": "gate",
                               "stage_name": "suite-green"}
    # the wire contract accepts it (same shape Task 3 emits — ruling 4a)
    CanonicalEvent.from_dict(mark)
    assert mark["source"]["raw_ref"].startswith("raw://live/")


def test_mark_gate_prose_does_not_emit(tmp_path):
    # args mention the literal "mark-gate" as ordinary prose — NOT followed
    # by a lowercase check-id word (a colon follows, then the description)
    # -> no stage_marker.
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok",
                     args="the handbook documents mark-gate: a phase-boundary "
                          "convention (see docs) in full")
    assert _markers(evs) == []


def test_mark_gate_non_ok_status_emits_nothing(tmp_path):
    # command "argus mark-gate suite-green", status "error" -> no marker.
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="error", args="argus mark-gate suite-green")
    assert _markers(evs) == []


def test_mark_gate_unbound_run_emits_nothing():
    # command "argus mark-gate suite-green" but run_id_for(sid) is None
    # -> every event drops (iron law), marker included.
    m = CollectorMapper(CollectorConfig())
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-gate suite-green")
    assert evs == []


def test_mark_gate_undeclared_check_id_still_emits(tmp_path):
    # collector-stays-dumb ruling: the check id is NOT validated against the
    # bound profile's checks — an id the profile does NOT declare ("ghost-check"
    # is absent from the bound profile, which carries only "suite-green") still
    # mints a stage_marker; the backend drops unknowns, not the collector.
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-gate ghost-check")
    marks = _markers(evs)
    assert len(marks) == 1
    mark = marks[0]
    assert mark["payload"] == {"stage_kind": "gate",
                               "stage_name": "ghost-check"}
    # the wire contract accepts it (same shape as Task 3 — ruling 4a)
    CanonicalEvent.from_dict(mark)


def test_mark_iteration_emits_iteration_marker(tmp_path):
    """Task 1b: mark-iteration emits iteration_marker to track fix loop attempts."""
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-iteration unit-tests")
    # Should emit iteration_marker, not stage_marker
    iter_markers = [e for e in evs if e["kind"] == "iteration_marker"]
    assert len(iter_markers) == 1
    iter_mark = iter_markers[0]
    assert iter_mark["payload"] == {"check_id": "unit-tests"}
    # the wire contract accepts it
    CanonicalEvent.from_dict(iter_mark)
    assert iter_mark["source"]["raw_ref"].startswith("raw://live/")


def test_mark_iteration_undeclared_check_still_emits(tmp_path):
    """Task 1b: mark-iteration with undeclared check id still emits (backend drops unknowns)."""
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-iteration ghost-check")
    iter_markers = [e for e in evs if e["kind"] == "iteration_marker"]
    assert len(iter_markers) == 1
    iter_mark = iter_markers[0]
    assert iter_mark["payload"] == {"check_id": "ghost-check"}
    CanonicalEvent.from_dict(iter_mark)


def test_mark_stage_ok_emits_plan_task_marker(tmp_path):
    # tool-call args command "argus mark-stage implement-api", status "ok"
    # -> exactly one stage_marker {stage_kind:"plan_task", stage_name:"implement-api"}
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-stage implement-api")
    marks = _markers(evs)
    assert len(marks) == 1
    mark = marks[0]
    assert mark["payload"] == {"stage_kind": "plan_task",
                               "stage_name": "implement-api"}
    # the wire contract accepts the plan_task shape
    CanonicalEvent.from_dict(mark)
    assert mark["source"]["raw_ref"].startswith("raw://live/")


def test_mark_stage_prose_does_not_emit(tmp_path):
    # args mention the literal "mark-stage" as ordinary prose — NOT followed
    # by a lowercase node-id word (a colon follows, then the description)
    # -> no stage_marker.
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok",
                     args="the handbook documents mark-stage: a stage-declaration "
                          "convention (see docs) in full")
    assert _markers(evs) == []


def test_mark_stage_non_ok_status_emits_nothing(tmp_path):
    # command "argus mark-stage implement-api", status "error" -> no marker.
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="error", args="argus mark-stage implement-api")
    assert _markers(evs) == []


def test_mark_stage_unbound_run_emits_nothing():
    # command "argus mark-stage implement-api" but run_id_for(sid) is None
    # -> every event drops (iron law), marker included.
    m = CollectorMapper(CollectorConfig())
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-stage implement-api")
    assert evs == []


def test_mark_stage_undeclared_node_id_still_emits(tmp_path):
    # collector-stays-dumb ruling: the node id is NOT validated against the
    # bound profile's nodes — an id the profile does NOT declare ("ghost-node"
    # is absent, the fixture declares no nodes) still mints a plan_task marker;
    # the projection drops unknowns, not the collector.
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-stage ghost-node")
    marks = _markers(evs)
    assert len(marks) == 1
    mark = marks[0]
    assert mark["payload"] == {"stage_kind": "plan_task",
                               "stage_name": "ghost-node"}
    CanonicalEvent.from_dict(mark)


def test_mark_stage_from_subagent_carries_worker_id(tmp_path):
    # THE anchor test (Roy ruling 12/20): a subagent (child session) emits
    # mark-stage. The child rides the parent's run via the spawn-time pin;
    # _event stamps trace.worker_id (child session) — so the tasks projection
    # can land a worker chip on the declared node. This is the ONLY thing that
    # makes subagent multiplicity visible on the DAG.
    m = _suite_green_declared(tmp_path, sid="parent")
    m.map_hook("subagent_start", parent_session_id="parent",
               child_session_id="child", child_goal="build the api node")
    evs = m.map_hook("post_tool_call", session_id="child", tool_name="terminal",
                     status="ok", args="argus mark-stage implement-api")
    marks = _markers(evs)
    assert len(marks) == 1
    mark = marks[0]
    assert mark["payload"] == {"stage_kind": "plan_task",
                               "stage_name": "implement-api"}
    # the child session stamp is what the worker chip keys on
    assert mark["trace"]["worker_id"] == "child"
    CanonicalEvent.from_dict(mark)


def test_mark_stage_root_session_has_no_worker_id(tmp_path):
    # the ROOT session's mark-stage carries NO worker_id (only child sessions
    # do) — so a root mark-stage lights the node but lands no chip.
    m = _suite_green_declared(tmp_path, sid="s")
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok", args="argus mark-stage implement-api")
    marks = _markers(evs)
    assert len(marks) == 1
    assert "worker_id" not in marks[0]["trace"]


# ---- 12/16 live-test regression: prose must NOT mint convention markers ----
# The 2026-12-16 live test showed the loose grammar firing on prose inside
# command strings: a shell comment and an echoed sentence each produced a
# garbage stage_marker. The grammar now requires the literal `argus`
# command token immediately before the convention verb.

def test_mark_gate_shell_comment_prose_emits_nothing(tmp_path):
    # live garbage case #1: "# no-op argus shim: mark-gate markers are ..."
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok",
                     args="printf '#!/bin/sh\\n# no-op argus shim: mark-gate "
                          "markers are collector-matched command strings\\n"
                          "exit 0\\n' > /tmp/argus")
    assert _markers(evs) == []


def test_mark_gate_prose_without_command_form_emits_nothing(tmp_path):
    # live garbage case #2: prose echoing "mark-gate is collector-matched"
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok",
                     args="echo argus not on PATH (mark-gate is "
                          "collector-matched per skill)")
    assert _markers(evs) == []


def test_mark_iteration_prose_emits_nothing(tmp_path):
    # symmetric fix for the mark-iteration grammar (Task 1b)
    m = _declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok",
                     args="docs: mark-iteration is a convention (see skill)")
    assert [e for e in evs if e["kind"] == "iteration_marker"] == []


def test_mark_gate_full_path_invocation_still_emits(tmp_path):
    # positive control: a full-path invocation still contains the
    # `argus mark-gate <id>` token sequence (\b holds after "/")
    m = _suite_green_declared(tmp_path)
    evs = m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
                     status="ok",
                     args="PATH=/opt/bin:$PATH /opt/bin/argus mark-gate "
                          "suite-green")
    marks = _markers(evs)
    assert len(marks) == 1
    assert marks[0]["payload"]["stage_name"] == "suite-green"
