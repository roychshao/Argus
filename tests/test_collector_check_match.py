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
