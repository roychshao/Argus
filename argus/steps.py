"""argus/steps.py — pure query-time derivation of methodology steps (§5.2)
and verification hints (§5.3), plus the recognition decision ladder (§5.4).

v0.0.6 Task 1 (design 2026-12-02-argus-v006-design.md). This module lives
OUTSIDE argus/backend/ and imports NOTHING from argus.* or any I/O — every
input (canonical event dicts, per-event marker lists, raw full texts, the
workflow descriptor) arrives as plain data from the caller (query.py feeds
it at RunDetail assembly time; steps/hints are never stored, never part of
a revision — replay-stable derived views, builder-check #6 ruling).

Methodology neutrality (ADR-0003): no skill names, no marker patterns, no
UI copy lives here. The phase vocabulary bootstrap/design/plan/setup/
implement/review/finish/meta arrives exclusively through the ``workflow``
dict (the adapter's §5.1 table). The two names below are reserved DESCRIPTOR
GROUP LABELS (§5.1: "bootstrap/meta 不入工作流 phases"), not superpowers
facts: they are excluded from the rework (order_notes) comparison, and
``bootstrap``/``meta`` rows ride the fixed first/last rail positions
because the descriptor enumerates them that way (first-appearance order).

Discipline pins honoured here:
  * Roy amendment 1 (§5.2 完成判定): a phase's status comes ONLY from
    run_status/worker_status events — a marker never establishes status.
  * §5.4 ladder: recognized -> insufficient-evidence -> unrecognized ->
    unknown, evaluated in that order; a run with evidence but no terminal
    end event is insufficient-evidence, never silently unrecognized.
  * ADR-0002: no guessing, no confidence; absence is reported as absence
    (span None when no timestamps; ok None when a call is unanswered).
"""
import re

__all__ = ["VERIFICATION_PATTERNS", "extract_markers", "skill_of",
           "derive_steps", "classify_recognition", "derive_verification"]

# design §5.3, verbatim — the verification-hint regexes (single source of
# truth; tests pin the pattern strings). Scanned against RAW FULL TEXT
# (never an excerpt — the caps are this pipeline's registered false-negative
# source, §Full-Text), same discipline as the fingerprint channel.
VERIFICATION_PATTERNS = {
    "test-observed": re.compile(r"pytest|npm (run )?test|cargo test|vitest|jest"),
    "vcs-observed": re.compile(r"git commit|push|merge|rebase"),
}

# Reserved descriptor group labels (§5.1): not workflow phases, so they are
# never sources or targets of an order_notes (rework) comparison.
_BOOTSTRAP = "bootstrap"
_META = "meta"

# canonical status vocabulary (storage-policy §5 plane) used by the §5.2
# done gate (F-T1-R1 amendment fold): the run-end statuses a clean phase
# may ride. Worker terminal statuses are NOT consumed as a set anymore —
# `interrupted`/`timed_out` are terminal but not completion, and the done
# test is strictly "every owner's latest == done".
_RUN_END = frozenset({"done", "failed"})   # run 結束事件之終態


# ---------------------------------------------------------------- primitives

def extract_markers(text, marker_re):
    """All verbatim marker strings in ``text``, findall order (§5.1: the
    regex is the adapter's; this layer only applies it to the raw full text
    the caller already read)."""
    return marker_re.findall(text)


def skill_of(marker):
    """The descriptor key a marker names: the part after the (first) colon.
    No colon -> '' (never a silent fallback to the whole marker)."""
    return marker.split(":", 1)[1] if ":" in marker else ""


def _seq_sorted(events):
    return sorted(events, key=lambda e: e["seq"])


# ------------------------------------------------------------- derive_steps

