"""argus/rework.py — read-time REWORK attempt-sequence projection
(v0.0.9 K1, instruction 2026-12-06 §3, design 2026-12-06-argus-v009 §0
「Rework（升級）」row). Pure derivation over ONE run — stdlib-only, zero
I/O, zero store access, replay-deterministic (the steps/tasks/sdd builder-
check #6 family): NEVER stored, NEVER part of an interpretation revision,
re-ingesting the same batch answers byte-identically.

THE COUNT LAW (§3.1): a rework INSTANCE ships only on one of the three
deterministic signal lanes below — every one of them an observable,
recorded recurrence with per-attempt provenance. NOTHING here names a
cause (「Observed repetition; cause not inferred.」): an instance is
evidence that work was revisited, never proof of why.

Lane 1 — LEDGER FIX-ROUND (``ledger_fix_round``): the v0.0.8.1 evidence
grammar's ``fix-round`` ledger lines (``Task N: fix round R/5`` — the
skill CONTRACT explicitly recording a repeat round). Reuse, not re-parse:
the lines arrive through derive_sdd_evidence's already-classified,
already-deduped, already-task-attributed records (seq-ascending, the
derive's own order — the sequence is never re-sorted by text); the round
NUMBER is read via evidence_grammar.FIX_ROUND_RE (the grammar's own
plane, no second line regex). Only LANDED lines count: a fix-round
sentence in agent PROSE is claim-only — §3.1 red line: an agent saying
"I will retry" is never counted (mutation-pinned).

Lane 2 — PHASE REGRESSION (``phase_regression``): the steps-projection
``order_notes`` — a phase-rank decrease in seq order over workflow
phases (the EXISTING deterministic law, steps.derive_steps). One
instance per note: the count stays byte-compatible with the dashboard's
rework_count / rework_hotspots (SAME notes summed — no second competing
metric, §3.3). The attempt sequence lists the involved phases' instances
merged chronologically: the two instances the rail law already keeps
listed (「兩實例照列」), never a re-derivation of the rail.

Lane 3 — VERIFICATION RETRY (``verification_retry``): a failed check
followed by a NEW execution of the SAME identifiable target — the R9
red->green chain machinery's own linkage law, re-aimed at attempt
sequences via derive_verifications(attempt_trace=True):
  * command equality + same worker stream  -> linkage ``confirmed``;
  * command equality across workers, or same-worker target-token
    similarity (the chain's similar/cross pools) -> linkage ``inferred``.
Repeated calls WITHOUT such a link (same tool name twice, unlinked
failures, never-linked echoes) are NOT instances (§3.1 forbidden list,
mutation-pinned). The grade rides every instance, so a weakly linked
sequence stays VISIBLE yet never counts as confirmed rework.

WHAT IS NEVER SHIPPED: no rework RATE (§3.2: no defensible denominator
exists — counts only); no dependency/causality vocabulary; no per-
attempt outcome beyond the carrier that answered it (a landed ledger
line records a ROUND, not a verdict — its attempt carries NO outcome
field; absence is rendered "Not observed", never guessed); no invented
clocks (gap_ms only between two parseable, non-negative deltas — the
v0.0.8 V1 duration-validity law mirrored, not re-decided). Absence is
never zero: the wire key ships ONLY when at least one instance was
observed ("No rework observed." == the ABSENT state, iron law 2).
"""
import hashlib
from datetime import datetime, timedelta, timezone

from . import evidence_grammar as _ev
from . import steps as _steps

__all__ = ["derive_rework", "REWORK_SIGNALS", "REWORK_LINKAGES",
           "REWORK_PHASE_LAW"]

#: the three-signal vocabulary (§3.1: the ONLY countable signals here).
REWORK_SIGNALS = ("phase_regression", "ledger_fix_round",
                  "verification_retry")
#: the two linkage grades — the R9 chain's existing vocabulary.
REWORK_LINKAGES = ("confirmed", "inferred")

#: Lane 2 resolution mapping: the to-phase's EXISTING status fold answers
#: whether the revisited phase later landed (a phase status is a
#: run/worker-event fact per Roy amendment 1 — this only READS it).
#: Anything else (running/unknown/unobserved) == resolution NOT stated
#: by the facts -> the key stays absent (never a guessed outcome).
REWORK_PHASE_LAW = {"done": "resolved", "failed": "unresolved"}

