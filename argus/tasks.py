"""Read-time Task-hierarchy projection (v0.0.9 H1, instruction 2026-12-06 §2).

Pure derivation over ONE run's canonical event list — stdlib-only, zero I/O,
zero store access, replay-deterministic (the steps.py derive_* discipline,
builder-check #6 family). NOTHING here is stored; the canonical event store
is never rewritten (§2.2: "do not write derived hierarchy back").

THE EVIDENCE LAW (§2.1, the whole point of this module):
  * A containment (parent-child) edge is created ONLY from the explicit
    session-FK carrier `trace.parent_worker_id` (design 2026-12-06 §0: the
    ONE deterministic containment source — the normalizer's session-FK
    walk, hermes.py:_owner_ctx). No other edge source exists in this
    projection.
  * Dependency edges: the event model carries NO explicit dependency
    record (no kind, no payload field), so this projection NEVER emits a
    dependency edge and the wire ships NO dependency field — absence of
    the key == dependency not observed (§2.1 "do not invent"). The
    smallest additive instrumentation proposal (`depends_on[]` on a
    task-bearing payload) is recorded in the delivery report as a v-next
    candidate, deliberately NOT implemented here (an unfilled fake field
    would violate the no-invention law).
  * NEVER inferred from: similar task names, temporal proximity, worker
    spawn order, shared run ids, agent prose, file/branch names (§2.1
    forbidden list). Task title is a DISPLAY field only — it never takes
    part in any edge decision (pinned behaviourally by
    tests/test_v009_h1_tasks.py).

TASK IDENTITY (§2.2: identity separate from display title):
  * "worker:<session_id>" — a delegated worker: the spawn fact is the
    explicit `worker_spawned` event (goal_excerpt = claim of the task's
    goal, never its identity).
  * "marker:<event_id>"  — a plan task the source itself stated: a
    `stage_marker` with payload.stage_kind == "plan_task" (the only
    stage_kind that denotes a task; review/gate/other markers are stage
    boundaries, not tasks).
  * The run's ROOT worker is NEVER a task node — no root task is invented
    (§2.1); a worker whose only parent reference points at the run root
    rides an edge with parent_target_kind == "run_root" (fact-preserving).

STATUS LAW (§2.2: aligned with the existing projection rules): the task's
status is the LAST status event ON THE TASK'S OWN WORKER STREAM
(`worker_status`), carried in the CLOSED canonical EventStatus vocabulary
verbatim — done/failed/running/interrupted/timed_out — and `unknown` when
the stream never said (the normalizer's own completeness rule; NEVER
defaulted to done). A run_status is a RUN fact, never a task status, and
is never folded in. `interrupted` stays `interrupted` — it is not
completed and not silently merged into any other state.

MALFORMED-INPUT LAW (§2.2: "do not crash or silently repair"): duplicate
identifiers, cyclic containment, and conflicting parent references are
surfaced in `anomalies` with their task ids and evidence references while
the underlying facts stay listed unchanged; a missing parent target rides
its edge as parent_target_kind == "unresolved" (shown, never hidden).
"""

from typing import Any

__all__ = ["derive_tasks", "count_reworks", "TASK_CONTAINMENT_BASIS",
           "TASK_ID_WORKER", "TASK_ID_MARKER"]

#: The ONE declared edge kind that names the rework condition: a
#: rollback out-edge is the profile's DECLARED way back (L4: only a gate
#: holds rollback right), so its SOURCE stage is the gate whose
#: re-observation fires the condition. The count law below keys on the
#: declared edge rows ONLY — never on a wire event kind (the closed
#: 9-kind vocabulary carries no 'rework'/'retry'/'attempt' kind, and
#: this module adds none).
ROLLBACK_EDGE_KIND = "rollback"

#: Stable identity prefixes — the composite key of each projection lane.
TASK_ID_WORKER = "worker:"
TASK_ID_MARKER = "marker:"

