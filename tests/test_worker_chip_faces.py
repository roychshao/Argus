"""The live worker-chip faces (2026-12-17 live-test fix).

THE GAP (found by the 12/17 live test): the subagent bridge chip on a
workflow node needs the fact "worker W STATED phase P". The only live
carrier the collector emits is a stage_marker (stage_kind "gate") with
trace.worker_id — a worker's `argus mark-phase` convention command. The
chip face used to read ONLY the tasks projection (plan_task markers),
which live Hermes runs never produce (the demo corpus synthesizes them)
— so in a live run NO node ever carried a chip and the worker's inner
workflow DAG was unreachable in the UI, even though the binding fact
(worker_profile_bind + inner_meta) landed perfectly.

THE FIX (additive, fact-gated, query-time pure):
  * ``phase_workers`` on run_detail — the phase<->worker facts derived
    from worker-stated stage_markers: the marker's stage_name resolves
    to a declared node either as the node id DIRECTLY, or as a check id
    some node's done_when references (check:<id>) — the SAME resolution
    the done overlay uses. No fact -> the key stays ABSENT (the absence
    law). The frontend consumes it for the chip (tasks face = fallback).
  * ``inner_phases`` on each worker entry — the worker's OWN inner-face
    observation: the inner declaration x the WORKER's events x the
    WORKER's decls, through the SAME derive_phases+mark_done engine
    (observed via the worker's artifact instances, done via the
    worker's gate markers). Absent when the inner profile declares no
    artifact path (the absence law rides) or the worker is unbound.

Laws held: the client emits NO new signal (the mark-phase convention
command IS the client's sanctioned emission — this only reads it);
nothing derived is stored; absence is never 0/empty; no wire kind
changes (the frozen Event Protocol is untouched).
"""
import os
from pathlib import Path

import pytest

from argus.backend.observation import worker_phase_facts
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

def _node(nid, done_when=None):
    row = {"id": nid, "kind": "task"}
    if done_when is not None:
        row["done_when"] = done_when
    return row


def _ev(run, seq, kind="message", payload=None, ts=None, worker_id=None):
    eid = new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    trace = {"run_id": run}
    if worker_id is not None:
        trace["worker_id"] = worker_id
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-12-13T00:00:00+00:00",
        "source": {"runtime": "chip-test", "native_id": f"n-{eid[:8]}",
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind,
        "payload": payload,
    }