def derive_steps(events, markers_by_event, workflow):
    """Derive the phase rail for one run (§5.2).

    ``events``      canonical event dicts of the run (unsorted tolerated —
                    sorted by seq here; seq is the fact-stream order).
    ``markers_by_event``  event_id -> verbatim marker list (from the SAME-
                    pass raw sweep; order within an event is irrelevant,
                    duplicates collapse per R-A: one (event, marker) = one
                    observation).
    ``workflow``    the descriptor dict skill->phase.

    Returns None when there is no descriptor (empty/None ``workflow``) —
    the absent-field degradation, never an empty dict. Otherwise:
    {"phases": [row...], "order_notes": [{"from_phase","to_phase"}...]}
    with one row per descriptor phase in first-appearance (rail) order, a
    zero-instance row riding status "unobserved" (observed-absence), and
    rework notes from the seq-order instance scan over the WORKFLOW phases
    only (reserved bootstrap/meta groups are transparent to it).
    """
    if not workflow:
        return None
    evs = _seq_sorted(events)
    root = str(evs[0]["trace"]["run_id"]) if evs else ""

    # run/worker status ledgers from EVENTS only (Roy amendment 1)
    run_latest = None
    for ev in evs:
        if ev["kind"] == "run_status":
            run_latest = ev["payload"].get("status")
    worker_latest: dict[str, str | None] = {}
    for ev in evs:
        if ev["kind"] == "worker_status":
            wid = str(ev["trace"].get("worker_id") or root)
            worker_latest[wid] = ev["payload"].get("status")

    def _latest(wid):
        return run_latest if wid == root else worker_latest.get(wid)

    # instances in seq order; ordinal = 1-based per-skill count (§5.2 重複)
    ordinals: dict[str, int] = {}
    flat = []  # (instance dict, phase)
    for ev in evs:
        seen_here = set()
        for marker in markers_by_event.get(ev["event_id"], ()):
            if marker in seen_here:
                continue  # R-A dedupe within one event
            seen_here.add(marker)
            skill = skill_of(marker)
            phase = workflow.get(skill)
            if phase is None:
                continue  # marker of an undescrbed skill: no step, no guess
            ordinals[skill] = ordinals.get(skill, 0) + 1
            flat.append((
                {"marker": marker, "skill": skill,
                 "event_id": ev["event_id"], "seq": ev["seq"],
                 "ts": ev.get("occurred_at"),
                 "worker_id": str(ev["trace"].get("worker_id") or root),
                 "ordinal": ordinals[skill]},
                phase,
            ))

    # rail rows: descriptor phases in first-appearance order (the table's
    # enumeration transports bootstrap-first / meta-last; steps.py invents
    # no order of its own)
    phase_rows: dict[str, list] = {}
    for phase in dict.fromkeys(workflow.values()):
        phase_rows[phase] = []
    for inst, phase in flat:
        phase_rows.setdefault(phase, []).append(inst)

    rank = {p: i for i, p in enumerate(phase_rows)
            if p not in (_BOOTSTRAP, _META)}

    phases = []
    for phase, insts in phase_rows.items():
        if insts:
            owners = {i["worker_id"] for i in insts}
            sts = [_latest(w) for w in owners]
            # §5.2 完成判定 (F-T1-R1 amendment), fold ORDER is binding:
            # done only when every owner's latest == done AND the run
            # itself ended {done,failed}; any failed -> failed; any
            # running -> running; interrupted/timed_out/missing/ambiguous
            # -> unknown (interrupted is NOT completion).
            if (run_latest in _RUN_END
                    and all(s == "done" for s in sts)):
                status = "done"
            elif "failed" in sts:
                status = "failed"
            elif "running" in sts:
                status = "running"
            else:
                status = "unknown"   # 有實例但完成不可判 — never guesses
            stamps = [i["ts"] for i in insts if i["ts"] is not None]
            span = ({"start": min(stamps), "end": max(stamps)}
                    if stamps else None)
        else:
            status, span = "unobserved", None
        phases.append({"phase": phase, "status": status,
                       "span": span, "instances": insts})

    # rework notes: a phase-rank decrease against the max rank seen so far
    # in seq order (§5.2 返工: both instances stay listed; no cause claimed)
    order_notes = []
    seen_pairs = set()
    max_rank, max_phase = -1, None
    for inst, phase in flat:
        r = rank.get(phase)
        if r is None:
            continue                     # reserved bootstrap/meta groups
        if max_phase is not None and r < max_rank:
            pair = (max_phase, phase)
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                order_notes.append({"from_phase": max_phase,
                                    "to_phase": phase})
        elif r > max_rank:
            max_rank, max_phase = r, phase
    return {"phases": phases, "order_notes": order_notes}


# --------------------------------------------------- classify_recognition

