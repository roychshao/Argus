"""Tests for the query-time observation matcher (observation-face Task 4).

``argus/backend/observation.py`` is PURE: no I/O, no Store, no HTTP — the
caller feeds the three row families and the run's events; the matcher turns
them into the phases face (Task 5's query assembly consumes it later).

Signed interface (Task 4 brief, verbatim):

``derive_phases(node_ids, artifact_rows, decl_rows, tool_events)
    -> list[dict] | None``

- ``None`` when NO artifact row carries a non-empty ``path`` — the absence
  law: ``steps.phases`` stays ABSENT, never an all-unobserved carrier
  (Review Focus 4).  Pre-flight ruling R1: ``path=""`` is door-legal, so
  empty AND non-string paths are IGNORED by the derivation.
- else one phase per declared node IN DECLARATION ORDER:
  ``{"phase": node_id, "status": "observed"|"unobserved",
  "span": {"start": ts, "end": ts} | None,
  "instances": [{"event_id", "seq", "ts", "worker_id"?, "path"}]}``
- instance = a decl row whose path EXACTLY equals the declared artifact
  row's path for that node, joined to its tool_call event for seq/ts/
  worker_id (verbatim equality — ``Plan.MD`` vs ``plan.md`` never matches,
  Review Focus 3 costume pin); rows without ``node`` light nothing (run-
  level artifacts stay out of per-node observation); a decl row whose
  event is NOT in tool_events (orphan) is ignored; instances carry seq
  order (decl rows arrive with NO ORDER BY — input order never matters);
  span = min/max instance ts (null when no ts — no invented clocks);
  status ``observed`` iff >= 1 instance (``unobserved`` is a display
  state, never a failure claim).

Step 1 pins (per the brief):
- positive: node with a matching decl row -> observed + instance fields
  + span min/max;
- zero instances -> unobserved (never a failure claim);
- NO artifact rows with path -> None (Review Focus 4);
- costume: case/normalization near-miss (``Plan.MD`` declared vs
  ``plan.md`` observed) -> unobserved (Review Focus 3, verbatim equality);
- decl row for an event NOT in tool_events (orphan) -> ignored;
- multi-instance -> span covers all, instances carry seq order;
- R1 pin (dispatch): path="" / non-str paths are ignored — the None rule
  counts ONLY non-empty string paths;
- order pin (dispatch): decl_rows order never leaks — instances are
  seq-sorted regardless of input row order;
- run-level rows (no ``node``) light nothing;
- worker_id omission law: the key rides ONLY when the event's trace
  carries one (never fabricated);
- purity: stdlib-only imports, zero argus/backend Store imports (source
  scan; mirrors the artifacts_grammar purity pin).
"""
import re
import sys
from pathlib import Path

import pytest

from argus.backend.observation import derive_phases

REPO_ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- fixtures


def _row(rid, node=None, path=None, **extra):
    """A declared artifacts row (wf.artifacts shape, Task 1): the matcher
    reads ONLY ``node`` + ``path``; carries.ref plays NO role (R6)."""
    row = {"id": rid, "requiredness": "required",
           "carries": {"kind": "event", "ref": "report"}}
    if node is not None:
        row["node"] = node
    if path is not None:
        row["path"] = path
    row.update(extra)
    return row


def _decl(event_id, path, run_id="run-a"):
    """A stored artifact_decl row (Task 2 shape): {event_id, run_id,
    path} — rows arrive with NO ORDER BY."""
    return {"event_id": event_id, "run_id": run_id, "path": path}


def _event(event_id, seq, ts, worker_id=None, kind="tool_call"):
    """A canonical tool_call event (dict form as stored/read): the
    matcher reads event_id / seq / occurred_at / trace.worker_id only."""
    ev = {"event_id": event_id, "seq": seq, "kind": kind,
          "occurred_at": ts, "payload": {"name": "write_file"},
          "trace": {"run_id": "run-a"}}
    if worker_id is not None:
        ev["trace"]["worker_id"] = worker_id
    return ev


NODES = ["plan", "build"]


# ------------------------------------------------------- positive + fields


