"""Tests for the done_when evaluator (check-evidence-progress Task 4).

The law (task brief, verbatim): a node is DONE iff EVERY ref in its
declared ``done_when`` is satisfied by the run's OWN evidence — every
``artifact:<id>`` has a stored declaration row (resolved through the
declared row's verbatim ``path`` binding, R6), every ``check:<id>``
has a gate marker (``stage_marker`` whose payload reads
``stage_kind == "gate"`` AND ``stage_name == <check id>`` — the
collector's Task-3 emission). EMPTY/absent ``done_when`` is NOT done
(nothing declared -> nothing satisfied — never fabricate). The
overlay sets the phase status to ``"done"``; nodes not done keep
observed/unobserved. The projector + currentNodeId consume ``done``
unchanged — backend-only task, web/ untouched, frozen wire untouched
(the StepPhase enum already carries ``done``).

Unit half: ``mark_done`` is PURE (observation.py's purity pin rides —
stdlib-only, zero argus imports, no I/O).
Wire half: ``run_detail`` emits the done status through steps.phases
and the detail still validates against the frozen RunDetail contract.

Step 1 pins (per the brief):
- done_when=[artifact:a, check:b], a stored + b gated -> done;
- only a (no gate for b) -> NOT done;
- pure-artifact node (done_when=[artifact:a]) with a stored row -> done;
- empty/absent done_when -> NOT done;
plus the review-focus edges:
- Review Focus 2: half-satisfied BOTH directions -> not done;
- Review Focus 5: a plan_task marker naming the check id is NOT gate
  evidence (the kind pair is the whole signal);
- verbatim path equality: a case near-miss never satisfies the leg;
- a check-only node goes done with ZERO instances (the gate case —
  the feature's whole point);
- immutability: the input face is never mutated, a NEW list rides;
- None-in/None-out (the absence law rides above the overlay);
- malformed/unknown refs are unsatisfiable (closed vocabulary).
"""
import os
from pathlib import Path

import pytest

from argus.backend.observation import derive_phases, mark_done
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


# ------------------------------------------------------- unit fixtures


def _node(nid, done_when=None):
    """A declared nodes row (wf.nodes shape): done_when ABSENT when
    None — the absent-vs-empty distinction rides the test."""
    row = {"id": nid, "kind": "task"}
    if done_when is not None:
        row["done_when"] = done_when
    return row


def _artifact(aid, node=None, path=None):
    """A declared artifacts row (wf.artifacts shape): the path IS the
    binding (R6 controller ruling — carries.ref plays no role)."""
    row = {"id": aid, "requiredness": "required",
           "carries": {"kind": "event", "ref": "report"}}
    if node is not None:
        row["node"] = node
    if path is not None:
        row["path"] = path
    return row


def _decl(event_id, path, run_id="r1"):
    """A stored artifact_decl row (artifact_decls_for_run shape)."""
    return {"event_id": event_id, "run_id": run_id, "path": path}


def _event(event_id, seq, ts="2026-12-15T00:00:00+00:00"):
    """A canonical tool_call event (the declaration's attach point)."""
    return {"event_id": event_id, "seq": seq, "kind": "tool_call",
            "occurred_at": ts, "payload": {"name": "write_file"},
            "trace": {"run_id": "r1"}}


def _gate(check_id, seq=2):
    """A canonical stage_marker carrying GATE evidence — the collector's
    Task-3 emission shape {stage_name: <check id>, stage_kind: "gate"}."""
    return {"event_id": f"e-gate-{check_id}-{seq}", "seq": seq,
            "kind": "stage_marker",
            "occurred_at": "2026-12-15T00:00:01+00:00",
            "payload": {"stage_name": check_id, "stage_kind": "gate"},
            "trace": {"run_id": "r1"}}


def _marker(name, stage_kind="plan_task", seq=9):
    """A stage_marker of ANY other kind: name-equality alone is NOT
    evidence (Review Focus 5 — the kind pair is the whole signal)."""
    return {"event_id": f"e-marker-{name}-{seq}", "seq": seq,
            "kind": "stage_marker",
            "occurred_at": "2026-12-15T00:00:02+00:00",
            "payload": {"stage_name": name, "stage_kind": stage_kind},
            "trace": {"run_id": "r1"}}


def _face(node_ids, artifacts, decls, events):
    """A real phases face via derive_phases (the overlay rides a real
    face — the two functions pin together)."""
    out = derive_phases(list(node_ids), artifacts, decls, events)
    assert out is not None
    return out