#: The ONE edge basis string (audit trail, RelationEdge `basis` discipline).
TASK_CONTAINMENT_BASIS = (
    "trace.parent_worker_id — session-FK carrier from the normalizer walk "
    "(the only deterministic containment source; hierarchy is never "
    "inferred from names, order, or proximity)")

#: contracts EventStatus closed vocabulary (mirrors argus/events.py STATUSES
# — re-declared as a literal so this module stays import-free of the
# backend package; the mirror is pinned by tests/test_v009_h1_tasks.py).
TASK_STATUSES = frozenset({"done", "failed", "running", "interrupted",
                            "timed_out", "unknown"})

#: Anomaly vocabulary (data-quality surfacing, §2.2 malformed handling).
ANOMALY_DUPLICATE_ID = "duplicate_task_identifier"
ANOMALY_CYCLE = "cyclic_containment"
ANOMALY_CONFLICTING_PARENT = "conflicting_parent_reference"


def _tr(ev: dict) -> dict:
    t = ev.get("trace")
    return t if isinstance(t, dict) else {}


def _payload(ev: dict) -> dict:
    p = ev.get("payload")
    return p if isinstance(p, dict) else {}


def _worker_of(ev: dict):
    wid = _tr(ev).get("worker_id")
    return str(wid) if wid is not None else None


def _evidence_entry(ev: dict) -> dict:
    """Provenance piece set (§2.2): source event, run, worker, seq, ts —
    None-valued fields omitted (iron law 2, events._drop_absent)."""
    entry = {"event_id": str(ev["event_id"]),
             "run_id": str(_tr(ev).get("run_id", "")),
             "seq": ev["seq"],
             "occurred_at": ev.get("occurred_at")}
    wid = _worker_of(ev)
    if wid is not None:
        entry["worker_id"] = wid
    raw_ref = (ev.get("source") or {}).get("raw_ref")
    if raw_ref is not None:
        entry["raw_ref"] = raw_ref
    return entry