def classify_recognition(events, methodology_resolved, *, conflicts=None):
    """The §5.4 decision ladder, verbatim, in order:
    recognized -> insufficient-evidence -> unrecognized -> unknown.

    ``methodology_resolved`` is the scan_run R-C conclusion being non-None
    (fingerprint hits OR the registered-declared path — the caller decides;
    this function never re-derives evidence). The ladder deliberately has
    NO terminal default toward unrecognized: evidence present but no run
    end event reads insufficient-evidence (review focus 2).

    v0.0.7.1 T1 (design C4/R13): ``conflicts`` is the CALLER's signal that
    MORE THAN ONE registered adapter yielded STRONG evidence in this run
    (fingerprint hits or declared-corroborated registration — the §2 tier-1
    classes; weak/medium mixes never arrive here as conflicts). Inside the
    recognized arm only, a conflict list of length > 1 answers the FIFTH
    state ``ambiguous`` instead of ``recognized``. The parameter is
    keyword-only and defaults to None: every pre-existing call site
    (no kwarg, None, empty, or a single-adapter list) returns byte-
    identical v0.0.6 values — golden-pinned (review focus 1: 翻案只准加態
    不准改舊態判定). A conflict signal without methodology resolution is
    contradictory input (strong evidence would have resolved it) and keeps
    the ladder arms untouched.
    """
    if methodology_resolved:
        if conflicts is not None and len(conflicts) > 1:
            return "ambiguous"    # 多種方法論強證據並存 — no single attribution
        return "recognized"
    if not events:
        return "unknown"      # defensive cell: zero canonical events
    latest = None
    for ev in _seq_sorted(events):
        if ev["kind"] == "run_status":
            latest = ev["payload"].get("status")
    if latest in _RUN_END:    # 結束已觀察 ∧ 零決定性證據
        return "unrecognized"
    return "insufficient-evidence"   # 無 run_status / running / interrupted /
    # timed_out / off-vocabulary: 未觀察到結束 — the honest default


# --------------------------------------------------- derive_verification

def _ok_of(payload):
    """ok semantics, ONE rule for every carrier (F-T1-R8): the tool_result
    payload's `ok` when the source said one; None when there is nothing to
    reference (unanswered call, or a result that never carried ok). A
    missing ok is absence, never a guessed False (ADR-0002)."""
    value = payload.get("ok")
    return None if value is None else bool(value)


def derive_verification(events, raw_text_by_event, regexes):
    """Verification hints for one run (§5.3), in seq order.

    Each event's RAW full text (supplied by the caller's same-pass sweep —
    canonical excerpts are NOT consulted) is matched against ``regexes``;
    every (event, pattern) hit yields {"hint","event_id","ts","ok"}.
    ``ok`` references the event's boolean fact verbatim: a tool_call hit
    rides its paired tool_result's ok (name-FIFO pairing identical to
    query._tool_rows), a tool_result hit rides its own ok — SAME rule on
    both paths: a result that exists answers with its payload's ok, and
    None whenever there is nothing to reference (unanswered call, result
    without ok). Any other kind has no outcome carrier -> None. No
    exit-code parsing, no pass claims — activity observed, nothing more."""
    evs = _seq_sorted(events)

    # name-FIFO call->result pairing (mirrors query._tool_rows discipline)
    rows: dict[str, dict] = {}
    by_name: dict[str, list] = {}
    for ev in evs:
        if ev["kind"] == "tool_call":
            name = str(ev["payload"].get("name", ""))
            row = {"name": name, "answered": False, "ok": None}
            rows[ev["event_id"]] = row
            by_name.setdefault(name, []).append(row)
        elif ev["kind"] == "tool_result":
            name = str(ev["payload"].get("name", ""))
            open_rows = [r for r in by_name.get(name, ()) if not r["answered"]]
            if open_rows:
                open_rows[0]["answered"] = True
                open_rows[0]["ok"] = _ok_of(ev["payload"])

    hints = []
    for ev in evs:
        text = raw_text_by_event.get(ev["event_id"])
        if not text:
            continue
        for hint in sorted(regexes):
            if not regexes[hint].search(text):
                continue
            if ev["kind"] == "tool_call":
                row = rows[ev["event_id"]]
                ok = row["ok"] if row["answered"] else None
            elif ev["kind"] == "tool_result":
                ok = _ok_of(ev["payload"])
            else:
                ok = None
            hints.append({"hint": hint, "event_id": ev["event_id"],
                          "ts": ev.get("occurred_at"), "ok": ok})
    return hints