# ------------------------------------------- the brief's four cases


def test_all_refs_satisfied_marks_the_node_done():
    # The brief's case 1: done_when=[artifact:a, check:b]; a has a
    # stored decl row (verbatim path) + b has a gate marker -> done.
    nodes = (_node("build", ["artifact:a", "check:b"]),)
    artifacts = (_artifact("a", node="build", path="a.txt"),)
    decls = (_decl("e1", "a.txt"),)
    events = (_event("e1", 1), _gate("b"))
    face = _face(("build",), artifacts, decls, events)
    assert face[0]["status"] == "observed"   # the base face lights it
    out = mark_done(face, nodes, artifacts, decls, events)
    assert out[0]["status"] == "done"
    # the overlay never touches the rest of the row.
    assert out[0]["phase"] == "build"
    assert [i["event_id"] for i in out[0]["instances"]] == ["e1"]
    assert out[0]["span"] is not None


def test_only_the_artifact_leg_satisfied_is_not_done():
    # The brief's case 2: same node, but NO gate marker for check:b ->
    # the node is NOT done (it keeps its observed status — the half
    # satisfaction never fabricates a completion).
    nodes = (_node("build", ["artifact:a", "check:b"]),)
    artifacts = (_artifact("a", node="build", path="a.txt"),)
    decls = (_decl("e1", "a.txt"),)
    events = (_event("e1", 1),)              # no gate anywhere
    out = mark_done(_face(("build",), artifacts, decls, events),
                    nodes, artifacts, decls, events)
    assert out[0]["status"] == "observed"
    assert out[0]["status"] != "done"


def test_pure_artifact_node_with_stored_row_is_done():
    # The brief's case 3 (Review Focus 3): a node whose done_when is
    # ONLY artifact refs goes done with NO check mechanism in play.
    nodes = (_node("build", ["artifact:a"]),)
    artifacts = (_artifact("a", node="build", path="a.txt"),)
    decls = (_decl("e1", "a.txt"),)
    events = (_event("e1", 1),)
    out = mark_done(_face(("build",), artifacts, decls, events),
                    nodes, artifacts, decls, events)
    assert out[0]["status"] == "done"


def test_empty_or_absent_done_when_is_never_done():
    # The brief's case 4: nothing declared -> nothing satisfied. Both
    # the empty list AND the absent key stay NOT done (iron law).
    nodes = (_node("a", []), _node("b"), _node("c", ()))
    artifacts = (_artifact("x", node="a", path="x.txt"),
                 _artifact("y", node="b", path="y.txt"))
    decls = (_decl("e1", "x.txt"), _decl("e2", "y.txt"))
    events = (_event("e1", 1), _event("e2", 2), _gate("g"))
    face = _face(("a", "b", "c"), artifacts, decls, events)
    out = mark_done(face, nodes, artifacts, decls, events)
    assert [p["status"] for p in out] == ["observed", "observed",
                                          "unobserved"]


# ------------------------------------------- review-focus edges


def test_half_satisfied_both_directions_is_not_done():
    # Review Focus 2: each leg alone never finishes the node —
    # artifact-without-check AND check-without-artifact both stay not
    # done (the AND is the whole law).
    nodes = (_node("n1", ["artifact:a", "check:c1"]),
             _node("n2", ["artifact:missing", "check:c2"]))
    artifacts = (_artifact("a", node="n1", path="a.txt"),)
    decls = (_decl("e1", "a.txt"),)
    events = (_event("e1", 1), _gate("c2"))   # c1 has NO marker
    out = mark_done(_face(("n1", "n2"), artifacts, decls, events),
                    nodes, artifacts, decls, events)
    assert out[0]["status"] != "done"         # check leg missing
    assert out[1]["status"] != "done"         # artifact leg missing


def test_plan_task_marker_never_counts_as_gate_evidence():
    # Review Focus 5: a stage_marker whose stage_kind is plan_task
    # (the EXISTING stage_marker consumers' word) naming the check id
    # is NOT check evidence — only the (gate, <id>) pair counts.
    nodes = (_node("verify", ["check:c1"]),)
    events = (_marker("c1", "plan_task"),)    # same name, wrong kind
    face = [{"phase": "verify", "status": "unobserved", "span": None,
             "instances": []}]
    out = mark_done(face, nodes, (), (), events)
    assert out[0]["status"] == "unobserved"
    # the gate pair for the SAME id does satisfy it.
    events2 = (_marker("c1", "plan_task"), _gate("c1"))
    out2 = mark_done(face, nodes, (), (), events2)
    assert out2[0]["status"] == "done"