_VERDICT_OUTCOME = {"passed": "passed", "failed": "failed",
                    "not_observed": "not_observed"}
#: verdict None — an occurrence whose paired result never answered: the
#: distinct fourth state (called, never answered; absence is not failure
#: and not success, §3.2 'unresolved or unanswered').
_UNANSWERED = "unanswered"

#: instance-level resolution from the LAST answered observation's outcome
#: (existing status semantics; anything else stays not_observed == key
#: absent).
_OUTCOME_RESOLUTION = {"passed": "resolved", "failed": "unresolved"}


def _rw_id(run, signal, key):
    return "rw-" + hashlib.sha1(
        f"{run}|{signal}|{key}".encode("utf-8")).hexdigest()[:12]


def _parse_ts(value):
    """ISO-8601 -> aware datetime — MIRRORS the backend's duration/time
    validity law (query._parse_ts, v0.0.8 V1: naive == UTC at read time;
    unparseable raises and the caller treats it as absent data). The
    mirror is pinned behaviourally against the backend home in
    tests/test_v009_k1_rework.py (import direction forbids the reverse).
    """
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _gap_ms(earlier, later):
    """Whole milliseconds between two stamps; None == NOT observed (a
    missing or unparseable endpoint, or a NEGATIVE delta — invalid clock
    skew: absent, never zero, never negative on the wire)."""
    if not isinstance(earlier, str) or not isinstance(later, str):
        return None
    try:
        delta = _parse_ts(later) - _parse_ts(earlier)
    except (TypeError, ValueError):
        return None
    ms = delta // timedelta(milliseconds=1)
    return ms if ms >= 0 else None


def _hop(event_id, seq, ev_by_id, raw_ref=None):
    """One provenance hop: event id + seq + the canonical clock and raw
    twin ref the event itself carries (None-valued fields omitted —
    absence, not zero, iron law 2). The canonical event's OWN seq wins
    when the carrier is in this run's stream (a result hop rides the
    RESULT's seq, not the call's)."""
    ev = ev_by_id.get(str(event_id)) or {}
    hop = {"event_id": str(event_id),
           "seq": int(ev.get("seq", seq)) if ev else seq}
    ts = ev.get("occurred_at")
    if isinstance(ts, str):
        hop["occurred_at"] = ts
    ref = (raw_ref if isinstance(raw_ref, str)
           else (ev.get("source") or {}).get("raw_ref"))
    if isinstance(ref, str):
        hop["raw_ref"] = ref
    return hop


def _worker_of(ev_or_none, root):
    return str(((ev_or_none or {}).get("trace") or {})
               .get("worker_id") or root)


def _instance(run, signal, key, linkage, target, attempts,
              attempt_count=None, resolution=None):
    """Assembly-time instance: deterministic order (seq, event_id,
    detail-key tie), provenance union, gap clocks, counts. Attempt rows
    arrive with underscore-private carriers (_event_id/_hops/_worker)
    that are projected away here — the wire rows carry only declared
    fields."""
    ordered = sorted(attempts, key=lambda a: (a["seq"], a["_event_id"]))
    seqs = [a["seq"] for a in ordered]
    workers = sorted({a["_worker"] for a in ordered if a["_worker"]})
    hops: dict[str, dict] = {}
    for a in ordered:
        for hop in a["_hops"]:
            cur = hops.get(hop["event_id"])
            if cur is None or hop["seq"] < cur["seq"]:
                hops[hop["event_id"]] = hop
    out_attempts = []
    prev_ts = None
    for a in ordered:
        row = {k: v for k, v in a.items() if not k.startswith("_")}
        # None-valued declared fields are ABSENT fields (iron law 2: the
        # schema carries string types only — "not observed" is the key
        # missing, never a null).
        for maybe in ("occurred_at", "worker_id", "raw_ref"):
            if row.get(maybe) is None:
                row.pop(maybe, None)
        ts = row.get("occurred_at")
        if prev_ts is not None and isinstance(ts, str):
            gap = _gap_ms(prev_ts, ts)
            if gap is not None:
                row["gap_ms"] = gap
        if isinstance(ts, str):
            prev_ts = ts
        out_attempts.append(row)
    inst = {
        "id": _rw_id(run, signal, key),
        "signal": signal,
        "linkage": linkage,
        "target": target,
        "attempt_count": (len(ordered) if attempt_count is None
                          else attempt_count),
        "first_seq": min(seqs),
        "last_seq": max(seqs),
        "attempts": out_attempts,
        "evidence": sorted(hops.values(),
                           key=lambda h: (h["seq"], h["event_id"])),
    }
    if workers:
        inst["workers"] = workers
    if resolution is not None:
        inst["resolution"] = resolution
    return inst


