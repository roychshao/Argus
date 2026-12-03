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
import hashlib
import json
import re

__all__ = ["VERIFICATION_PATTERNS", "extract_markers", "skill_of",
           "derive_steps", "classify_recognition", "derive_verification",
           "derive_verifications", "CHECK_PATTERNS", "SELF_REPORT_RE"]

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


# -------------------------------------------------- derive_verifications (v2)

# v0.0.7.1 Task 2 (design C1/C6/C7, ruling R9): the evidence-closed-loop
# derivation. WHERE THE FACTS LIVE (12/03 fixtures/real/state.db probe,
# design C1): the historical tool_result RAW TWIN is the messages row whose
# `content` is structured result JSON carrying {"exit_code": N} — the plane
# the runtime `ok` normalization (runtimes/hermes.py:335 reads the
# `success` key only) is blind to: a failed pytest exits 1 with
# error=null and lands as ok=True. R9 lands the correction in the READ
# LAYER ONLY — the exit_code/status values are parsed here, never written:
# payload/contracts/ingest are zero-diff (review focus 2).
#
# SOURCE PRIORITY (design C1, binding): status (live metadata, collector
# mapper _MIRROR_KEYS) > exit_code (raw twin) > ok (payload plane) > prose.
# EVERY carrier observed on an occurrence ships as its own evidence entry,
# so a priority contradiction stays VISIBLE instead of being silenced.
#
# STRENGTH (R11/C6 — no new ids): pairing by tool_call_id (live metadata,
# or the historical twin row's call-id match) == confirmed; name-FIFO ==
# inferred; the RED->GREEN chain by command EQUALITY == confirmed, by
# candidate target similarity == inferred, cross-worker/proximity-only ==
# chain broken (red-green-incomplete). Message self-reports NEVER promote:
# self_reported rides its own record, status not_observed (brief §3).
CHECK_PATTERNS = {
    # "test" REUSES the design §5.3 pattern verbatim (one truth for the
    # test vocabulary; the hints plane stays byte-pinned by
    # test_verification_patterns_are_design_verbatim).
    "test": VERIFICATION_PATTERNS["test-observed"],
    "build": re.compile(
        r"npm (run )?build|pnpm build|yarn build|cargo build|\bmake\b"
        r"|\bgradlew?\b|\bmsbuild\b|swift build|\btsc\b"),
    "lint": re.compile(
        r"\beslint\b|\bstylelint\b|\bruff\b|\bpylint\b|\bflake8\b"
        r"|\bprettier\b|npm (run )?lint|cargo clippy|golangci-lint"),
    "review": re.compile(r"gh pr review|code[ _-]review|"
                         r"requesting-code-review"),
}

# live-arm tool statuses (collector mapper: the docs §Tool Lifecycle
# vocabulary ok|error|blocked|cancelled mirrored into event metadata).
# blocked/cancelled answer "the run did not complete" — that is NOT a
# pass and NOT an observed failure verdict -> not_observed (措辭法).
_STATUS_VERDICT = {"ok": "passed", "error": "failed",
                   "blocked": "not_observed", "cancelled": "not_observed"}

# self-report surface: an assistant message CLAIMING the tests passed.
# Never a verification — it only ever produces a self_reported record
# when the run carries NO test-outcome evidence at all (brief §3).
SELF_REPORT_RE = re.compile(
    r"tests?\s+(?:all\s+)?pass(?:ed)?|all\s+tests?\s+(?:all\s+)?pass(?:ed)?"
    r"|all\s+green|測試(?:全部)?通過|所有測試(?:全部|均已|已)?通過",
    re.IGNORECASE)

#: a chain's change evidence: artifact paths that look like source/config
#: files (docs/markdown deliberately EXCLUDED — a note edit is not a
#: red->green fix carrier; recorded design-space decision).
_CODE_EXT_RE = re.compile(
    r"\.(?:py|js|jsx|ts|tsx|rs|go|java|c|cc|cpp|h|hpp|rb|sh|swift|kt|php"
    r"|toml|ya?ml|json)$", re.IGNORECASE)