def test_artifact_leg_is_verbatim_path_equality():
    # The VERBATIM EQUALITY law rides the artifact leg: declared
    # "A.txt" vs stored "a.txt" -> near-miss, NOT satisfied.
    nodes = (_node("build", ["artifact:a"]),)
    artifacts = (_artifact("a", node="build", path="A.txt"),)
    decls = (_decl("e1", "a.txt"),)
    events = (_event("e1", 1),)
    out = mark_done(_face(("build",), artifacts, decls, events),
                    nodes, artifacts, decls, events)
    assert out[0]["status"] != "done"


def test_check_only_node_goes_done_with_zero_instances():
    # The feature's whole point: a gate node (no artifact binding, no
    # instances) goes done on its gate marker alone — currentNodeId
    # then skips it (the backend-only contract).
    nodes = (_node("verify", ["check:c1"]),)
    face = [{"phase": "verify", "status": "unobserved", "span": None,
             "instances": []}]
    out = mark_done(face, nodes, (), (), (_gate("c1"),))
    assert out[0]["status"] == "done"
    assert out[0]["instances"] == []          # untouched
    assert out[0]["span"] is None             # untouched


def test_not_done_nodes_keep_their_statuses_and_input_is_untouched():
    # The overlay is surgical: done nodes flip; every other row passes
    # through byte-identical; the input face is NEVER mutated (a NEW
    # list rides out).
    nodes = (_node("d1", ["check:c1"]), _node("d2"), _node("d3", ["check:c9"]))
    face = [{"phase": "d1", "status": "unobserved", "span": None,
             "instances": []},
            {"phase": "d2", "status": "observed",
             "span": {"start": "t", "end": "t"},
             "instances": [{"event_id": "e1", "seq": 1, "ts": "t"}]},
            {"phase": "d3", "status": "unobserved", "span": None,
             "instances": []}]
    snapshot = [dict(p) for p in face]
    out = mark_done(face, nodes, (), (), (_gate("c1"),))
    assert [p["status"] for p in out] == ["done", "observed",
                                          "unobserved"]
    assert out is not face                    # a NEW list
    assert face == snapshot                   # input untouched
    assert out[1] is face[1]                  # untouched rows pass through


def test_none_in_none_out_the_absence_law_rides_above():
    # derive_phases returned None (no path-bound declared row) -> the
    # overlay never runs at the call site; defensively None-in/None-out.
    assert mark_done(None, (), (), (), ()) is None


def test_malformed_or_unknown_refs_are_unsatisfiable():
    # The done_when vocabulary is closed (artifact/check): an unknown
    # kind, a bare lexeme, an empty id, an unknown id, or a non-str
    # ref -> NOT done. Never guessed, never fabricated.
    bad = (_node("x1", ["node:other"]), _node("x2", ["artifact:"]),
           _node("x3", ["check:"]), _node("x4", ["artifact:zz"]),
           _node("x5", [None]), _node("x6", "artifact:a"))
    artifacts = (_artifact("a", node="x4", path="a.txt"),)
    decls = (_decl("e1", "a.txt"),)
    events = (_event("e1", 1), _gate("c1"))
    face = _face(("x1", "x2", "x3", "x4", "x5", "x6"), artifacts,
                 decls, events)
    out = mark_done(face, bad, artifacts, decls, events)
    assert all(p["status"] != "done" for p in out)
    # a well-formed artifact ref whose declared row binds NO path is
    # unsatisfiable too (R1: ""/absent path is not a binding).  A
    # hand-built face: the absence law would keep derive_phases at
    # None here (no path-bound row exists at all).
    nodes = (_node("y1", ["artifact:p"]),)
    artifacts2 = (_artifact("p", node="y1"),)          # no path key
    face2 = [{"phase": "y1", "status": "unobserved", "span": None,
              "instances": []}]
    out2 = mark_done(face2, nodes, artifacts2, (), ())
    assert out2[0]["status"] != "done"


# ------------------------------------------- wire half: run_detail


def _ev(run, seq, kind="message", payload=None, ts=None, worker_id=None):
    """A valid canonical wire event (the ONE door's input shape)."""
    eid = new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    trace = {"run_id": run}
    if worker_id is not None:
        trace["worker_id"] = worker_id
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-12-13T00:00:00+00:00",
        "source": {"runtime": "t4-dw", "native_id": f"n-{eid[:8]}",
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind,
        "payload": payload,
    }