# ------------------------------------------------------------------ lane 1

def _lane_ledger(sdd_records, ev_by_id, root):
    """Ledger fix-round lines -> ONE instance per task that has at least
    one LANDED fix-round row. task_n None (run-level lines) forms no
    identity: those rows ship nowhere (§3.2 'where identity is
    reliable'). Lines arrive seq-ascending from derive_sdd_evidence;
    their seq is read from the canonical event, never re-derived from
    text."""
    insts = []

    def seq_of(carrier_id):
        return int((ev_by_id.get(str(carrier_id)) or {}).get("seq", 0))

    for rec in sdd_records or []:
        task_n = rec.get("task_n")
        if task_n is None:
            continue
        lines = rec.get("lines", ())
        landed = [l for l in lines if l["kind"] == "fix-round"
                  and l["strength"] != "claim-only"]
        if not landed:
            continue
        attempts = []
        for line in landed:                      # derive's seq order kept
            hit = _ev.FIX_ROUND_RE.search(line["text"])
            detail = {"path": line["path"],
                      "text_digest": line["text_digest"],
                      "strength": line["strength"]}
            if hit:
                detail["round"] = int(hit.group(1))
                detail["of"] = int(hit.group(2))
            seq = seq_of(line["event_id"])
            ev = ev_by_id.get(str(line["event_id"]))
            attempts.append({
                "seq": seq,
                "event_id": str(line["event_id"]), "_event_id": str(
                    line["event_id"]),
                "raw_ref": line["raw_ref"],
                "occurred_at": line["ts"],
                "worker_id": _worker_of(ev, root), "_worker": _worker_of(
                    ev, root),
                "detail": detail,
                "_hops": [_hop(line["event_id"], seq, ev_by_id,
                               line["raw_ref"])],
            })
        # resolution: a LANDED task-complete line for the SAME Task N at
        # a strictly later seq — the ledger explicitly recording the
        # item's completion after the rounds. Nothing later landed ==
        # completion NOT observed (key absent; absence of a line is
        # absence of an answer, never unresolved-by-default).
        last_seq = max(a["seq"] for a in attempts)
        later_complete = any(
            l["kind"] == "task-complete" and l["strength"] != "claim-only"
            and seq_of(l["event_id"]) > last_seq for l in lines)
        insts.append(_instance(
            root, "ledger_fix_round", f"task|{task_n}", "confirmed",
            {"task_n": task_n}, attempts,
            resolution="resolved" if later_complete else None))
    return insts


# ------------------------------------------------------------------ lane 2

def _lane_regression(steps_view, ev_by_id, root):
    """One instance per order_note (the dashboard's OWN unit — count
    compatibility, §3.3 no competing metric). Attempts = the involved
    phases' marker instances merged chronologically (the rail law's
    「兩實例照列」); attempt_count = the TO-phase occurrences — the
    revisited work item's observed executions."""
    if not steps_view:
        return []
    rows = {p["phase"]: p for p in steps_view.get("phases", ())}
    insts = []
    for note in steps_view.get("order_notes", ()):
        from_phase, to_phase = note["from_phase"], note["to_phase"]
        attempts = []
        to_n = 0
        for phase in (from_phase, to_phase):
            status = rows.get(phase, {}).get("status")
            for inst in rows.get(phase, {}).get("instances", ()):
                if phase == to_phase:
                    to_n += 1
                attempts.append({
                    "seq": inst["seq"],
                    "event_id": str(inst["event_id"]),
                    "_event_id": str(inst["event_id"]),
                    "occurred_at": inst["ts"],
                    "worker_id": inst["worker_id"],
                    "_worker": inst["worker_id"],
                    "detail": {"phase": phase, "skill": inst["skill"],
                               "marker": inst["marker"],
                               "ordinal": inst["ordinal"],
                               "phase_status": status},
                    "_hops": [_hop(inst["event_id"], inst["seq"],
                                   ev_by_id)],
                })
        if not attempts:
            continue        # unreachable through derive_steps (a note's
            #               phases carry the instances that fired it);
            #               honest degradation if a view ever deforms.
        resolution = REWORK_PHASE_LAW.get(
            rows.get(to_phase, {}).get("status"))
        insts.append(_instance(
            root, "phase_regression",
            f"phases|{from_phase}|{to_phase}", "confirmed",
            {"phases": {"from": from_phase, "to": to_phase}},
            attempts, attempt_count=to_n, resolution=resolution))
    return insts