def test_matching_decl_row_lights_the_node_observed_with_fields_and_span():
    # The positive pin: node "plan" declares path "plan.md"; a decl row
    # for event e1 carries the SAME verbatim path; e1 is in tool_events.
    # -> observed, one instance with all signed fields, span = min/max ts.
    rows = (_row("a1", node="plan", path="plan.md"),)
    decls = (_decl("e1", "plan.md"), _decl("e2", "plan.md"))
    events = (_event("e1", 3, "2026-12-13T10:00:02+00:00", "w1"),
              _event("e2", 7, "2026-12-13T10:00:07+00:00"))
    out = derive_phases(NODES, rows, decls, events)
    assert out is not None
    assert len(out) == 2  # one phase per declared node, declaration order
    plan = out[0]
    assert plan["phase"] == "plan"
    assert plan["status"] == "observed"
    assert plan["span"] == {"start": "2026-12-13T10:00:02+00:00",
                            "end": "2026-12-13T10:00:07+00:00"}
    assert plan["instances"] == [
        {"event_id": "e1", "seq": 3, "ts": "2026-12-13T10:00:02+00:00",
         "worker_id": "w1", "path": "plan.md"},
        {"event_id": "e2", "seq": 7, "ts": "2026-12-13T10:00:07+00:00",
         "path": "plan.md"},
    ]
    # the second declared node has no rows -> unobserved, empty, no span
    build = out[1]
    assert build == {"phase": "build", "status": "unobserved",
                     "span": None, "instances": []}


def test_phase_declaration_order_is_the_rail_order():
    # "one phase per declared node IN DECLARATION ORDER" — the caller's
    # node_ids order is the rail order; reversed input -> reversed face.
    rows = (_row("a1", node="build", path="b.md"),)
    out = derive_phases(["build", "plan"], rows, (), ())
    assert [p["phase"] for p in out] == ["build", "plan"]


# ------------------------------------------------------------ unobserved


def test_zero_instances_is_unobserved_never_a_failure_claim():
    # A node whose declared path has NO decl row: status unobserved (a
    # display state — the absence law's word), instances [], span None.
    rows = (_row("a1", node="plan", path="plan.md"),)
    out = derive_phases(NODES, rows, (), ())
    assert out[0] == {"phase": "plan", "status": "unobserved",
                      "span": None, "instances": []}


# ------------------------------------------------------------- absence law


def test_no_artifact_row_with_path_returns_none():
    # Review Focus 4: the profile declares NO artifact rows with a path
    # -> the phases face is ABSENT (None), never an all-unobserved carrier.
    rows = (_row("a1", node="plan"),           # no path at all
            _row("a2", node="build", path=""),  # R1: "" is door-legal
            )
    assert derive_phases(NODES, rows, (), ()) is None
    # and the empty-rows case (nothing declared at all) is the same None
    assert derive_phases(NODES, (), (), ()) is None


def test_r1_empty_and_non_string_paths_are_ignored_by_the_derivation():
    # R1 pin (dispatch): path="" is door-legal; the derivation IGNORES
    # empty/non-string paths.  A row carrying only path="" or a non-str
    # path does NOT make the face present.
    assert derive_phases(
        NODES, (_row("a1", node="plan", path=""),), (), ()) is None
    assert derive_phases(
        NODES, (_row("a1", node="plan", path=None),), (), ()) is None
    assert derive_phases(
        NODES, (_row("a1", node="plan", path=7),), (), ()) is None
    # but ONE non-empty str path among door-legal empties -> face present
    out = derive_phases(
        NODES,
        (_row("a1", node="plan", path=""),
         _row("a2", node="plan", path="plan.md")),
        (_decl("e1", "plan.md"),),
        (_event("e1", 1, "2026-12-13T10:00:01+00:00"),))
    assert out is not None
    assert out[0]["status"] == "observed"


# ------------------------------------------------- costume: verbatim equality


def test_near_miss_case_does_not_match_verbatim_equality():
    # Review Focus 3 costume pin: declared "Plan.MD" vs observed
    # "plan.md" -> NO match (no normalization, no case folding, no
    # glob) -> unobserved.  The decl row still exists; it lights nothing.
    rows = (_row("a1", node="plan", path="Plan.MD"),)
    decls = (_decl("e1", "plan.md"),)
    events = (_event("e1", 1, "2026-12-13T10:00:01+00:00"),)
    out = derive_phases(NODES, rows, decls, events)
    assert out is not None  # a path-carrying row exists -> face present
    assert out[0]["status"] == "unobserved"
    assert out[0]["instances"] == []
    assert out[0]["span"] is None


# ------------------------------------------------------------------ orphan


def test_orphan_decl_row_event_not_in_tool_events_is_ignored():
    # A decl row whose event_id is NOT among tool_events (the event never
    # landed / was pruned) -> ignored: no instance, node stays unobserved.
    rows = (_row("a1", node="plan", path="plan.md"),)
    decls = (_decl("e-missing", "plan.md"),)
    events = (_event("e1", 1, "2026-12-13T10:00:01+00:00"),)
    out = derive_phases(NODES, rows, decls, events)
    assert out[0] == {"phase": "plan", "status": "unobserved",
                      "span": None, "instances": []}


# ------------------------------------------------- multi-instance + ordering


