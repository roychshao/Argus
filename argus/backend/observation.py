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

__all__ = ["derive_phases", "mark_done", "worker_phase_facts"]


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


def mark_done(phases: list[dict] | None, node_rows: tuple,
              artifact_rows: tuple, decl_rows: tuple,
              tool_events: tuple) -> list[dict] | None:
    """The done_when overlay: a node is DONE when EVERY ref in its
    declared ``done_when`` is satisfied by the run's OWN evidence —
    pure, no I/O (the module's purity laws ride verbatim; the caller
    feeds the declared rows, the stored rows and the run's events).

    Ref resolution — the closed vocabulary (artifact/check, the door
    validated every ref at import; this face never re-litigates):

    * ``artifact:<id>`` — the declared artifacts row carrying that id
      binds a NON-EMPTY string ``path`` AND a stored declaration row
      carries the SAME path BYTE-FOR-BYTE (verbatim equality — R6:
      path IS the binding, carries.ref plays no role). A row binding
      no such path (absent/""/non-str — R1: "" is door-legal but NOT
      a binding) leaves the ref UNSATISFIED: never guessed, never
      fabricated. The id resolves BY ID — the row's ``node`` field is
      derive_phases' instance-lighting join, not this resolution key.
    * ``check:<id>`` — the run's canonical events carry a
      ``stage_marker`` whose payload reads ``stage_kind == "gate"``
      AND ``stage_name == <id>`` (the collector's gate evidence,
      check-evidence-progress Task 3). The kind pair is the whole
      signal: a plan_task marker naming the same id NEVER counts.
    * any other/malformed ref (unknown kind, bare lexeme, empty id,
      non-str) -> UNSATISFIED. The vocabulary is closed; guessing is
      fabrication.

    EMPTY/absent ``done_when`` -> the node is NOT done: nothing
    declared, nothing satisfied (the iron law — a node with no
    done_when carrier is never fabricated done). ``None`` in,
    ``None`` out — the absence law rides above this overlay (no
    carrier -> no face -> nothing to overlay).

    The overlay NEVER demotes and never touches phase/span/instances:
    a node keeps observed/unobserved unless EVERY ref is satisfied.
    A NEW list rides out (rows that stay pass through by identity);
    the input face is never mutated."""
    if phases is None:
        return None

    # -- evidence set 1: the stored declaration paths (verbatim
    #    strings — a stored row IS the fact; an orphan event never
    #    un-declares it, the orphan law belongs to the instance join
    #    in derive_phases, not to this evidence check).
    stored_paths = {row.get("path") for row in decl_rows
                    if isinstance(row.get("path"), str)}

    # -- evidence set 2: the gate-marker check ids (stage_kind "gate"
    #    + a non-empty stage_name; anything else is not evidence).
    gate_ids: set[str] = set()
    for ev in tool_events:
        if not isinstance(ev, dict) or ev.get("kind") != "stage_marker":
            continue
        payload = ev.get("payload")
        if not isinstance(payload, dict):
            continue
        if payload.get("stage_kind") != "gate":
            continue
        name = payload.get("stage_name")
        if isinstance(name, str) and name:
            gate_ids.add(name)

    # -- the declared artifact bindings: id -> non-empty string path
    #    (R1/R6: "" and non-str paths bind nothing, so their ids stay
    #    OUT of this map — an unsatisfiable ref, never a fabricated
    #    one).
    art_paths: dict[str, str] = {}
    for row in artifact_rows:
        rid = row.get("id")
        p = row.get("path")
        if (isinstance(rid, str) and rid
                and isinstance(p, str) and p):
            art_paths[rid] = p

    # -- per declared node: is EVERY done_when ref satisfied?
    done_ids: set[str] = set()
    for row in node_rows:
        nid = row.get("id")
        if not (isinstance(nid, str) and nid):
            continue
        refs = row.get("done_when")
        if not isinstance(refs, (list, tuple)) or not refs:
            continue                      # empty/absent -> never done
        satisfied = True
        for ref in refs:
            if not isinstance(ref, str):
                satisfied = False
                break
            kind, _, rid = ref.partition(":")
            if kind == "artifact":
                p = art_paths.get(rid)
                if p is None or p not in stored_paths:
                    satisfied = False
                    break
            elif kind == "check":
                if rid not in gate_ids:
                    satisfied = False
                    break
            else:
                satisfied = False         # closed vocabulary — never guess
                break
        if satisfied:
            done_ids.add(nid)

    # -- the overlay: a NEW list; satisfied nodes ride status "done"
    #    (the StepPhase vocabulary's word — the frozen wire is
    #    untouched), every other row passes through by identity.
    return [{**p, "status": "done"} if p.get("phase") in done_ids
            else p for p in phases]


