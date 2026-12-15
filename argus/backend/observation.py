"""argus/backend/observation.py — the query-time phases matcher
(observation-face Task 4).

PURE module: no I/O, no persistence, no network — the caller (Task 5's
query assembly) feeds the three row families and the run's events; this
module turns DECLARED artifacts x STORED declarations x OBSERVED events
into the ``steps.phases`` face.  Zero imports (nothing beyond the
language is needed), zero argus imports — the purity pin in
tests/test_observation_derivation.py scans the source.

The signed laws (Task 4 brief):

* ABSENCE LAW (Review Focus 4 + pre-flight ruling R1): ``None`` when NO
  artifact row carries a non-empty ``path`` — the face stays ABSENT on
  the wire, never an all-unobserved carrier.  ``path=""`` is door-legal
  (R1: the non-empty law is prose-only) and a non-string path is not a
  binding at all: the derivation IGNORES both when counting.
* One phase per declared node IN DECLARATION ORDER (the caller's
  ``node_ids``): ``{"phase", "status", "span", "instances"}``.
* VERBATIM EQUALITY (Review Focus 3): a declaration lights a node only
  when its path equals a declared path BYTE-FOR-BYTE — no
  normalization, no case folding, no glob, no prose matching.
  ``Plan.MD`` declared vs ``plan.md`` observed never matches.
* instance = a stored declaration row whose path exactly equals a
  declared path FOR THAT NODE, joined to its tool_call event by
  ``event_id`` for seq/ts/worker_id.  Rows WITHOUT ``node`` are
  run-level: a path-carrying run-level row makes the face PRESENT (the
  absence law counts rows, not nodes) but lights NOTHING — run-level
  artifacts stay out of per-node observation.  A declaration row whose
  event is NOT among ``tool_events`` (orphan — the event never landed
  or was pruned) is IGNORED, never guessed.
* ORDER: declaration rows arrive with NO order guarantee (Task 2 — no
  ORDER BY at the storage edge), so input order NEVER leaks: instances
  carry seq order, ties broken by event_id then path (a total,
  deterministic order — the tasks.py sorting discipline).
* span = min/max of the instances' ts (the events' ``occurred_at``
  strings; one run's producer emits one uniform ISO format, so string
  order IS clock order here) — ``None`` when no instance carries a
  clock.  No invented clocks, ever.
* status: ``observed`` iff >= 1 instance; ``unobserved`` is a DISPLAY
  state (observed-absence — the vocabulary's word), never a failure
  claim.
"""

__all__ = ["derive_phases"]


def derive_phases(node_ids: list[str], artifact_rows: tuple,
                  decl_rows: tuple, tool_events: tuple) -> list[dict] | None:
    """One run's phases face from declared rows x stored declarations
    x the run's canonical events — pure, no I/O (module docstring holds
    the laws).  ``None`` when NO artifact row carries a non-empty
    ``path`` (absence law — no carrier); else one phase dict per
    declared node, in declaration order."""
    # -- absence law: None iff NO row carries a non-empty path.
    #    R1: path="" is door-legal -> ignored; non-str is not a binding.
    if not any(isinstance(r.get("path"), str) and r.get("path")
               for r in artifact_rows):
        return None

    # -- declared bindings per node: node_id -> {verbatim paths}.
    #    Rows WITHOUT `node` are run-level: they counted for the absence
    #    law above but light nothing here (the recorded law).
    declared: dict[str, set] = {}
    for row in artifact_rows:
        node = row.get("node")
        p = row.get("path")
        if node is None or not isinstance(p, str) or not p:
            continue
        declared.setdefault(node, set()).add(p)

    # -- the join key: canonical events by event_id.
    events_by_id = {ev["event_id"]: ev for ev in tool_events}

    phases: list[dict] = []
    for node_id in node_ids:
        paths = declared.get(node_id)
        instances = []
        if paths:
            for d in decl_rows:
                p = d.get("path")
                # verbatim equality — set membership IS byte equality
                if p not in paths:
                    continue
                ev = events_by_id.get(d.get("event_id"))
                if ev is None:
                    continue  # orphan: the event never landed — ignored
                # instance fields, signed order; None-valued keys are
                # omitted (iron law 2 — the source never said): worker_id
                # rides ONLY when the event's trace carries one; ts is
                # the event's occurred_at (None when the event carried no
                # clock — excluded from the span, never invented).
                inst = {"event_id": ev["event_id"], "seq": ev["seq"],
                        "ts": ev.get("occurred_at")}
                wid = (ev.get("trace") or {}).get("worker_id")
                if wid is not None:
                    inst["worker_id"] = wid
                inst["path"] = p
                instances.append(inst)
        # seq order — input row order never leaks (no ORDER BY upstream);
        # (seq, event_id, path) is a total order: deterministic even for
        # one event declaring two paths under one node.
        instances.sort(key=lambda i: (i["seq"], i["event_id"], i["path"]))
        # span = min/max over the clocks that EXIST; no invented clocks.
        clocks = [i["ts"] for i in instances if i["ts"] is not None]
        span = ({"start": min(clocks), "end": max(clocks)}
                if clocks else None)
        phases.append({
            "phase": node_id,
            "status": "observed" if instances else "unobserved",
            "span": span,
            "instances": instances,
        })
    return phases