#: test-target tokens a command names (files under a tests/spec dir, or
#: source/test files named directly) — candidate similarity for chains
#: whose commands drift by flags (-x, -q): strength inferred, never equal.
_TARGET_RE = re.compile(
    r"(?:^|\s)(?P<p>[\w./@+-]*/(?:test_|tests?/|spec_|conftest)[\w./@+-]*"
    r"|[\w./@+-]*[/\\](?:tests?|spec)[\\/\w.-]*"
    r"|[\w./@+-]+\.(?:py|js|jsx|ts|tsx|rs|go|java|rb))(?=\s|$)",
    re.IGNORECASE)

# statuses whose occurrence counts toward the chain scan (carriers list
# non-empty means the call was answered by a result event)
_ANSWERED = ("passed", "failed")


def _twin_of(text):
    """json.loads the sweep text — NEVER a regex over prose for the
    structured carriers (design C1; the 12/03 probe showed the twin is the
    JSON carrier). Non-JSON or non-object twin -> None (absence)."""
    if not isinstance(text, str) or not text:
        return None
    try:
        obj = json.loads(text)
    except (ValueError, TypeError, RecursionError):
        return None
    return obj if isinstance(obj, dict) else None


def _entry_command(obj):
    if isinstance(obj, dict):
        cmd = obj.get("command")
        if isinstance(cmd, str) and cmd:
            return cmd
    return None


def _call_command(ev, twin):
    """The command string of a tool_call, evidence-first: the twin's
    structured carrier (row: tool_calls[].function.arguments;
    event-shape: payload.args_excerpt JSON), falling back to the canonical
    payload's parseable args_excerpt. None when no structured command
    exists — such a call is NOT a verification candidate (不抽不猜: prose
    mentions stay hints territory, never records)."""
    payload = ev.get("payload") or {}
    name = str(payload.get("name", ""))
    if twin is not None and _is_row(twin) and "tool_calls" in twin:
        try:
            calls = json.loads(twin["tool_calls"]) \
                if isinstance(twin["tool_calls"], str) else twin["tool_calls"]
        except (ValueError, TypeError):
            calls = None
        if isinstance(calls, list):
            for entry in calls:
                if not isinstance(entry, dict):
                    continue
                fn = entry.get("function")
                if not isinstance(fn, dict) or fn.get("name") != name:
                    continue
                args = fn.get("arguments")
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except (ValueError, TypeError):
                        args = None
                cmd = _entry_command(args)
                if cmd:
                    return cmd
        return None
    if twin is not None and "payload" in twin and isinstance(twin["payload"],
                                                            dict):
        cmd = _entry_command(_parse_jsonish(twin["payload"].get(
            "args_excerpt")))
        if cmd:
            return cmd
    return _entry_command(_parse_jsonish(payload.get("args_excerpt")))


def _is_row(d):
    return "role" in d or "tool_calls" in d or "tool_call_id" in d