def worker_phase_facts(events, node_rows) -> list[dict] | None:
    """The phase<->worker facts — the LIVE chip carrier (2026-12-17
    live-test fix).

    A worker (subagent) STATED a phase when a ``stage_marker`` event
    carries ``trace.worker_id`` AND a ``stage_name`` that resolves to a
    declared node. Resolution — the SAME name equality the done overlay
    uses, in both carriers:

    * the name IS the node id (the import/demo carrier: a plan_task
      marker naming the phase directly);
    * the name is a check id some node's ``done_when`` references
      (``check:<id>`` — the live collector's carrier: a worker's
      ``argus mark-phase`` convention command mints a gate marker).

    Pure: no I/O, no store access (the module's purity laws ride —
    stdlib-only, zero argus imports). A main-stream marker (no
    ``worker_id``) states nothing about a worker (root events carry
    none — the explicit-run-lifecycle collector law). A name that
    resolves to nothing is NOT a fact (never guessed).

    Returns ``None`` when NO worker-stated marker resolves — the
    absence law: the caller keeps the wire key ABSENT, never an empty
    carrier. Else the DISTINCT ``{"phase", "worker_id"}`` facts in
    first-stated order (seq, then event_id — a total, deterministic
    order; the tasks.py sorting discipline).
    """
    if not events:
        return None
    node_ids: set[str] = set()
    check_to_nodes: dict[str, list[str]] = {}
    for row in node_rows or ():
        if not isinstance(row, dict):
            continue
        nid = row.get("id")
        if not (isinstance(nid, str) and nid):
            continue
        node_ids.add(nid)
        refs = row.get("done_when")
        if isinstance(refs, (list, tuple)):
            for ref in refs:
                if not isinstance(ref, str):
                    continue
                kind, _, rid = ref.partition(":")
                if kind == "check" and rid:
                    check_to_nodes.setdefault(rid, []).append(nid)
    if not node_ids and not check_to_nodes:
        return None
    ordered = sorted(events,
                     key=lambda e: (e.get("seq", 0),
                                    str(e.get("event_id", ""))))
    facts: list[dict] = []
    seen: set[tuple] = set()
    for ev in ordered:
        if not isinstance(ev, dict) or ev.get("kind") != "stage_marker":
            continue
        payload = ev.get("payload")
        if not isinstance(payload, dict):
            continue
        name = payload.get("stage_name")
        if not (isinstance(name, str) and name):
            continue
        wid = (ev.get("trace") or {}).get("worker_id")
        if not (isinstance(wid, str) and wid):
            continue          # main stream — not a worker statement
        targets = ([name] if name in node_ids else []) \
            + list(check_to_nodes.get(name, ()))
        for node_id in targets:
            key = (node_id, wid)
            if key not in seen:
                seen.add(key)
                facts.append({"phase": node_id, "worker_id": wid})
    return facts or None


def iteration_facts(events, node_rows) -> list[dict] | None:
    """Per-node REWORK counts from the fix-loop carrier (2026-12-17,
    Roy's decision) — the workflow-DAG face for a fix loop.

    A fix loop is carried by ``iteration_marker`` events (a client's
    ``argus mark-iteration <check-id>`` convention command, emitted
    after each FAILED test run). Each marker names the CHECK it is
    iterating toward, NOT a phase — so the rework belongs to the node
    that GATES on that check (``done_when`` references ``check:<id>``).
    A check referenced by several nodes attributes to the EARLIEST
    declared one (the first gate is where the iteration happens; a
    shared check never dresses rework on every gate — that would
    over-claim nodes that never looped).

    rework_count = marker_count - 1, fired only when >= 1 (a single
    observation is a real zero — the first attempt — never a claim;
    absence is never 0 either). A node gated by several iterated checks
    reports the LARGEST count (the most-iterated gate), never a sum that
    would inflate the claim.

    Pure: no I/O, no store access (the module's purity laws ride —
    stdlib-only, zero argus imports). Returns ``None`` when NO
    iteration_marker resolves to a node with reworks >= 1 — the absence
    law: the caller keeps the wire key ABSENT, never an empty carrier.
    """
    if not events:
        return None
    # count the iteration markers per check id (every well-formed marker
    # counts; a malformed one is skipped, never guessed)
    counts: dict[str, int] = {}
    for ev in events:
        if not isinstance(ev, dict) or ev.get("kind") != "iteration_marker":
            continue
        payload = ev.get("payload")
        if not isinstance(payload, dict):
            continue
        cid = payload.get("check_id")
        if not (isinstance(cid, str) and cid):
            continue
        counts[cid] = counts.get(cid, 0) + 1
    if not counts:
        return None
    # check id -> the EARLIEST declared node gating on it (first wins);
    # node_rows arrive in declared order (wf.nodes), so first == earliest
    check_to_node: dict[str, str] = {}
    node_order: list[str] = []
    for row in node_rows or ():
        if not isinstance(row, dict):
            continue
        nid = row.get("id")
        if not (isinstance(nid, str) and nid):
            continue
        if nid not in node_order:
            node_order.append(nid)
        refs = row.get("done_when")
        if isinstance(refs, (list, tuple)):
            for ref in refs:
                if not isinstance(ref, str):
                    continue
                kind, _, rid = ref.partition(":")
                if kind == "check" and rid and rid not in check_to_node:
                    check_to_node[rid] = nid   # earliest declared wins
    # per-node rework count = the largest (count-1) among its iterated
    # checks, fired only when >= 1 (a single observation is a real zero)
    rework_of: dict[str, int] = {}
    for cid, n in counts.items():
        if n < 2:
            continue
        nid = check_to_node.get(cid)
        if nid is None:
            continue          # an unresolved check states no node
        rc = n - 1
        if rc > rework_of.get(nid, 0):
            rework_of[nid] = rc
    if not rework_of:
        return None
    # deterministic order: the declared node order (the DAG's own order)
    return [{"phase": nid, "rework_count": rework_of[nid]}
            for nid in node_order if nid in rework_of]