def test_multi_instance_span_covers_all_and_instances_carry_seq_order():
    # Three decl rows, fed in an order that is NOT seq order (decl rows
    # arrive with NO ORDER BY — Task 2): instances must come out seq-
    # sorted, and the span must cover min..max across ALL of them.
    rows = (_row("a1", node="plan", path="plan.md"),)
    decls = (_decl("e9", "plan.md"), _decl("e2", "plan.md"),
             _decl("e5", "plan.md"))
    events = (_event("e9", 9, "2026-12-13T10:00:09+00:00", "w9"),
              _event("e2", 2, "2026-12-13T10:00:02+00:00"),
              _event("e5", 5, "2026-12-13T10:00:05+00:00", "w5"))
    out = derive_phases(NODES, rows, decls, events)
    plan = out[0]
    assert plan["status"] == "observed"
    assert [i["seq"] for i in plan["instances"]] == [2, 5, 9]
    assert [i["event_id"] for i in plan["instances"]] == ["e2", "e5", "e9"]
    assert plan["span"] == {"start": "2026-12-13T10:00:02+00:00",
                            "end": "2026-12-13T10:00:09+00:00"}


def test_decl_row_order_never_leaks_into_the_face():
    # The order pin (dispatch): the SAME inputs with decl_rows shuffled
    # must produce the IDENTICAL face — seq order is the only order.
    rows = (_row("a1", node="plan", path="plan.md"),)
    events = (_event("e9", 9, "2026-12-13T10:00:09+00:00"),
              _event("e2", 2, "2026-12-13T10:00:02+00:00"),
              _event("e5", 5, "2026-12-13T10:00:05+00:00"))
    base = derive_phases(NODES, rows,
                         (_decl("e9", "plan.md"), _decl("e2", "plan.md"),
                          _decl("e5", "plan.md")), events)
    shuffled = derive_phases(NODES, rows,
                             (_decl("e5", "plan.md"), _decl("e9", "plan.md"),
                              _decl("e2", "plan.md")), events)
    assert base == shuffled


# --------------------------------------------- run-level rows light nothing


def test_run_level_rows_without_node_light_nothing():
    # "rows without `node` light nothing — run-level artifacts stay out
    # of per-node observation": a path-carrying run-level row makes the
    # face PRESENT (it carries a path) but contributes NO instances to
    # any node; the node's own decl row still lights it.
    rows = (_row("a1", path="plan.md"),                    # run-level
            _row("a2", node="plan", path="plan.md"))
    decls = (_decl("e1", "plan.md"),)
    events = (_event("e1", 1, "2026-12-13T10:00:01+00:00"),)
    out = derive_phases(NODES, rows, decls, events)
    assert out[0]["status"] == "observed"
    assert len(out[0]["instances"]) == 1  # the run-level row added none


def test_run_level_path_row_alone_keeps_face_present_but_all_unobserved():
    # The face is present (a path-carrying row exists) yet every node is
    # unobserved — the run-level row lights nothing.
    rows = (_row("a1", path="plan.md"),)
    out = derive_phases(NODES, rows, (_decl("e1", "plan.md"),),
                        (_event("e1", 1, "2026-12-13T10:00:01+00:00"),))
    assert out is not None
    assert all(p["status"] == "unobserved" for p in out)
    assert all(p["instances"] == [] for p in out)


# ------------------------------------------------------- worker_id absence


def test_worker_id_key_rides_only_when_the_trace_carries_one():
    # events e1 (no worker_id) + e2 (w2): the instance for e1 must NOT
    # carry a worker_id key (never fabricated); e2's must.
    rows = (_row("a1", node="plan", path="plan.md"),)
    decls = (_decl("e1", "plan.md"), _decl("e2", "plan.md"))
    events = (_event("e1", 1, "2026-12-13T10:00:01+00:00"),
              _event("e2", 2, "2026-12-13T10:00:02+00:00", "w2"))
    out = derive_phases(NODES, rows, decls, events)
    insts = out[0]["instances"]
    assert "worker_id" not in insts[0]
    assert insts[1]["worker_id"] == "w2"


# ------------------------------------------------------------------ purity


def test_module_is_pure_no_store_no_io():
    # The brief's law: PURE — no I/O, no Store, no HTTP; the caller feeds
    # rows/events.  Source scan: stdlib-only imports, zero argus imports
    # (mirrors the artifacts_grammar purity pin).
    src = (REPO_ROOT / "argus" / "backend" / "observation.py").read_text(
        encoding="utf-8")
    mods = {m.group(1) for m in re.finditer(
        r"^\s*(?:import|from)\s+([A-Za-z_][A-Za-z0-9_]*)",
        src, re.MULTILINE)}
    bad = sorted(mods - set(sys.stdlib_module_names))
    assert not bad, f"non-stdlib imports in observation: {bad}"
    assert not any(m == "argus" or m.startswith("argus.") for m in mods)
    for banned in ("Store", "sqlite", "http", "requests", "open("):
        assert banned not in src, f"impure token {banned!r} in observation"