def _parse_jsonish(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value:
        try:
            obj = json.loads(value)
        except (ValueError, TypeError, RecursionError):
            return None
        return obj if isinstance(obj, dict) else None
    return None


def _call_twin_ids(twin):
    """tool_call ids the row twin names for this call's tool (historical
    arm's CONFIRMED pairing key, C6): entry ids of matching function.name.
    Event-shape/default twin -> empty (FIFO stays inferred)."""
    ids = set()
    if twin is None or not _is_row(twin) or "tool_calls" not in twin:
        return ids
    try:
        calls = json.loads(twin["tool_calls"]) \
            if isinstance(twin["tool_calls"], str) else twin["tool_calls"]
    except (ValueError, TypeError):
        return ids
    if isinstance(calls, list):
        for entry in calls:
            if isinstance(entry, dict) and entry.get("id") is not None:
                ids.add(str(entry["id"]))
    return ids


def _result_exit_code(twin):
    """The structured exit code of a tool_result twin (R9 carrier), or
    None when the twin carries none. int-typed ONLY (a null/str is absence;
    bool is never an exit code)."""
    if twin is None:
        return None
    dicts = [twin]
    if "payload" in twin and isinstance(twin["payload"], dict):
        dicts.append(twin["payload"])
    for d in dicts:
        ec = d.get("exit_code")
        if isinstance(ec, int) and not isinstance(ec, bool):
            return ec
        for key in ("content", "result"):
            inner = _parse_jsonish(d.get(key))
            if inner is not None:
                ec = inner.get("exit_code")
                if isinstance(ec, int) and not isinstance(ec, bool):
                    return ec
    return None


def _result_twin_id(twin):
    """The tool_call_id a result row answers (historical arm's own half of
    the confirmed pairing key)."""
    if twin is None or not _is_row(twin):
        return None
    tid = twin.get("tool_call_id")
    return str(tid) if tid is not None else None


def _occurrence_carriers(ev, twin, meta):
    """Every outcome carrier of ONE paired tool_result, priority-ordered
    (status > exit_code > ok). Each carrier: (source, verdict, exit_code).
    An answered result with NO usable carrier yields [] -> the occurrence
    keeps status not_observed (缺資料 != pass AND != fail)."""
    carriers = []
    s = meta.get("status")
    if isinstance(s, str) and s.lower() in _STATUS_VERDICT:
        carriers.append(("status", _STATUS_VERDICT[s.lower()], None))
    ec = _result_exit_code(twin)
    if ec is not None:
        carriers.append(("exit_code", "passed" if ec == 0 else "failed",
                         ec))
    payload = ev.get("payload") or {}
    if payload.get("ok") is not None:
        carriers.append(("ok", "passed" if bool(payload["ok"]) else
                         "failed", None))
    return carriers


def _pair_stream(sevs, twin_of, meta_of, tool_name):
    """tool_call -> tool_result pairing for ONE worker stream (streams
    never cross — the _pair_tool_calls discipline): pass A pairs by
    tool_call_id (metadata first, twin row id second) -> strength
    confirmed; pass B pairs the remainder by name-FIFO (== _tool_rows,
    query.py:169) -> strength inferred. Returns calls in seq order with
    {call, result|None, strength}."""
    out = []
    open_by_id: dict[str, list] = {}
    open_by_name: dict[str, list] = {}
    for ev in sevs:
        kind = ev["kind"]
        if kind == "tool_call":
            slot = {"call": ev, "result": None, "strength": "inferred",
                    "paired": False}
            out.append(slot)
            meta = meta_of(ev)
            tid = meta.get("tool_call_id")
            ids = {str(tid)} if isinstance(tid, str) and tid else set()
            ids |= _call_twin_ids(twin_of(ev))
            for key in ids:
                open_by_id.setdefault(key, []).append(slot)
            open_by_name.setdefault(str(
                (ev.get("payload") or {}).get("name", "")), []).append(slot)
        elif kind == "tool_result":
            rid = None
            meta = meta_of(ev)
            tid = meta.get("tool_call_id")
            if isinstance(tid, str) and tid:
                rid = tid
            else:
                rid = _result_twin_id(twin_of(ev))
            slot = None
            if rid is not None:
                for cand in open_by_id.get(rid, ()):
                    if not cand["paired"]:
                        slot = cand
                        break
            if slot is not None:
                slot["result"] = ev
                slot["strength"] = "confirmed"
                slot["paired"] = True
            else:
                name = str((ev.get("payload") or {}).get("name", ""))
                for cand in open_by_name.get(name, ()):
                    if not cand["paired"]:
                        cand["result"] = ev
                        cand["paired"] = True
                        break
    return out


def _code_artifacts(evs, root):
    """Artifact events whose path looks like code — the chain's change
    evidence carrier. (path, seq, event_id, worker) tuples, seq order."""
    out = []
    for ev in _seq_sorted(evs):
        if ev["kind"] != "artifact":
            continue
        path = (ev.get("payload") or {}).get("path")
        if isinstance(path, str) and path and _CODE_EXT_RE.search(path):
            out.append({"path": path, "seq": ev["seq"],
                        "event_id": ev["event_id"],
                        "worker": str(ev["trace"].get("worker_id") or root)})
    return out


def _target_tokens(command):
    if not command:
        return set()
    return {m.group(0).strip().lower()
            for m in _TARGET_RE.finditer(command) if m.group(0).strip()}


def _ver_id(run, check, command):
    key = f"{run}|{check}|{command if command is not None else '#self-reported'}"
    return "ver-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def derive_verifications(events, raw_sweep, meta_sweep):
    """Verification derivation v2 (brief §3 / design C1+C6, ruling R9) for
    ONE run — a pure query-time view like steps/hints (never stored, never
    part of a revision). Inputs are PLAIN DATA: canonical event dicts, the
    event_id -> raw-twin-text sweep the caller ALREADY makes for markers
    and hints (zero second raw read — the review red-flag), and the
    event_id -> canonical metadata map.

    One Verification record per (check class, command) observed in the
    run's tool_call/tool_result streams, seq-first-occurrence order, plus
    (only when the run carries NO test-outcome evidence at all) a single
    self_reported record from assistant prose. Fields:

      id/check/status/tool/command, evidence[] (every observation: the
      prose command entry + one entry per outcome carrier, each with the
      event_id, source, structured exit_code value where that IS the
      source, link strength and the raw_ref hop), links{step(T3)/
      artifacts}, tdd{cycle, red, green, strength}.

    Status semantics (§3 vocabulary): passed/failed need traceable outcome
    evidence; not_observed == absence (command-only, timeout, cancelled);
    partial == mixed outcomes whose red->green fix chain was NOT observed;
    not_applicable is never derived in this version (needs requirement
    knowledge the event plane does not carry — recorded decision).
    """
    evs = _seq_sorted(events)
    if not evs:
        return []
    root = str(evs[0]["trace"]["run_id"])

    def twin_of(ev):
        return _twin_of(raw_sweep.get(ev["event_id"]))

    def meta_of(ev):
        meta = meta_sweep.get(ev["event_id"])
        return meta if isinstance(meta, dict) else {}

    # worker streams (pairing NEVER crosses streams)
    streams: dict[str, list] = {}
    for ev in evs:
        wid = str(ev["trace"].get("worker_id") or root)
        streams.setdefault(wid, []).append(ev)

    artifacts = _code_artifacts(evs, root)
    occurrences = []      # every check-candidate observation, seq order
    for wid in sorted(streams, key=lambda w: streams[w][0]["seq"]):
        for slot in _pair_stream(streams[wid], twin_of, meta_of, wid):
            call = slot["call"]
            cmd = _call_command(call, twin_of(call))
            if cmd is None:
                continue        # no structured command: never a record
            checks = [c for c in ("build", "lint", "review", "test")
                      if CHECK_PATTERNS[c].search(cmd)]
            for check in checks:
                result = slot["result"]
                carriers, r_ev = [], None
                if result is not None:
                    r_ev = result
                    carriers = _occurrence_carriers(result, twin_of(result),
                                                    meta_of(result))
                occurrences.append({
                    "check": check, "command": cmd, "worker": wid,
                    "call": call, "result": r_ev, "carriers": carriers,
                    "strength": slot["strength"], "seq": call["seq"],
                    "verdict": carriers[0][1] if carriers else None,
                    "verdict_event": (r_ev["event_id"] if carriers
                                      else call["event_id"]),
                })

    # ---- group by (check, command): one record per verification target
    groups: dict[tuple, list] = {}
    for occ in occurrences:
        groups.setdefault((occ["check"], occ["command"]), []).append(occ)

    failed_pool = [o for o in occurrences if o["verdict"] == "failed"]
    records = []
    for key in sorted(groups, key=lambda k: min(o["seq"]
                                                for o in groups[k])):
        check, cmd = key
        occs = groups[key]
        evidence = []
        for occ in occs:
            evidence.append({"event_id": occ["call"]["event_id"],
                             "source": "prose", "exit_code": None,
                             "strength": "confirmed",
                             "raw_ref": occ["call"]["source"]["raw_ref"],
                             "ts": occ["call"].get("occurred_at")})
            for src, _v, ec in occ["carriers"]:
                evidence.append({"event_id": occ["result"]["event_id"],
                                "source": src, "exit_code": ec,
                                "strength": occ["strength"],
                                "raw_ref": occ["result"]["source"]["raw_ref"],
                                "ts": occ["result"].get("occurred_at")})
        answered = [o for o in occs if o["carriers"]]
        status_occ = answered[-1] if answered else None
        status = status_occ["verdict"] if status_occ else "not_observed"
        mixed = (any(o["verdict"] == "passed" for o in occs)
                 and any(o["verdict"] == "failed" for o in occs))

        tdd = {"cycle": "none", "red": None, "green": None,
               "strength": "confirmed"}
        links_artifacts = []
        if status_occ is not None and status_occ["verdict"] == "passed":
            green = status_occ
            same_w = [o for o in occs if o["verdict"] == "failed"
                      and o["worker"] == green["worker"]
                      and o["seq"] < green["seq"]]
            similar = []
            if not same_w:
                g_tokens = _target_tokens(cmd)
                similar = [o for o in failed_pool
                           if o["worker"] == green["worker"]
                           and o["seq"] < green["seq"]
                           and not any(o is x for x in occs)
                           and g_tokens
                           and g_tokens & _target_tokens(o["command"])]
            cross = [] if (same_w or similar) else [
                o for o in failed_pool
                if o["seq"] < green["seq"]
                and (o["command"] == cmd
                     or (_target_tokens(cmd)
                         & _target_tokens(o["command"])))]
            red = max(same_w or similar or cross, key=lambda o: o["seq"]) \
                if (same_w or similar or cross) else None
            if red is None:
                tdd = {"cycle": "green-only", "red": None,
                       "green": green["verdict_event"],
                       "strength": "confirmed"}
            else:
                between = [a for a in artifacts
                           if red["seq"] < a["seq"] < green["seq"]]
                same_stream = red["worker"] == green["worker"]
                if between and same_stream:
                    # chain complete; equality confirmed, similarity inferred
                    cycle = "red-green"
                    strength = "confirmed" if red in same_w else "inferred"
                else:
                    # chain broken (no change evidence, or a foreign worker):
                    # never a red-green claim — incomplete + inferred
                    cycle = "red-green-incomplete"
                    strength = "inferred"
                if between:
                    links_artifacts = [
                        {"event_id": a["event_id"], "path": a["path"],
                         "strength": "inferred"} for a in between]
                tdd = {"cycle": cycle, "red": red["verdict_event"],
                       "green": green["verdict_event"],
                       "strength": strength}
                if cycle != "red-green" and mixed:
                    status = "partial"
        elif status_occ is not None and status_occ["verdict"] == "failed":
            tdd["red"] = status_occ["verdict_event"]
        records.append({
            "id": _ver_id(root, check, cmd),
            "check": check, "status": status, "self_reported": False,
            "tool": str((occs[0]["call"].get("payload") or {}).get(
                "name", "")) or None,
            "command": cmd,
            "evidence": evidence,
            "links": {"step": None, "artifacts": links_artifacts},
            "tdd": tdd,
        })

    # ---- self-reported prose claims: a SEPARATE never-promoted record,
    # and only when the run carries NO test-outcome evidence at all.
    has_test_evidence = any(r["check"] == "test"
                            and any(e["source"] in ("status", "exit_code",
                                                    "ok")
                                    for e in r["evidence"])
                            for r in records)
    if not has_test_evidence:
        claims = []
        for ev in evs:
            if ev["kind"] != "message":
                continue
            payload = ev.get("payload") or {}
            if payload.get("role") != "assistant":
                continue
            twin = twin_of(ev)
            text = None
            if twin is not None and _is_row(twin) and "payload" not in twin:
                text = twin.get("content")
            elif twin is not None and isinstance(twin.get("payload"), dict):
                text = twin["payload"].get("text")
            text = text if isinstance(text, str) else payload.get("text")
            if isinstance(text, str) and SELF_REPORT_RE.search(text):
                claims.append(ev)
        if claims:
            records.append({
                "id": _ver_id(root, "test", None),
                "check": "test", "status": "not_observed",
                "self_reported": True, "tool": None, "command": None,
                "evidence": [{"event_id": ev["event_id"], "source": "prose",
                              "exit_code": None, "strength": "inferred",
                              "raw_ref": ev["source"]["raw_ref"],
                              "ts": ev.get("occurred_at")}
                             for ev in claims],
                "links": {"step": None, "artifacts": []},
                "tdd": {"cycle": "none", "red": None, "green": None,
                        "strength": "inferred"},
            })
    return records