# ------------------------------------------------------------------ lane 3

def _lane_verification(verif_records, ev_by_id, root):
    """Failed -> re-run chains over the SAME identifiable verification
    target, graded by the R9 chain's own linkage law re-aimed at attempt
    sequences. A target whose sequence re-runs INSIDE its own command
    group is the command-equality arm; when no such re-run exists, the
    chain's similar/cross pools link an earlier failed observation of a
    DIFFERENT command to this target — always graded inferred."""
    insts = []
    traceable = [r for r in verif_records
                 if not r.get("self_reported") and "attempt_trace" in r]
    # the chain's failed pool: every answered-failed occurrence, any
    # target — the same in-memory pool derive_verifications walks.
    pool = sorted((o for r in traceable for o in r["attempt_trace"]
                   if o["verdict"] == "failed"),
                  key=lambda o: (o["seq"], o["call_event_id"]))
    for rec in traceable:
        occs = sorted(rec["attempt_trace"],
                      key=lambda o: (o["seq"], o["call_event_id"]))
        own_calls = {o["call_event_id"] for o in occs}
        first_failed = next((o for o in occs if o["verdict"] == "failed"),
                            None)
        if (first_failed is not None
                and any(o["seq"] > first_failed["seq"] for o in occs)):
            # command-equality arm: a failed observation followed by a
            # NEW execution of the same command. Confirmed iff some such
            # pair shares the worker stream (the chain's same_w arm); a
            # sequence only ever observed across streams is the chain's
            # cross arm == inferred.
            same_stream = any(
                f["worker"] == l["worker"]
                for f in occs if f["verdict"] == "failed"
                for l in occs if l["seq"] > f["seq"])
            insts.append(_verification_instance(
                root, rec, occs, "confirmed" if same_stream else "inferred",
                ev_by_id))
            continue
        # similarity arm (inferred, ever): an earlier failed observation
        # of ANOTHER command, byte-equal command (cross-worker re-run)
        # or same-worker token overlap — the two linkage forms the R9
        # chain already grades. Nearest predecessor wins, the chain's
        # max-seq selection law mirrored.
        tokens = _steps._target_tokens(rec["command"])
        candidates = [f for f in pool
                      if f["call_event_id"] not in own_calls
                      and _similar_link(f, occs, tokens)]
        if not candidates:
            continue
        latest = max(candidates, key=lambda f: (f["seq"],
                                                f["call_event_id"]))
        merged = sorted([latest] + occs,
                        key=lambda o: (o["seq"], o["call_event_id"]))
        target = {"check": rec["check"], "command": rec["command"],
                  "tool": rec["tool"],
                  "linked_from_command": latest["command"]}
        insts.append(_verification_instance(
            root, rec, merged, "inferred", ev_by_id, target=target))
    return insts


def _similar_link(f, occs, tokens):
    """The chain law re-aimed, ONE link test: the failed observation f
    PRECEDES an execution of this target AND either their commands are
    byte-identical (the cross arm) or the SAME worker stream re-ran a
    target whose TOKENS OVERLAP THE FAILED COMMAND's tokens (the similar
    arm — the chain's `g_tokens & _target_tokens(o["command"])` law,
    candidate-side tokens). No proximity rule, no tool-name rule —
    those are §3.1's forbidden inferences."""
    if not isinstance(f["command"], str):
        return False
    failed_tokens = _steps._target_tokens(f["command"])
    for o in occs:
        if o["seq"] <= f["seq"]:
            continue
        if o["command"] == f["command"]:
            return True
        if (o["worker"] == f["worker"] and tokens and failed_tokens
                and tokens & failed_tokens):
            return True
    return False


