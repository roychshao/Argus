"""RED (2026-12-17, Roy's call): the fix loop must be visible on the
workflow DAG — node-level rework markers driven by `iteration_marker`.

Roy chose option A: show an iteration/rework marker on the phase node
that ran the fix loop, driven by the iteration_marker count (e.g.
"rework x3"), forward-only friendly, no profile change. The fix-loop
carrier is `argus mark-iteration <check-id>` (an iteration_marker event,
payload {"check_id": ...}); it names the check it is iterating toward,
NOT a phase. So the rework belongs to the node that GATES on that check
(done_when check:<id>) — the EARLIEST declared node referencing it (the
first gate is where the iteration happens; a shared check attributes to
its first gate, never to every gate — that would over-claim rework on
nodes that never looped). rework_count = marker_count - 1 (>= 1 only; a
single observation is a real zero, absence is never 0).

These tests fail until `observation.iteration_facts` + the run_detail
`node_reworks` face exist. The harness mirrors test_worker_chip_faces
(the same pure-function + route-test pattern).
"""
import os
from pathlib import Path

import pytest

from argus.backend.observation import iteration_facts
from argus.backend.query import run_detail
from argus.backend.ingest import ingest_events
from argus.backend.storage import Store
from argus.events import new_event_id


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    """declared TOML lookups never escape into the repo working dir."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


# ------------------------------------------------------------------ helpers
def _ev(run, seq, kind, payload, ts=None, worker_id=None):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker_id is not None:
        trace["worker_id"] = worker_id
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-12-13T00:00:00+00:00",
        "source": {"runtime": "fixloop-test", "native_id": f"n-{eid[:8]}",
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind, "payload": payload,
    }


def _iter_ev(run, seq, check_id, worker_id=None, ts=None):
    return _ev(run, seq, "iteration_marker", {"check_id": check_id},
               ts=ts, worker_id=worker_id)


def _ingest(store, events):
    status, body = ingest_events(store, {"events": events,
                                         "origin": "live"})
    assert status == 200, body
    return body


def _declare(text, name):
    d = Path(os.environ["ARGUS_DATA"]) / "profiles"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


# ------------------------------------------------------- unit: the facts

# implement gates suite-green FIRST; verify gates it too (shared check).
_NODES = [
    {"id": "implement", "done_when": ["check:suite-green"]},
    {"id": "verify", "done_when": ["check:suite-green",
                                   "check:verify-complete"]},
]


def test_rework_count_is_markers_minus_one_on_the_gating_node():
    # 4 iteration markers toward suite-green -> implement reworked 3x.
    events = [_iter_ev("r1", i, "suite-green") for i in range(1, 5)]
    assert iteration_facts(events, _NODES) == [
        {"phase": "implement", "rework_count": 3}]


def test_single_observation_is_a_real_zero_not_a_claim():
    # One marker = the first attempt, zero reworks -> no claim.
    events = [_iter_ev("r1", 1, "suite-green")]
    assert iteration_facts(events, _NODES) is None


def test_no_iteration_markers_is_absence_not_zero():
    events = [_ev("r1", 1, "stage_marker",
                  {"stage_name": "implement", "stage_kind": "gate"})]
    assert iteration_facts(events, _NODES) is None


def test_shared_check_attributes_to_the_earliest_gate_only():
    # suite-green gates BOTH implement and verify; the rework rides the
    # EARLIEST (implement) — never verify (it never looped).
    events = [_iter_ev("r1", i, "suite-green") for i in range(1, 4)]
    facts = iteration_facts(events, _NODES)
    assert facts == [{"phase": "implement", "rework_count": 2}]
    assert all(f["phase"] != "verify" for f in facts)


def test_worker_emitted_iteration_counts_too():
    # a fix loop inside a worker still reworks the main node that gates
    # the check — attribution is by the check, not the emitter.
    events = [_iter_ev("r1", i, "suite-green", worker_id="w1")
              for i in range(1, 4)]
    assert iteration_facts(events, _NODES) == [
        {"phase": "implement", "rework_count": 2}]


def test_two_iterated_checks_on_one_node_take_the_max():
    # a node gated by two iterated checks reports the LARGER rework count
    # (the most-iterated gate), not a sum that would over-claim.
    nodes = [{"id": "implement",
              "done_when": ["check:suite-green", "check:lint-clean"]}]
    events = ([_iter_ev("r1", i, "suite-green") for i in range(1, 4)] +
              [_iter_ev("r1", i + 10, "lint-clean") for i in range(1, 3)])
    assert iteration_facts(events, nodes) == [
        {"phase": "implement", "rework_count": 2}]


def test_malformed_events_do_not_explode():
    bad = [None, {"kind": "iteration_marker"},
           {"kind": "iteration_marker", "payload": {"check_id": ""}},
           {"kind": "iteration_marker", "payload": None},
           {"kind": "iteration_marker", "payload": {"check_id": 5}}]
    assert iteration_facts(bad, _NODES) is None
    assert iteration_facts([], _NODES) is None
    assert iteration_facts(None, _NODES) is None


# ------------------------------------------- wire: node_reworks face

FIXLOOP = """
[meta]
version = 2
id = "fixloop-prof"
stability = "stable"
display_name = "Fixloop"

[workflow]
version = 2

[[workflow.nodes]]
id = "implement"
label = "Implement"
done_when = ["check:suite-green"]

[[workflow.nodes]]
id = "verify"
label = "Verify"
done_when = ["check:suite-green", "check:verify-complete"]

[[workflow.edges]]
from = "implement"
to = "verify"
kind = "sequential"

[[workflow.checks]]
id = "suite-green"
statement = "the suite passes"

[[workflow.checks]]
id = "verify-complete"
statement = "verification is complete"
"""


def _fixloop_run(store, run_id, n_iter):
    events = [_ev(run_id, 0, "run_started", {"title": f"{run_id} fixloop"})]
    for i in range(1, n_iter + 1):
        events.append(_iter_ev(run_id, i, "suite-green",
                               ts=f"2026-12-13T00:00:{i:02d}+00:00"))
    events.append(_ev(run_id, 99, "run_status", {"status": "done"},
                      ts="2026-12-13T00:01:00+00:00"))
    _ingest(store, events)
    _ingest(store, [_ev(run_id, 100, "profile_bound",
                        {"profile_id": "fixloop-prof"},
                        ts="2026-12-13T00:02:00+00:00")])


def test_run_detail_carries_node_reworks_face(store):
    _declare(FIXLOOP, "fixloop.toml")
    _fixloop_run(store, "r-fl", 4)  # 4 markers -> rework_count 3
    d = run_detail(store, "r-fl")
    assert d.get("node_reworks") == [
        {"phase": "implement", "rework_count": 3}]


def test_run_detail_omits_node_reworks_when_no_iterations(store):
    """The absence law: a run with no iteration_marker carries NO face —
    the key stays ABSENT, never an empty list or a zero."""
    _declare(FIXLOOP, "fixloop.toml")
    events = [
        _ev("r-no", 0, "run_started", {"title": "r-no"}),
        _ev("r-no", 1, "stage_marker",
            {"stage_name": "implement", "stage_kind": "gate"},
            ts="2026-12-13T00:00:01+00:00"),
        _ev("r-no", 99, "run_status", {"status": "done"},
            ts="2026-12-13T00:01:00+00:00"),
    ]
    _ingest(store, events)
    _ingest(store, [_ev("r-no", 100, "profile_bound",
                        {"profile_id": "fixloop-prof"},
                        ts="2026-12-13T00:02:00+00:00")])
    d = run_detail(store, "r-no")
    assert "node_reworks" not in d