def _ingest(store, events):
    status, body = ingest_events(store, {"events": events,
                                         "origin": "live"})
    assert status == 200, body
    return body


def _declare(text, name):
    """Store one profile TOML under $ARGUS_DATA/profiles."""
    d = Path(os.environ["ARGUS_DATA"]) / "profiles"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


#: A declaration WITH a done_when node + a checks row — the evaluator's
#: input at the wire level. design has NO done_when (never done);
#: build's done_when = [artifact:ledger, check:green].
DW_PROBE = """
[meta]
version = 2
id = "dw-prof"
stability = "stable"
display_name = "DW"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"

[[workflow.nodes]]
id = "build"
label = "Build"
done_when = ["artifact:ledger", "check:green"]

[[workflow.edges]]
from = "design"
to = "build"
kind = "sequential"

[[workflow.checks]]
id = "green"
statement = "the suite is green"

[[workflow.artifacts]]
id = "ledger"
node = "build"
path = "ledger.md"
requiredness = "optional"

[workflow.artifacts.carries]
kind = "event"
ref = "report"
"""


def _dw_run(store, run_id, *, gate=True):
    """A bound run carrying the tool_call (decl attach point) and
    (optionally) the gate marker for check green. Returns the
    tool_call event so the caller can attach decl rows to ITS id."""
    events = [
        _ev(run_id, 0, "run_started", {"title": f"{run_id} dw"}),
        _ev(run_id, 1, "tool_call",
            {"name": "write_file", "args_excerpt": "ledger.md"},
            ts="2026-12-13T00:00:02+00:00"),
    ]
    if gate:
        events.append(_ev(run_id, 2, "stage_marker",
                          {"stage_name": "green", "stage_kind": "gate"},
                          ts="2026-12-13T00:00:03+00:00"))
    events.append(_ev(run_id, 3, "run_status", {"status": "done"},
                      ts="2026-12-13T00:00:05+00:00"))
    _ingest(store, events)
    _ingest(store, [_ev(run_id, 7, "profile_bound",
                        {"profile_id": "dw-prof"},
                        ts="2026-12-13T00:00:07+00:00")])
    return events[1]


def test_run_detail_emits_done_when_every_ref_is_satisfied(store):
    # The wire pin: stored decl row (ledger -> ledger.md, attached to
    # the run's OWN tool_call event) + the gate marker (green) ->
    # build's phase status is "done"; design (no done_when) stays
    # unobserved — the overlay never fabricates.
    _declare(DW_PROBE, "dw.toml")
    ev = _dw_run(store, "r-dw")
    store.add_artifact_decl(ev["event_id"], "r-dw", "ledger.md")
    d = run_detail(store, "r-dw")
    phases = d["steps"]["phases"]
    by_phase = {p["phase"]: p for p in phases}
    assert by_phase["build"]["status"] == "done"
    assert by_phase["design"]["status"] == "unobserved"


def test_run_detail_not_done_when_a_leg_is_missing(store):
    # Review Focus 2 at the wire level: the decl row lands but the run
    # carries NO gate marker -> build is NOT done.
    _declare(DW_PROBE, "dw.toml")
    ev = _dw_run(store, "r-nd", gate=False)
    store.add_artifact_decl(ev["event_id"], "r-nd", "ledger.md")
    d = run_detail(store, "r-nd")
    by_phase = {p["phase"]: p for p in d["steps"]["phases"]}
    assert by_phase["build"]["status"] == "observed"
    assert by_phase["build"]["status"] != "done"


def test_done_phases_still_validate_against_the_contract(store):
    # The frozen wire: a done-carrying run_detail validates against
    # the UNTOUCHED RunDetail schema (the StepPhase enum already
    # carries "done" — no openapi change, per the task constraint).
    import jsonschema
    import yaml
    contract = (Path(__file__).resolve().parents[1]
                / "contracts" / "argus.openapi.yaml")
    doc = yaml.safe_load(contract.read_text(encoding="utf-8"))
    _declare(DW_PROBE, "dw.toml")
    ev = _dw_run(store, "r-cv")
    store.add_artifact_decl(ev["event_id"], "r-cv", "ledger.md")
    d = run_detail(store, "r-cv")
    assert {p["phase"]: p["status"]
            for p in d["steps"]["phases"]}["build"] == "done"
    schema = {"$ref": "#/components/schemas/RunDetail",
              "components": doc["components"]}
    jsonschema.Draft202012Validator(schema).validate(d)
