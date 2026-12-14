"""v0.0.14 rework COUNT — the pure observation-layer count law (Roy's rule).

count = (the number of ``verify``-family stage_marker plan_task events in
the run) - 1, derived PURELY from the observed event stream:

- the client agent emits NO rework signal — the closed 9-kind wire
  vocabulary is untouched (no 'rework'/'retry'/'attempt' kind), and
  contracts/ is NOT touched: the count rides the EXISTING channels (the
  canonical events + the declared graph's rollback edge rows + the tasks
  projection's marker tasks) or not at all;
- ``count_reworks`` is PURE (stdlib-only, zero I/O, replay-deterministic)
  — the derive_tasks discipline; nothing derived is ever stored;
- the law: x3 markers -> 2, x1 -> 0 (a REAL count — the gate fired once
  and never re-fired), x0 -> None (absence is never 0 — the absent != 0 iron
  law); markers at stages WITHOUT a declared rollback out-edge and
  non-plan_task markers never count; no declared rollback edge -> None
  (the condition is not declared — nothing to count);
- END-TO-END on the demo corpus: the rework template's run (verify
  marker x3) counts 2 through the WIRE channel ALONE — the canonical
  events + the declared graph rows — and the wire's tasks projection
  agrees (verify marker tasks - 1): no new field anywhere carries it.
"""
import copy

import pytest

from argus import demo
from argus import tasks as T
from argus.backend.query import run_detail
from argus.backend.storage import Store
from argus.events import new_event_id

RUN = "run-rework"
TS = "2026-12-06T00:00:00+00:00"

#: the demo profile's declared rework edge (verify -> implement, the
#: L4-declared way back) — the ONLY thing the count law keys on.
ROLLBACK = {"from": "verify", "to": "implement", "kind": "rollback",
            "on": "fail"}


def ev(seq, kind, payload):
    """A canonical-shaped event (the count law reads kind + payload
    ONLY — the same input contract derive_tasks consumes)."""
    return {"event_id": new_event_id(), "occurred_at": TS,
            "source": {"runtime": "hermes", "native_id": f"n{seq}",
                       "native_type": "session",
                       "raw_ref": f"raw://h/{seq}"},
            "trace": {"run_id": RUN}, "seq": seq, "kind": kind,
            "payload": payload}


def marker(seq, name, kind="plan_task"):
    return ev(seq, "stage_marker", {"stage_name": name, "stage_kind": kind})


def verify_markers(n):
    return [marker(i, "verify") for i in range(n)]


# ------------------------------------------------------- the count law

def test_three_verify_markers_count_two():
    # Roy's rule verbatim: 3 observed gate markers -> 2 reworks.
    assert T.count_reworks(verify_markers(3), [ROLLBACK]) == 2


def test_single_marker_counts_zero():
    # one observation -> 0: a REAL count (the gate fired once, never
    # re-fired), never confused with the absence below.
    assert T.count_reworks(verify_markers(1), [ROLLBACK]) == 0


def test_no_marker_is_absent_never_zero():
    # the gate was never observed -> NO count exists (absent != 0).
    assert T.count_reworks([], [ROLLBACK]) is None
    assert T.count_reworks([ev(0, "run_started", {"title": "x"})],
                           [ROLLBACK]) is None


def test_no_declared_rollback_edge_is_absent():
    # the condition is not DECLARED -> nothing to count, even with
    # verify markers in the stream: the law keys on the declared
    # rollback out-edge rows, never on a hardcoded stage name.
    assert T.count_reworks(verify_markers(3), []) is None
    assert T.count_reworks(verify_markers(3), None) is None


def test_other_stages_and_kinds_never_count():
    edges = [ROLLBACK,
             {"from": "implement", "to": "verify", "kind": "sequential"}]
    # markers at stages WITHOUT a rollback out-edge never count
    assert T.count_reworks([marker(0, "implement"), marker(1, "implement"),
                            marker(2, "implement")], edges) is None
    # non-plan_task markers (stage boundaries) never count
    assert T.count_reworks(
        [marker(0, "verify", kind="review"),
         marker(1, "verify", kind="gate"),
         marker(2, "verify", kind="other")], [ROLLBACK]) is None
    # plan_task verify markers alongside them DO count (2 - 1)
    assert T.count_reworks(
        [marker(0, "verify", kind="review"), marker(1, "verify"),
         marker(2, "verify")], [ROLLBACK]) == 1


def test_pure_deterministic_no_mutation():
    events = verify_markers(3) + [marker(3, "design")]
    edges = [dict(ROLLBACK)]
    snap_e, snap_edges = copy.deepcopy(events), copy.deepcopy(edges)
    assert T.count_reworks(events, edges) == 2
    assert T.count_reworks(events, edges) == 2   # replay-deterministic
    assert events == snap_e and edges == snap_edges   # inputs untouched


# --------------------------------------------- end-to-end on the demo corpus

@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    """The declared-profile lookup never escapes into the real home."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data-env"))


def test_demo_corpus_rework_run_counts_two_end_to_end(tmp_path):
    """The demo corpus's rework run (verify marker x3) counts 2 through
    the WIRE channel ALONE: the run's canonical events + the declared
    graph's rollback rows — and the wire's tasks projection (the
    EXISTING channel the frontend rides) agrees. No new wire field."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    s = Store(out["store"])
    try:
        run_id = "demo-42-r06"            # TEMPLATES[5] == _tpl_rework
        # v0.0.12 Task 4: the declared graph face rides the run's OWN
        # binding — bind this run to the demo declaration (the read-plane
        # precondition; the generator's binding is Task 6) so the wire
        # channel below resolves.
        s.record_profile_binding(run_id, demo.DEMO_PROFILE_ID)
        d = run_detail(s, run_id)
        # wire channel 1: the declared graph carries the rollback edge
        edges = d["steps"]["graph"]["edges"]
        rb = [e for e in edges if e["kind"] == "rollback"]
        assert len(rb) == 1 and rb[0]["from"] == "verify"
        # wire channel 2: the tasks projection mints ONE marker task per
        # verify marker (3 distinct tasks — re-runs never merge, the
        # marker:<event_id> identity law)
        markers = [t for t in d["tasks"]["items"]
                   if t["source_kind"] == "stage_marker"
                   and t["title"] == "verify"]
        assert len(markers) == 3
        assert len({t["task_id"] for t in markers}) == 3
        # the count over the run's canonical events == the law (2) ==
        # the wire channel's own arithmetic (markers - 1).
        events = s.canonical_by_run(run_id, limit=500)
        assert T.count_reworks(events, edges) == 2
        assert T.count_reworks(events, edges) == len(markers) - 1
    finally:
        s.close()