def derive_tasks(events: list[dict]) -> dict | None:
    """The read-time task projection for ONE run's canonical event list.

    Returns None when the stream carries NO task fact at all — the wire
    key then stays ABSENT ("No task data observed for this run."). An
    empty list is never returned (absence == the source never said).
    Otherwise returns {"items": [...], "containment_edges": [...]} plus
    "anomalies" when any data-quality condition was observed.

    Ordering (deterministic): items by (carrier seq, task_id); edges by
    (child carrier seq, child task_id, parent_ref); anomalies by
    (type, task_ids). Input order never matters — events are re-sorted
    by (seq, event_id) first (dict order ties break on the id string).
    """
    if not events:
        return None
    ordered = sorted(events, key=lambda e: (e["seq"], str(e["event_id"])))
    root = str(_tr(ordered[0]).get("run_id", ""))

    nodes: dict[str, dict] = {}     # task_id -> node (construction form)
    last_status: dict[str, str] = {}  # worker stream id -> last status
    fk_carriers: dict[str, list] = {}  # worker stream id -> [(seq, ev, parent)]

    for ev in ordered:
        kind = ev.get("kind")
        tr = _tr(ev)
        if kind == "worker_spawned":
            wid = _worker_of(ev)
            tid = TASK_ID_WORKER + (wid if wid is not None else root)
            node = nodes.get(tid)
            if node is None:
                node = nodes[tid] = {
                    "task_id": tid, "source_kind": "worker_spawned",
                    "run_id": str(tr.get("run_id", "")),
                    "_seq": ev["seq"], "_evidence": [], "_spawn_count": 0,
                }
                if wid is not None:
                    node["worker_id"] = wid
            node["_spawn_count"] += 1
            node["_evidence"].append(_evidence_entry(ev))
            goal = _payload(ev).get("goal_excerpt")
            # first carrier in seq order wins the DISPLAY title (identity is
            # the composite key, never the text — §2.2); later carriers
            # stay in evidence (the duplicate anomaly), never merged in.
            if goal is not None and "title" not in node:
                node["title"] = goal
        elif kind == "stage_marker" and \
                _payload(ev).get("stage_kind") == "plan_task":
            tid = TASK_ID_MARKER + str(ev["event_id"])
            node = nodes[tid] = {
                "task_id": tid, "source_kind": "stage_marker",
                "run_id": str(tr.get("run_id", "")),
                "_seq": ev["seq"], "_evidence": [_evidence_entry(ev)],
                "_spawn_count": 0,
            }
            if _worker_of(ev) is not None:
                node["worker_id"] = _worker_of(ev)
            name = _payload(ev).get("stage_name")
            if name is not None:
                node["title"] = name
        elif kind == "worker_status":
            wid = _worker_of(ev)
            st = _payload(ev).get("status")
            if wid is not None:
                # seq-ascending walk: last carrier wins; off-vocabulary
                # values (bypassing callers only — from_dict enforces)
                # degrade to unknown, never to done.
                last_status[wid] = st if st in TASK_STATUSES else "unknown"
        parent = tr.get("parent_worker_id")
        if parent is not None:
            fk_carriers.setdefault(_worker_of(ev) or root, []) \
                .append((ev["seq"], ev, str(parent)))

    if not nodes:
        return None

    # ---------------- containment edges: FK carrier, nothing else ---------
    edges: list[dict] = []
    anomalies: dict[tuple, dict] = {}
    parent_task_of: dict[str, str] = {}   # child task_id -> parent task_id

    for tid, node in nodes.items():
        if node["source_kind"] != "worker_spawned" or "worker_id" not in node:
            # A marker task has NO task-level parent carrier in the event
            # model (design §0: task-level parent = Not observed); a spawn
            # without its own worker id carries no stream to walk — in
            # both cases: zero edges, never an invented one.
            continue
        wid = node["worker_id"]
        carriers = fk_carriers.get(wid, [])
        distinct: dict[str, tuple] = {}   # parent_ref -> (seq, ev) first carrier
        for seq, ev, pref in carriers:
            if pref not in distinct:
                distinct[pref] = (seq, ev)
        if len(distinct) > 1:
            # §2.2 conflicting relationships: surfaced, facts preserved —
            # one edge per DISTINCT recorded value (both are facts).
            anomalies[(ANOMALY_CONFLICTING_PARENT, tid)] = {
                "type": ANOMALY_CONFLICTING_PARENT,
                "task_ids": [tid],
                "detail": "worker stream carries conflicting "
                          "trace.parent_worker_id values",
                "evidence_event_ids": [str(e["event_id"])
                                       for _, e in distinct.values()],
            }
        for pref, (seq, ev) in sorted(distinct.items()):
            if pref == wid:
                p_tid = tid                          # self-reference: cycle(1)
                p_kind = "task"
            elif pref == root:
                p_tid, p_kind = None, "run_root"     # root is never a task
            elif TASK_ID_WORKER + pref in nodes:
                p_tid, p_kind = TASK_ID_WORKER + pref, "task"
            else:
                p_tid, p_kind = None, "unresolved"   # shown, not hidden
            edge = {
                "child_task_id": tid,
                "parent_ref": pref,
                "parent_target_kind": p_kind,
                "basis": TASK_CONTAINMENT_BASIS,
                "evidence": _evidence_entry(ev),
            }
            if p_tid is not None:
                edge["parent_task_id"] = p_tid
                parent_task_of[tid] = p_tid
            edges.append(edge)

    # ---------------- cyclic containment: detect, never repair -----------
    def _cycle_nodes() -> list[frozenset]:
        found, cycles = set(), []
        for start in sorted(parent_task_of):
            if start in found:
                continue
            seen, cur, chain = {}, start, []
            order = 0
            while cur is not None and cur not in seen:
                seen[cur] = order
                chain.append(cur)
                order += 1
                cur = parent_task_of.get(cur)
            if cur is not None:                      # re-entered a node
                cyc = frozenset(chain[seen[cur]:])
                found |= cyc
                if cyc not in cycles:
                    cycles.append(cyc)
        return cycles

    items: list[dict] = []
    for tid in sorted(nodes, key=lambda t: (nodes[t]["_seq"], t)):
        node = nodes[tid]
        item = {k: v for k, v in node.items() if not k.startswith("_")}
        st = node.get("worker_id")
        item["status"] = (last_status.get(st) if st is not None else None) \
            or "unknown"
        item["evidence"] = node["_evidence"]
        items.append(item)
        if node["_spawn_count"] > 1:
            anomalies[(ANOMALY_DUPLICATE_ID, tid)] = {
                "type": ANOMALY_DUPLICATE_ID,
                "task_ids": [tid],
                "detail": f"{node['_spawn_count']} worker_spawned events "
                          "carry the same worker identity",
                "evidence_event_ids": [e["event_id"]
                                       for e in node["_evidence"]],
            }

    for cyc in _cycle_nodes():
        anomalies[(ANOMALY_CYCLE, *sorted(cyc))] = {
            "type": ANOMALY_CYCLE,
            "task_ids": sorted(cyc),
            "detail": "containment cycle over trace.parent_worker_id — "
                      "edges preserved verbatim, no repair applied",
            "evidence_event_ids": sorted(
                {e["evidence"]["event_id"] for e in edges
                 if e["child_task_id"] in cyc}),
        }

    out: dict[str, Any] = {
        "items": items,
        "containment_edges": sorted(
            edges, key=lambda e: (nodes[e["child_task_id"]]["_seq"],
                                  e["child_task_id"], e["parent_ref"])),
    }
    if anomalies:
        out["anomalies"] = [anomalies[k] for k in sorted(anomalies)]
    return out