def _verification_instance(root, rec, occs, linkage, ev_by_id,
                           target=None):
    attempts = []
    for occ in occs:
        hops = [_hop(occ["call_event_id"], occ["seq"], ev_by_id,
                     occ["call_raw_ref"])]
        detail = {"check": occ["check"], "command": occ["command"],
                  "tool": occ["tool"]}
        if occ["result_event_id"] is not None:
            hops.append(_hop(occ["result_event_id"], occ["seq"], ev_by_id))
            detail["result_event_id"] = str(occ["result_event_id"])
        attempts.append({
            "seq": occ["seq"],
            "event_id": str(occ["call_event_id"]),
            "_event_id": str(occ["call_event_id"]),
            "raw_ref": occ["call_raw_ref"],
            "occurred_at": occ["occurred_at"],
            "worker_id": occ["worker"], "_worker": occ["worker"],
            "outcome": _VERDICT_OUTCOME.get(occ["verdict"], _UNANSWERED),
            "detail": detail, "_hops": hops,
        })
    last = max(attempts, key=lambda a: (a["seq"], a["_event_id"]))
    return _instance(root, "verification_retry", f"ver|{rec['id']}",
                     linkage,
                     target or {"check": rec["check"],
                                "command": rec["command"],
                                "tool": rec["tool"]},
                     attempts,
                     resolution=_OUTCOME_RESOLUTION.get(last.get("outcome")))


# ------------------------------------------------------------------ public

def derive_rework(events, raw_sweep, meta_sweep, *, steps_view=None,
                  sdd_records=None):
    """The read-time rework projection for ONE run — None when NO rework
    evidence was observed (the wire key then stays ABSENT: "No rework
    observed." — never null, never an empty outer object, iron law 2).

    Inputs are PLAIN DATA, the same triple the RunDetail assembly already
    built: canonical event dicts, the caller's ONE raw-twin sweep, and
    the event_id -> canonical metadata map; plus the ALREADY-derived
    views the lanes REUSE instead of re-parsing: ``steps_view`` (the
    _steps_projection result; None closes lane 2) and ``sdd_records``
    (derive_sdd_evidence output — the caller's methodology gate stands,
    None/[] simply closes lane 1; lanes 2/3 ride their own facts).

    Determinism: shuffled input order, replayed batches, PYTHONHASHSEED
    flips — byte-identical output (every assembly point sorts; pinned in
    tests). No LLM, no probability, no clock of its own; nothing is
    stored, nothing revises."""
    if not events:
        return None
    ordered = sorted(events, key=lambda e: (e["seq"], str(e["event_id"])))
    root = str((ordered[0].get("trace") or {}).get("run_id", ""))
    ev_by_id = {str(e["event_id"]): e for e in ordered}

    instances = []
    instances += _lane_ledger(sdd_records, ev_by_id, root)
    instances += _lane_regression(steps_view, ev_by_id, root)
    instances += _lane_verification(
        _steps.derive_verifications(ordered, raw_sweep, meta_sweep,
                                    attempt_trace=True),
        ev_by_id, root)
    if not instances:
        return None
    instances.sort(key=lambda i: (i["first_seq"], i["id"]))

    by_signal = {s: 0 for s in REWORK_SIGNALS}
    for inst in instances:
        by_signal[inst["signal"]] += 1
    summary = {
        "instances": len(instances),
        "by_signal": by_signal,
        "confirmed_n": sum(1 for i in instances
                           if i["linkage"] == "confirmed"),
        "inferred_n": sum(1 for i in instances
                          if i["linkage"] == "inferred"),
    }
    unresolved = sorted(i["id"] for i in instances
                        if i.get("resolution") == "unresolved")
    unanswered = sorted(i["id"] for i in instances
                        if "resolution" not in i
                        and i["attempts"][-1].get("outcome")
                        == _UNANSWERED)
    if unresolved:
        summary["unresolved_instance_ids"] = unresolved
    if unanswered:
        summary["unanswered_instance_ids"] = unanswered
    return {"instances": instances, "summary": summary}