def _gate(run, seq, name, worker_id=None, ts=None):
    return _ev(run, seq, "stage_marker",
               {"stage_name": name, "stage_kind": "gate"},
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

NODES = [
    _node("design"),
    _node("delegate", done_when=["check:worker-done"]),
    _node("verify", done_when=["check:all-green"]),
]


def test_worker_stated_check_resolves_to_the_done_when_node():
    """The live carrier: a worker's gate marker naming a check some
    node's done_when references -> the fact lands on THAT node."""
    evs = [_gate("r1", 1, "worker-done", worker_id="w1")]
    assert worker_phase_facts(evs, NODES) == [
        {"phase": "delegate", "worker_id": "w1"}]


def test_worker_stated_node_id_directly_is_a_fact():
    """A marker naming a node id directly (the import/demo carrier)
    resolves by direct id equality."""
    evs = [_gate("r1", 1, "verify", worker_id="w1")]
    assert worker_phase_facts(evs, NODES) == [
        {"phase": "verify", "worker_id": "w1"}]


def test_main_stream_markers_are_not_worker_facts():
    """Root events carry no worker_id — a main statement is not a
    worker fact (the explicit-run-lifecycle collector law)."""
    evs = [_gate("r1", 1, "worker-done"), _gate("r1", 2, "all-green")]
    assert worker_phase_facts(evs, NODES) is None


def test_unresolvable_names_yield_no_facts():
    """A marker naming neither a node id nor a referenced check id
    states nothing joinable — absence, never a guess."""
    evs = [_gate("r1", 1, "mystery-check", worker_id="w1")]
    assert worker_phase_facts(evs, NODES) is None


def test_plan_task_markers_with_worker_id_are_facts_too():
    """The demo/import carrier (plan_task marker, worker stream) rides
    the same face — counting stage_markers is carrier-agnostic."""
    ev = _ev("r1", 1, "stage_marker",
              {"stage_name": "design", "stage_kind": "plan_task"},
              worker_id="w1")
    assert worker_phase_facts([ev], NODES) == [
        {"phase": "design", "worker_id": "w1"}]


def test_dedupe_and_first_stated_order():
    """The same (phase, worker) stated twice rides ONE fact; facts
    keep first-stated (seq) order — deterministic, no set order."""
    evs = [
        _gate("r1", 3, "all-green", worker_id="w2"),
        _gate("r1", 1, "worker-done", worker_id="w1"),
        _gate("r1", 4, "worker-done", worker_id="w1"),
    ]
    assert worker_phase_facts(evs, NODES) == [
        {"phase": "delegate", "worker_id": "w1"},
        {"phase": "verify", "worker_id": "w2"}]


def test_empty_or_no_events_is_none():
    assert worker_phase_facts([], NODES) is None
    assert worker_phase_facts(None, NODES) is None


# ------------------------------------------- wire: phase_workers face

CHIP_MAIN = """
[meta]
version = 2
id = "chip-prof"
stability = "stable"
display_name = "Chip"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"

[[workflow.nodes]]
id = "delegate"
label = "Delegate"
done_when = ["check:worker-done"]

[[workflow.nodes]]
id = "verify"
label = "Verify"
done_when = ["check:all-green"]

[[workflow.edges]]
from = "design"
to = "delegate"
kind = "sequential"

[[workflow.edges]]
from = "delegate"
to = "verify"
kind = "sequential"

[[workflow.checks]]
id = "worker-done"
statement = "the delegated work is complete"

[[workflow.checks]]
id = "all-green"
statement = "the full suite passes"
"""


def _chip_run(store, run_id, *, worker_marker=True):
    events = [
        _ev(run_id, 0, "run_started", {"title": f"{run_id} chip"}),
        _ev(run_id, 1, "tool_call",
            {"name": "write_file", "args_excerpt": "notes.md"},
            ts="2026-12-13T00:00:01+00:00"),
        _gate(run_id, 2, "worker-done",
              worker_id="w1" if worker_marker else None,
              ts="2026-12-13T00:00:02+00:00"),
        _gate(run_id, 3, "all-green", ts="2026-12-13T00:00:03+00:00"),
        _ev(run_id, 4, "run_status", {"status": "done"},
            ts="2026-12-13T00:00:04+00:00"),
    ]
    _ingest(store, events)
    _ingest(store, [_ev(run_id, 7, "profile_bound",
                        {"profile_id": "chip-prof"},
                        ts="2026-12-13T00:00:07+00:00")])


def test_run_detail_carries_phase_workers_for_worker_statements(store):
    _declare(CHIP_MAIN, "chip.toml")
    _chip_run(store, "r-chip", worker_marker=True)
    d = run_detail(store, "r-chip")
    assert d.get("phase_workers") == [
        {"phase": "delegate", "worker_id": "w1"}]


def test_run_detail_phase_workers_absent_when_no_worker_stated(store):
    """The absence law: a main-only statement stream carries NO face —
    the key stays ABSENT, never an empty list."""
    _declare(CHIP_MAIN, "chip.toml")
    _chip_run(store, "r-nochip", worker_marker=False)
    d = run_detail(store, "r-nochip")
    assert "phase_workers" not in d


# ------------------------------------------- wire: inner_phases face

CHIP_INNER = """
[meta]
version = 2
id = "chip-inner"
stability = "stable"
display_name = "Chip inner"

[workflow]
version = 2

[[workflow.nodes]]
id = "w-design"
label = "W design"
done_when = ["check:w-done"]

[[workflow.nodes]]
id = "w-implement"
label = "W implement"
done_when = ["check:w-green"]

[[workflow.edges]]
from = "w-design"
to = "w-implement"
kind = "sequential"

[[workflow.checks]]
id = "w-done"
statement = "the inner design is recorded"

[[workflow.checks]]
id = "w-green"
statement = "the inner suite is green"

[[workflow.artifacts]]
id = "wdoc"
node = "w-design"
path = "wdoc.md"
requiredness = "required"

[workflow.artifacts.carries]
kind = "event"
ref = "wdoc"

[[workflow.artifacts]]
id = "wimpl"
node = "w-implement"
path = "impl.py"
requiredness = "required"

[workflow.artifacts.carries]
kind = "event"
ref = "wimpl"
"""

CHIP_INNER_NOART = CHIP_INNER.replace(
    '[[workflow.artifacts]]\nid = "wdoc"\nnode = "w-design"\npath = "wdoc.md"\nrequiredness = "required"\n\n[workflow.artifacts.carries]\nkind = "event"\nref = "wdoc"\n\n',
    "").replace(
    '[[workflow.artifacts]]\nid = "wimpl"\nnode = "w-implement"\npath = "impl.py"\nrequiredness = "required"\n\n[workflow.artifacts.carries]\nkind = "event"\nref = "wimpl"\n',
    "")


def _inner_run(store, run_id, *, bind=True, inner_toml=CHIP_INNER,
               name="inner.toml"):
    """A run whose worker W bound an inner profile and walked its own
    stream (two writes + two gate markers). Returns the worker's first
    write event so the caller can attach decl rows to its id."""
    _declare(CHIP_MAIN, "chip-i.toml")
    _declare(inner_toml, name)
    wdoc = _ev(run_id, 1, "tool_call",
               {"name": "write_file", "args_excerpt": "wdoc.md"},
               ts="2026-12-13T00:00:01+00:00", worker_id="w1")
    wimpl = _ev(run_id, 2, "tool_call",
                {"name": "write_file", "args_excerpt": "impl.py"},
                ts="2026-12-13T00:00:02+00:00", worker_id="w1")
    events = [
        _ev(run_id, 0, "run_started", {"title": f"{run_id} inner"}),
        wdoc, wimpl,
        _gate(run_id, 3, "w-done", worker_id="w1",
              ts="2026-12-13T00:00:03+00:00"),
        _gate(run_id, 4, "w-green", worker_id="w1",
              ts="2026-12-13T00:00:04+00:00"),
        _ev(run_id, 5, "run_status", {"status": "done"},
            ts="2026-12-13T00:00:05+00:00"),
    ]
    _ingest(store, events)
    _ingest(store, [_ev(run_id, 7, "profile_bound",
                        {"profile_id": "chip-prof"},
                        ts="2026-12-13T00:00:07+00:00")])
    if bind:
        _ingest(store, [_ev(run_id, 8, "profile_bound",
                            {"profile_id": "chip-inner"},
                            ts="2026-12-13T00:00:08+00:00",
                            worker_id="w1")])
    store.add_artifact_decl(wdoc["event_id"], run_id, "wdoc.md")
    store.add_artifact_decl(wimpl["event_id"], run_id, "impl.py")
    return wdoc


def _worker_entry(store, run_id):
    d = run_detail(store, run_id)
    for s in d.get("stages") or []:
        w = s.get("worker") or {}
        if w.get("session_id") == "w1":
            return w
    return None


def test_bound_worker_carries_inner_phases_observed_and_done(store):
    """The worker's OWN face through the SAME engine: both inner nodes
    observed (the worker's decl rows, verbatim paths) AND done (the
    worker's gate markers satisfy every done_when ref)."""
    _inner_run(store, "r-inner")
    w = _worker_entry(store, "r-inner")
    assert w is not None and w.get("profile_id") == "chip-inner"
    phases = w.get("inner_phases")
    assert phases is not None
    by_phase = {p["phase"]: p for p in phases}
    assert by_phase["w-design"]["status"] == "done"
    assert by_phase["w-implement"]["status"] == "done"


def test_unbound_worker_carries_no_inner_phases(store):
    """The absence law at the worker face: no binding -> no inner
    face, no inner phases — never a stand-in."""
    _inner_run(store, "r-unbound", bind=False)
    w = _worker_entry(store, "r-unbound")
    assert w is not None
    assert w.get("profile_id") is None
    assert "inner_phases" not in w


def test_inner_phases_absent_when_inner_declares_no_artifact_path(store):
    """derive_phases' absence law rides the inner face: no artifact
    row carries a path -> the key stays ABSENT (never an all-dark
    carrier)."""
    _inner_run(store, "r-noart", inner_toml=CHIP_INNER_NOART,
                name="inner-noart.toml")
    w = _worker_entry(store, "r-noart")
    assert w is not None and w.get("profile_id") == "chip-inner"
    assert "inner_phases" not in w