def count_reworks(events: list[dict], rollback_edges) -> int | None:
    """THE REWORK-COUNT LAW (Roy's rule, observation layer ONLY).

    count = (the number of ``verify``-family stage_marker plan_task
    events in the run) - 1. The rework condition is the DECLARED
    rollback out-edge (e.g. verify -> implement, kind ``rollback`` —
    the L4-declared way back); every re-emitted plan_task marker at
    that edge's SOURCE stage is one OBSERVED firing of the condition:
    the first observation is the gate itself, each later re-emission is
    a rework. Nothing else counts — not statuses, not prose, not order.

    The derivation is PURE over the run's canonical event list (the
    derive_tasks discipline: stdlib-only, zero I/O, zero store access,
    replay-deterministic). The client agent emits NO new signal (no
    'rework'/'retry'/'attempt' kind exists on the wire — the closed
    9-kind vocabulary is untouched) and NOTHING derived is stored or
    projected onto a new wire field: the count rides the EXISTING
    channels (the canonical events + the declared graph rows) or not
    at all.

    ``rollback_edges``: the declared workflow's edge rows (the wire /
    profile row shape — mappings with ``from``/``kind`` keys, e.g.
    ``run_detail``'s ``steps.graph.edges``). Per L4 (only a gate holds
    rollback right) a rollback edge's source IS a gate; the source id
    is the edge's ``from``.

    Returns:
      * ``None`` — no rollback edge is declared, OR the stream never
        stated a plan_task marker at any rollback source: the rework
        condition was never observed, so NO count exists. Absence is
        never 0 (the absent != 0 iron law).
      * ``n - 1`` for ``n >= 1`` — Roy's rule verbatim: one observation
        yields 0 (the gate fired once, zero reworks — a REAL count),
        two yield 1, three yield 2, and so on.
    """
    sources = {
        str(e.get("from"))
        for e in (rollback_edges or ())
        if isinstance(e, dict)
        and e.get("kind") == ROLLBACK_EDGE_KIND
        and e.get("from") is not None
    }
    if not sources:
        return None                      # condition not declared -> no count
    n = 0
    for ev in events or ():
        if ev.get("kind") != "stage_marker":
            continue
        payload = ev.get("payload")
        if not isinstance(payload, dict):
            continue
        if payload.get("stage_kind") != "plan_task":
            continue                     # stage boundaries are not tasks
        if payload.get("stage_name") in sources:
            n += 1
    if n == 0:
        return None                      # never observed -> absence, not 0
    return n - 1
