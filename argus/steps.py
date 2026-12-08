"""argus/steps.py — pure query-time derivation of methodology steps (§5.2)
and verification hints (§5.3), plus the recognition decision ladder (§5.4).

v0.0.6 Task 1 (design 2026-12-02-argus-v006-design.md). This module lives
OUTSIDE argus/backend/ and imports no I/O. v0.0.7.1 T3 (ruling R15) adds ONE
pure-data crossing: argus/check_grammars.py — the registered check-summary
grammar table. Tool names live THERE, never here: every input (canonical
event dicts, per-event marker lists, raw full texts, the workflow and
skill-step descriptor tables) still arrives as plain data from the caller
(query.py feeds it at RunDetail assembly time; steps/hints/verifications/
relations inputs are never stored, never part of a revision — replay-stable
derived views, builder-check #6 ruling).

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
from collections.abc import Mapping

from .check_grammars import (CHECK_COMMAND_CLASSES, CHECK_SUMMARY_GRAMMARS,
                             CORPUS_SEAM, FAILURE_SUMMARY_RE, GIT_COMMIT_PROBE,
                             NOT_OBSERVED_BASIS, TEST_OBSERVED_PATTERN)
from . import evidence_grammar as _ev
# v0.0.10 M2 (contracts §20): the evidence-row resolution for a
# METHODOLOGY lives at ONE adaptation point — _evidence_view below, the
# single shipped-code read of the live profile table
# (argus.profiles.PROFILES — the very object the registry's 6th slice
# merges into). The derivation iterates profile ROWS; source vocabulary
# law R15 holds: no methodology name appears in this module.
from . import profiles as _profiles

__all__ = ["VERIFICATION_PATTERNS", "extract_markers", "skill_of",
           "derive_steps", "classify_recognition", "derive_verification",
           "derive_verifications", "derive_step_layers", "CHECK_PATTERNS",
           "SELF_REPORT_RE", "derive_sdd_evidence", "evidence_plane_open"]

# design §5.3, verbatim — the verification-hint regexes. v0.0.10 M7
# (DEBT.md pool 4): the TEST-OBSERVED runner vocabulary MOVED VERBATIM to
# its single global-policy home, argus/check_grammars.TEST_OBSERVED_PATTERN
# (owner ruling 12/07: test-execution recognition stays language-axis
# GLOBAL, profiles may only reference it) — this compiles the reference,
# byte-identical. The VCS vocabulary is not test recognition and keeps
# its design §5.3 home here. Scanned against RAW FULL TEXT (never an
# excerpt — the caps are this pipeline's registered false-negative
# source, §Full-Text), same discipline as the fingerprint channel.
VERIFICATION_PATTERNS = {
    "test-observed": re.compile(TEST_OBSERVED_PATTERN),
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
        # F-T1-R1 carry (ledger: caller-side sets make this unreachable
        # today, dedup is the one-line honesty nail): duplicates are the
        # SAME adapter observed twice, never a conflict.
        if conflicts is not None and len(set(conflicts)) > 1:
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
# SOURCE LAW (RULING R14' — controller 12/03 supersedes the R14/R9
# precedence sentence; owner brief §3 「執行 test 命令不代表測試通過」):
# THREE tiers, in order —
#   (1) a structured exit_code != 0 on the SAME result twin -> failed
#       (single-direction; pytest exit 5 「no tests collected」 included);
#   (2) live hook status == "error" (or an explicit ok=False) -> failed;
#       top priority UNCHANGED (no contradiction against tier 1 exists);
#   (3) exit_code == 0 and/or status "ok" establish EXECUTION COMPLETED
#       only: `passed` additionally requires a registered check-grammar
#       summary hit (R15 — argus/check_grammars.py rows; the derivation
#       iterates the table, zero tool names here), else the record is
#       not_observed with basis 「命令正常結束，結果未觀察到」.
# EVERY carrier observed on an occurrence still ships as its own evidence
# entry (plus a "summary" entry when a grammar row answered), so a tier
# contradiction stays VISIBLE instead of being silenced. Structured result
# fields (exit_code / success / status keys ANYWHERE in the twin JSON) are
# read by the schema probe below — not by tool-name regex (R15(1)).
#
# STRENGTH (R11/C6 — no new ids): pairing by tool_call_id (live metadata,
# or the historical twin row's call-id match) == confirmed; name-FIFO ==
# inferred; the RED->GREEN chain by command EQUALITY == confirmed, by
# candidate target similarity == inferred, cross-worker/proximity-only ==
# chain broken (red-green-incomplete). Message self-reports NEVER promote:
# self_reported rides its own record, status not_observed (brief §3).
CHECK_PATTERNS = {
    # F-T3-R2 carry (v0.0.7.1 T5): the TOOL VOCABULARY moved to the
    # registry module — argus/check_grammars.CHECK_COMMAND_CLASSES (R15
    # placement law: derivation code carries zero framework names, data
    # decides). "test" is the design §5.3 hints-plane pattern SUPERSET by
    # this construction (the hints plane stays byte-pinned by
    # test_verification_patterns_are_design_verbatim); the registry's
    # "test" value is ONLY the increment (`go test`, R15 reachability for
    # the registered go grammar row — classification breadth, the hints
    # layer untouched).
    "test": re.compile(VERIFICATION_PATTERNS["test-observed"].pattern
                       + "|" + CHECK_COMMAND_CLASSES["test"]),
    "build": re.compile(CHECK_COMMAND_CLASSES["build"]),
    "lint": re.compile(CHECK_COMMAND_CLASSES["lint"]),
    "review": re.compile(CHECK_COMMAND_CLASSES["review"]),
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


def _twin_facts(twin, _depth=0):
    """R15(1) SCHEMA PROBE: the structured result facts the SOURCE itself
    provides anywhere inside the raw twin JSON — the first int `exit_code`
    (int-typed ONLY: null/str is absence, bool never an exit code), the
    first boolean `success`, the first in-vocabulary string `status` —
    recursing through dict values and JSON-string payloads (the twin's
    content field verbatim). No tool names: this reads KEYS, not products
    (R14' carrier law, design C1). Depth-capped (hostile nesting guard)."""
    facts = {"exit_code": None, "success": None, "status": None}
    if _depth > 6:
        return facts

    def walk(obj, depth=0):
        if depth > 6:
            return
        if isinstance(obj, str) and obj[:1] in "{[":
            obj = _parse_jsonish(obj) or _load_any(obj)
        if isinstance(obj, dict):
            if facts["exit_code"] is None:
                ec = obj.get("exit_code")
                if isinstance(ec, int) and not isinstance(ec, bool):
                    facts["exit_code"] = ec
            if facts["success"] is None:
                s = obj.get("success")
                if isinstance(s, bool):
                    facts["success"] = s
            if facts["status"] is None:
                st = obj.get("status")
                if isinstance(st, str) and st.lower() in _STATUS_VERDICT:
                    facts["status"] = st.lower()
            for v in obj.values():
                walk(v, depth + 1)
        elif isinstance(obj, list):
            for v in obj:
                walk(v, depth + 1)

    walk(twin)
    return facts


def _load_any(text):
    """json.loads for list-shaped nested strings too (_parse_jsonish is
    dict-only by design; the probe must see arrays)."""
    try:
        return json.loads(text)
    except (ValueError, TypeError, RecursionError):
        return None


def _result_exit_code(twin):
    """The structured exit code of a tool_result twin (R9 carrier), or
    None when the twin carries none — the schema probe, ONE read face."""
    return _twin_facts(twin)["exit_code"]


def _result_twin_id(twin):
    """The tool_call_id a result row answers (historical arm's own half of
    the confirmed pairing key)."""
    if twin is None or not _is_row(twin):
        return None
    tid = twin.get("tool_call_id")
    return str(tid) if tid is not None else None


def _occurrence_carriers(ev, twin, meta):
    """Every outcome carrier of ONE paired tool_result. Enumeration only
    — the R14' VERDICT law lives in _outcome_verdict, not in list order.
    Carriers come from three planes: the live metadata status, the twin's
    SCHEMA-PROBED structured facts (exit_code/success/status keys
    anywhere, R15(1)), and the canonical payload's ok. Each carrier:
    (source, verdict, exit_code). An answered result with NO usable
    carrier yields [] -> the occurrence keeps status not_observed
    (缺資料 != pass AND != fail)."""
    carriers = []
    seen = set()

    def push(source, verdict, exit_code):
        if source in seen:
            return          # one entry per plane: twin+payload echoes dedup
        seen.add(source)
        carriers.append((source, verdict, exit_code))

    s = meta.get("status")
    if isinstance(s, str) and s.lower() in _STATUS_VERDICT:
        push("status", _STATUS_VERDICT[s.lower()], None)
    facts = _twin_facts(twin)
    if facts["status"] is not None:
        push("status", _STATUS_VERDICT[facts["status"]], None)
    if facts["exit_code"] is not None:
        ec = facts["exit_code"]
        push("exit_code", "passed" if ec == 0 else "failed", ec)
    payload = ev.get("payload") or {}
    if payload.get("ok") is not None:
        push("ok", "passed" if bool(payload["ok"]) else "failed", None)
    elif facts["success"] is not None:
        push("ok", "passed" if facts["success"] else "failed", None)
    return carriers


def _outcome_verdict(carriers, check, command, twin_text, twin=None):
    """R14' THREE-TIER status law (owner brief §3 「執行 test 命令不代表
    測試通過」; the R14 precedence clause as STEERED 12/03, grammars per
    R15). Returns (verdict | None, basis | None, summary_observed):

      tier 1: a structured exit_code != 0 -> failed (single-direction;
              exit 5 「no tests collected」 included);
      tier 2: status "error" / ok False -> failed (top priority kept);
      tier 3: exit_code == 0 and/or status "ok" == execution COMPLETED —
              passed ONLY on a registered check-grammar summary hit over
              the observation corpus (command + FULL twin text; the
              derivation iterates the table, zero tool names here),
              else not_observed + the honest basis string.

    A blocked/cancelled status answers "the run did not complete":
    not_observed, NO basis (that tier-3 wording would misattribute it).
    No carrier at all -> (None, None, False): unanswered occurrence."""
    for src, verdict, ec in carriers:
        if src == "exit_code" and ec != 0:
            return "failed", None, False                # tier 1
    blocked = any(s == "status" and v == "not_observed"
                  for s, v, _e in carriers)
    if blocked and not any(v == "failed" and s != "ok"
                           for s, v, _e in carriers):
        # blocked/cancelled answers the TOOL run (the mapper derives the
        # payload ok=False FROM the same status) — one fact, never two
        # verdicts: non-completion, no tier-3 basis claim.
        return "not_observed", None, False
    for src, verdict, _ec in carriers:
        if verdict == "failed":
            return "failed", None, False                # tier 2
    completed = any(v == "passed" for _s, v, _e in carriers)
    if not completed:
        return (None, None, False)
    if _grammar_promotes(check, command, twin_text, twin):   # tier 3, R15
        return "passed", None, True
    return "not_observed", NOT_OBSERVED_BASIS, False


def _twin_strings(twin, _depth=0, _out=None):
    """Every STRING value inside the twin JSON (nested JSON strings are
    parsed and recursed — the go/cargo summaries live one plane deeper
    than the twin text). Pure schema walk; corpus fuel only."""
    if _out is None:
        _out = []
    if _depth > 6:
        return _out
    if isinstance(twin, str) and twin[:1] in "{[":
        twin = _parse_jsonish(twin) or _load_any(twin)
    if isinstance(twin, dict):
        for v in twin.values():
            _twin_strings(v, _depth + 1, _out)
    elif isinstance(twin, list):
        for v in twin:
            _twin_strings(v, _depth + 1, _out)
    elif isinstance(twin, str):
        _out.append(twin)
    return _out


def _grammar_promotes(check, command, twin_text, twin=None):
    """Registered-grammar upgrade (R15): iterate CHECK_SUMMARY_GRAMMARS
    rows for this check class over the OBSERVATION CORPUS — structured
    command + the FULL raw-twin text + every string value the twin JSON
    carries one plane deeper (the same single sweep, no new read;
    escaping ladders tolerated by construction). A
    requires_zero_failure row only counts while the generic NONZERO
    failure vocabulary stays silent. Zero tool names by construction:
    the knowledge lives in the table.

    v0.0.10 M8 costume gate (v0.0.8.1 mask family, owner law F-A1/A2/
    B5 — the SAME _mask_shell_text view the write/append channels
    search): the rows match against the masked-command corpus — the
    command plane is seen as shell SYNTAX (quoted regions, heredoc
    bodies and comment text blanked), with the planes joined by the
    registry's CORPUS_SEAM so a row can scope a token to the command
    corpora agree on ordinary commands (the mask is the identity when
    no quoted region, heredoc body or comment exists); on costumed
    commands the M8 strengthening applies to EVERY row: words in shell
    costume declare nothing (F-A1/A2/B5). The failure guard KEEPS the
    pre-M8 raw corpus (byte-identical contradiction semantics: costumed
    failure prose still blocks — under-declaring stays safe)."""
    strings = "\n".join(_twin_strings(twin))
    corpus = ((command or "") + "\n" + (twin_text or "")
              + "\n" + strings)
    view = (_ev._mask_shell_text(command or "") if command else ""
            ) + CORPUS_SEAM + (twin_text or "") + CORPUS_SEAM + strings
    for row in CHECK_SUMMARY_GRAMMARS:
        if row["check"] != check:
            continue
        try:
            hit = re.search(row["pattern"], view)
        except re.error:          # an invalid registered row: honest miss
            continue
        if not hit:
            continue
        if row["requires_zero_failure"] and FAILURE_SUMMARY_RE.search(
                corpus):
            continue
        return True
    return False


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


# ------------------------------------------------ derive_step_layers (T3)

#: Canonical-kind vocabulary behind the descriptor evidence CLASSES
#: (adapter EVIDENCE_CLASSES): a class names WHAT KIND of event could
#: evidence a step — never that it was observed. `declared` (config
#: evidence, never a step cites it today) and the command-probe classes
#: are handled beside this table.
_STEP_CLASS_KINDS = {
    "tool-call": frozenset({"tool_call"}),
    "tool-result": frozenset({"tool_result"}),
    "artifact": frozenset({"artifact"}),
    "message": frozenset({"message"}),
    "status": frozenset({"run_status", "worker_status"}),
    "delegation": frozenset({"worker_spawned"}),
    "declared": frozenset(),          # config channel: no event proves it
}


def derive_step_layers(events, steps_view, skill_steps, markers_by_event,
                       command_probes=None, raw_sweep=None):
    """Step-level projection (v0.0.7.1 T3, brief §1 Stage→Step→Activity;
    design C9): render each phase row's skills' DESCRIPTOR step rows
    (`skill_steps`: the adapter's step table arriving as plain data
    via the registry crossing — this function holds no methodology
    knowledge, ADR-0003) into a
    nested `steps` list inside each phase row. Stage rows keep their
    v0.0.6 shape untouched — `steps` is the ONE additive key (byte-compat
    discipline: existing four keys identical, order_notes identical).

    Step status law mirrors §5.2 (F-T1-R1 fold) with the T3 evidence gate
    on top — statuses are EVENT-derived ONLY:
      * `observable: False`  -> unobserved, evidence [] (a step that is
        internal by definition NEVER gets an invented status);
      * zero evidence events -> unobserved (marker/fingerprint 數量 !=
        完成數: a skill invoked is not every step of it observed);
      * done  == run ended (run_status ∈ {done,failed}) AND every owning
        worker's latest status done AND EVERY cited evidence class of the
        step has >=1 observed event — never done without evidence events;
      * any owner failed -> failed; any running -> running;
      * everything else (partial classes, interrupted, no end) -> unknown.

    Evidence windows: an instance's own worker stream, from the instance
    seq to the next instance seq in that stream (the marker locates the
    span; repeats of a skill union their windows — retry/rework stays
    listed, never merged). `command_probes` maps the two command-side
    classes (test-run, git-commit) to regexes matched against the call's
    STRUCTURED command (twin-first, same carriers as the verification
    derivation) — data in, zero tool names here.
    """
    if steps_view is None or not isinstance(skill_steps, Mapping):
        # v0.0.10 M7 (DEBT.md pool 2): Mapping, not dict — the derived
        # registry face now contributes the profile's §20 FROZEN VIEW
        # (a MappingProxyType over the same rows; read-only input, same
        # degradation law: a non-mapping stays the stage-direct view).
        return steps_view
    evs = _seq_sorted(events)
    root = str(evs[0]["trace"]["run_id"]) if evs else ""

    def twin_of(ev):
        return _twin_of((raw_sweep or {}).get(ev["event_id"]))

    probes = dict(command_probes or {})
    if probes.get("test-run") is None:
        probes["test-run"] = VERIFICATION_PATTERNS["test-observed"]
    if probes.get("git-commit") is None:
        probes["git-commit"] = GIT_COMMIT_PROBE

    def wid_of(ev):
        return str(ev["trace"].get("worker_id") or root)

    # next instance seq per worker stream (window end, exclusive)
    inst_seqs: dict[str, list[int]] = {}
    for phase in steps_view.get("phases", ()):
        for inst in phase.get("instances", ()):
            inst_seqs.setdefault(inst["worker_id"], []).append(inst["seq"])
    for seqs in inst_seqs.values():
        seqs.sort()

    def window_events(worker, start):
        # STRICTLY after the marker event: the invocation LOCATES the
        # window (marker 只定位), the activity evidence is what follows
        # — the skill_view call itself never self-evidences its steps.
        # v0.0.11 A3 SEAM (plan §1-A3 ④ / §1-A4): this legacy per-instance
        # window machinery is ALSO the class-hit semantics
        # argus/deviations.py's TableObserver mirrors over the schema-
        # spec §2 windows. A4 retires the chain into the sequence engine's
        # built-in rows (X1 no-second-engine law) — do NOT fork this body
        # in A3; consume it through the observer protocol instead.
        nxt = [s for s in inst_seqs.get(worker, ()) if s > start]
        end = nxt[0] if nxt else None
        return [ev for ev in evs if wid_of(ev) == worker
                and ev["seq"] > start
                and (end is None or ev["seq"] < end)]

    def latest_status(worker):
        kind = "run_status" if worker == root else "worker_status"
        last = None
        for ev in evs:
            if ev["kind"] == kind and wid_of(ev) == worker:
                last = _project_status_local(ev["payload"].get("status"))
        return last

    run_latest = None
    for ev in evs:
        if ev["kind"] == "run_status":
            run_latest = _project_status_local(ev["payload"].get("status"))

    def class_hits(cls, stream_events, skill):
        if cls == "skill-marker":
            # An invoke-another-skill step is evidenced by a DIFFERENT
            # skill's marker landing in the window — the step's OWN
            # invocation marker never self-evidences it (marker 數量 !=
            # 完成數, brief §1).
            return [ev for ev in stream_events
                    if any(skill_of(m) != skill
                           for m in markers_by_event.get(ev["event_id"], ()))]
        kinds = _STEP_CLASS_KINDS.get(cls)
        if kinds is not None:
            return [ev for ev in stream_events if ev["kind"] in kinds]
        probe = probes.get(cls)
        if probe is None:
            return []            # unknown class name: observable-absence
        return [ev for ev in stream_events
                if ev["kind"] == "tool_call" and probe.search(
                    _call_command(ev, twin_of(ev)) or "")]

    out_phases = []
    for phase in steps_view.get("phases", ()):
        rows = []
        seen_skills = []
        for inst in phase.get("instances", ()):
            if inst["skill"] not in seen_skills:
                seen_skills.append(inst["skill"])
        for skill in seen_skills:
            table = skill_steps.get(skill)
            if not table:
                continue     # stage-direct (no descriptor rows): never
                #             invented — the phase row simply carries none
            insts = [i for i in phase.get("instances", ())
                     if i["skill"] == skill]
            owners = {i["worker_id"] for i in insts}
            sts = [latest_status(w) for w in owners]
            for row in table:
                stream = [ev for i in insts
                          for ev in window_events(i["worker_id"], i["seq"])]
                by_class = {cls: class_hits(cls, stream, skill)
                            for cls in row["evidence"]}
                ev_ids = sorted({ev["event_id"] for hits in
                                 by_class.values() for ev in hits},
                                key=lambda eid: next(
                                    e["seq"] for e in evs
                                    if e["event_id"] == eid))
                if not row["observable"]:
                    status = "unobserved"
                elif not ev_ids:
                    status = "unobserved"        # nothing observed —
                    #                               never an invented state
                else:
                    classes_ok = all(hits for hits in by_class.values())
                    if (run_latest in _RUN_END and sts
                            and all(s == "done" for s in sts)
                            and classes_ok):
                        status = "done"          # never without evidence
                    elif "failed" in sts:
                        status = "failed"
                    elif "running" in sts:
                        status = "running"
                    elif classes_ok and run_latest in _RUN_END:
                        status = "unknown"       # owners unfinished
                    else:
                        status = "unknown"
                rows.append({"step_id": row["step_id"], "title": row["title"],
                             "status": status, "evidence": ev_ids,
                             # v0.0.7.1 T4 (brief §1): the descriptor's OWN
                             # observability fact rides every row — the UI
                             # renders observable:False as the internal-
                             # step honesty line, never an unobserved-
                             # lookalike. Data passthrough, zero logic.
                             "observable": bool(row["observable"])})
        out_phases.append(dict(phase, steps=rows))
    return dict(steps_view, phases=out_phases)


def _project_status_local(payload_status):
    """Same six->four projection table query.py/_facts uses (storage-policy
    §5), mirrored here as the pure-layer fold input — steps.py must not
    import backend code; the mapping is the contract, not the module."""
    return {"done": "done", "failed": "failed", "interrupted": "failed",
            "timed_out": "failed", "running": "running"}.get(
        payload_status, "unknown")


def derive_verifications(events, raw_sweep, meta_sweep, *,
                        attempt_trace=False):
    """Verification derivation v2 (brief §3 / design C1+C6, ruling R9) for
    ONE run — a pure query-time view like steps/hints (never stored, never
    part of a revision). Inputs are PLAIN DATA: canonical event dicts, the
    event_id -> raw-twin-text sweep the caller ALREADY makes for markers
    and hints (zero second raw read — the review red-flag), and the
    event_id -> canonical metadata map.

    v0.0.9 K1 (instruction §3, rework derivation): keyword-only
    ``attempt_trace`` — when True, EVERY per-target record gains the
    OPTIONAL key ``attempt_trace``: the record's check-candidate
    OCCURRENCES in seq order, each {seq, worker, verdict, command, check,
    tool, call_event_id, call_raw_ref, result_event_id, occurred_at} —
    the same in-memory occurrence rows the red->green chain law already
    walks, surfaced for the rework attempt-sequence re-aim
    (argus/rework.py). The parameter is keyword-only and defaults to
    False: every pre-existing call site returns byte-identical v0.0.7.1
    values (the classify_recognition ``conflicts`` precedent — 翻案只准加態
    不准改舊態判定). The self-reported prose record carries NO trace (a
    claim stream is not an attempt sequence, §3.1). NO second raw sweep:
    the trace is assembled from the slots this derivation already built.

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
                verdict, basis, summ = None, None, False
                if result is not None:
                    r_ev = result
                    r_twin = twin_of(result)
                    carriers = _occurrence_carriers(result, r_twin,
                                                    meta_of(result))
                    verdict, basis, summ = _outcome_verdict(
                        carriers, check, cmd,
                        raw_sweep.get(result["event_id"]), r_twin)
                occurrences.append({
                    "check": check, "command": cmd, "worker": wid,
                    "call": call, "result": r_ev, "carriers": carriers,
                    "strength": slot["strength"], "seq": call["seq"],
                    "verdict": verdict, "basis": basis, "summary": summ,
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
            if occ["summary"]:
                # R15: the grammar hit that carried the passed verdict is
                # itself an observation — cited on the result's twin hop.
                evidence.append({"event_id": occ["result"]["event_id"],
                                 "source": "summary", "exit_code": None,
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
        # v0.0.11 A3 SEAM (plan §1-A3 ④): the chain law below is the
        # legacy rail A4 retires into the sequence engine's built-in
        # rows (X1 no-second-engine law, rev2 §4.1 D1). A3 deviates
        # NOTHING here — argus/deviations.py consumes order facts as
        # plain (seq, verdict) occurrence data through the observer
        # protocol, so the chain body stays byte-frozen until A4.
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
            # R14' tier 3: WHY a completed run reads not_observed (grammar
            # miss); None whenever another tier answered.
            "basis": (status_occ["basis"] if status_occ is not None
                      and status == "not_observed" else None),
            "evidence": evidence,
            "links": {"step": None, "artifacts": links_artifacts},
            "tdd": tdd,
        })
        if attempt_trace:
            # K1: the SAME occurrence rows this derive already walked,
            # surfaced in seq order — the attempt sequence the rework
            # projection re-aims (no new scan, no verdict re-derivation).
            records[-1]["attempt_trace"] = [
                {"seq": occ["seq"], "worker": occ["worker"],
                 "verdict": occ["verdict"], "command": cmd, "check": check,
                 "tool": str((occ["call"].get("payload") or {}).get(
                     "name", "")) or None,
                 "call_event_id": occ["call"]["event_id"],
                 "call_raw_ref": occ["call"]["source"]["raw_ref"],
                 "result_event_id": (occ["result"]["event_id"]
                                     if occ["result"] is not None else None),
                 "occurred_at": occ["call"].get("occurred_at")}
                for occ in sorted(occs, key=lambda o: (o["seq"],
                                                       o["call"]["event_id"]))]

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
                "basis": None,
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


# ------------------------------------------------- derive_sdd_evidence (T1)

# v0.0.8.1 Task 1 (design 2026-12-05-argus-v0081 §2.2 + controller ruling
# v0081-T1): query-time SDD EVIDENCE derivation for ONE run — a pure view
# like steps/hints/verifications (never stored, never part of an
# interpretation revision — the v0.0.6 lesson 「讀 record 必失真」: the
# record plane would freeze a judgment the facts can re-derive). The
# derivation carries ZERO methodology vocabulary: every path, line,
# script and channel grammar is a row of argus/evidence_grammar.py (R15
# placement law, extended to the evidence plane).
#
# EVIDENCE LAW (design §1, owner 12/05 canonical): what an agent SAYS is
# not evidence; what a superpowers skill LANDS in a contract file is.
# Three strengths, from the fact stream alone:
#   mechanical   — registered script invoked (command face) with a GREEN
#                  result pairing (structured exit_code == 0, else the
#                  live-arm status "ok") — owner ruling 1A: a `task-done`
#                  appends its ledger line inside the script, so the
#                  call+result PAIRING is the carrier plane; no write
#                  event is invented for what the plane cannot show.
#   file-landed  — channel 1: a write-semantic tool_call on a contract
#                  path whose payload CONTENT carries a ledger-line hit;
#                  channel 2: an append command (cat/tee/printf/echo >>)
#                  whose VERBATIM bytes target a contract path AND carry a
#                  ledger-line hit (SDD convention appends ledgers by
#                  heredoc — this repo's own V-cycle ledger is the proof).
#                  Redirect to a NON-contract path declares NOTHING.
#   claim-only   — the same line grammar in assistant prose only:
#                  self_reported, rides status not_observed, NEVER
#                  promotes (ADR-0002).
# Conflict law (owner ruling 4A): claims and ledger lines render DUAL —
# both ship, graded, in seq order; no cause attribution (4A doctrine).
# Attribution law (owner ruling 2A): an observation counts in the run
# whose events carry it; this face sees only THIS run's stream.

#: strength precedence for the dedup of one line seen on several channels
_STRENGTH_RANK = {"mechanical": 2, "file-landed": 1, "claim-only": 0}

#: per-task status law, the grammar table's mapping (no vocabulary here)
TASK_STATUS = _ev.TASK_STATUS_LAW

# ------------------------------------------------- THE adaptation point ---
# contracts §20 (v0.0.10 M2): methodology-keyed evidence rows are read
# from the LIVE PROFILE TABLE at exactly ONE place — _evidence_view
# below. The legacy view (no explicit methodology — every pre-port call
# site) binds THE SAME module-table objects steps always used, so the
# default path is byte-identical by construction. A methodology with NO
# registered profile gets NO view — NEVER the legacy rows: silent
# global grammar inheritance is forbidden (M1 review risk item; §15
# stays the safe-direction law; the channel/matcher MECHANISM is shared
# by migration §1(2), the ROWS are not).

_LEGACY_EVIDENCE_VIEW = {
    "path_re": _ev.SDD_CONTRACT_PATH_RE,
    "lines": _ev.LEDGER_LINES,
    "scripts": _ev.SDD_SCRIPTS,
    "claims": _ev.CLAIMS,
    "write_channels": _ev.WRITE_CHANNELS,
}


def _evidence_view(methodology):
    """methodology -> the evidence-grammar ROW SET, or None when the
    plane is closed for that methodology. None methodology == the legacy
    module-table view (the byte-identical default of every existing
    call)."""
    if methodology is None:
        return _LEGACY_EVIDENCE_VIEW
    prof = _profiles.PROFILES.get(methodology)
    if prof is None or prof.grammar is None:
        return None
    g = prof.grammar
    return {
        "path_re": re.compile(
            "(?:" + "|".join("(?:" + r["pattern"] + ")"
                             for r in g.contract_paths) + ")"),
        "lines": tuple({"kind": r["kind"], "pattern": re.compile(r["pattern"])}
                       for r in g.lines),
        "scripts": tuple(
            {"name": r["name"], "pattern": re.compile(r["invoke_pattern"]),
             "task_arg": (re.compile(r["task_arg"])
                          if "task_arg" in r else None)}
            for r in g.scripts),
        "claims": tuple({"kind": r["kind"],
                        "pattern": re.compile(r["pattern"])}
                       for r in g.claims),
        # channels are the cross-profile CARRIER mechanism (migration
        # §1(2)) — same module rows for every view, by ruling.
        "write_channels": _ev.WRITE_CHANNELS,
    }


def evidence_plane_open(methodology):
    """The wire gate face (contracts §20): True exactly when a REGISTERED
    profile with a grammar block claims this methodology id — the
    profile-table successor of the old identity-membership seam (for the
    identity-carried methodology: behavior byte-preserving, proven by
    the docs/evidence/v010-m2/ golden; a profile-less methodology keeps
    today's no-grammar default). An ABSENT methodology (None —
    unrecognized) is CLOSED, exactly as the old seam's membership test
    answered; the legacy default view exists for the pre-port DIRECT
    call sites only (derive's parameter default), never as a gate."""
    if methodology is None:
        return False
    return _evidence_view(methodology) is not None


#: sentinel: "caller passed no explicit task attribution"
_UNSET = object()


def _message_text(ev, twin):
    """The assistant-message text, twin-first (§Full-Text: the canonical
    text is a 500-char excerpt plane; the raw twin carries the whole)."""
    payload = ev.get("payload") or {}
    text = None
    if twin is not None and _is_row(twin) and "payload" not in twin:
        text = twin.get("content")
    elif twin is not None and isinstance(twin.get("payload"), dict):
        text = twin["payload"].get("text")
    return text if isinstance(text, str) else payload.get("text")


def _call_args_full(ev, twin):
    """The COMPLETE structured arguments dict of a tool_call, evidence-
    first exactly like _call_command's command face (row twin's
    tool_calls[].function.arguments, then the event-shape twin's
    args_excerpt, then the canonical excerpt). None when no structured
    args exist — such a call declares NOTHING (不抽不猜; a prose mention is
    claim territory, never a carrier)."""
    payload = ev.get("payload") or {}
    name = str(payload.get("name", ""))
    if twin is not None and _is_row(twin) and "tool_calls" in twin:
        try:
            calls = json.loads(twin["tool_calls"]) \
                if isinstance(twin["tool_calls"], str) else twin["tool_calls"]
        except (ValueError, TypeError):
            return None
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
                return args if isinstance(args, dict) else None
        return None
    if twin is not None and isinstance(twin.get("payload"), dict):
        args = _parse_jsonish(twin["payload"].get("args_excerpt"))
        if args is not None:
            return args
    return _parse_jsonish(payload.get("args_excerpt"))


def _green_of(result, twin_of, meta_of):
    """The mechanical GREEN test of one paired result (owner ruling 1A):
    the structured exit_code == 0 wins (single-direction, R9/R14'); a
    live-arm status carrier answers for the historical twin's absence.
    True / False / None — None == the outcome was NEVER OBSERVED (missing
    result or silent carriers): absence is never a default green."""
    if result is None:
        return None, None
    facts = _twin_facts(twin_of(result))
    ec = facts["exit_code"]
    if ec is not None:
        return ec == 0, ec
    s = meta_of(result).get("status")
    if isinstance(s, str) and s.lower() in _STATUS_VERDICT:
        return _STATUS_VERDICT[s.lower()] == "passed", None
    return None, None


def _task_of(hit_text, path):
    """Evidence attribution by VERBATIM grammar: the Task N named by the
    line itself wins; else the task-N named by the contract path; else
    None (run-level). Never a positional guess."""
    m = _ev.TASK_N_RE.search(hit_text or "")
    if m:
        return int(m.group(1))
    if isinstance(path, str):
        m = _ev.PATH_TASK_N_RE.search(path)
        if m:
            return int(m.group(1))
    return None


def derive_sdd_evidence(events, raw_sweep, meta_sweep, *, methodology=None):
    """Per-task SDD evidence records for ONE run — [] when the run
    carries NO methodology carrier at all (the wire gate: absent !=
    empty array; absence means nothing was observed).

    Inputs are PLAIN DATA, the same triple derive_verifications consumes
    (canonical events, the caller's ONE raw-twin sweep, event metadata) —
    a second raw read is the standing review red-flag (C7 discipline).

    METHODOLOGY PARAMETERIZATION (v0.0.10 M2, contracts §20): the
    grammar rows this derivation iterates are resolved by methodology id
    at THE single adaptation point (_evidence_view). The default None
    keeps today's byte behavior — the module-table rows, exactly as
    every pre-port call site saw. A caller that passes an explicit id
    gets that profile's rows (a registered profile claims its grammar;
    an unregistered/grammar-less methodology gets NO rows and this face
    yields [] — NEVER another methodology's rows).

    Output, task_n ascending with the run-level (None) record first:

      {task_n, status: mechanical|file-landed|not_observed,
       lines: [{kind, text, text_digest, strength: file-landed|
                claim-only, path, event_id, raw_ref, ts}],
       script_runs: [{script, green: bool|null, exit_code,
                      event_id, result_event_id, raw_ref, ts}]}

    A line seen on several channels dedups to its STRONGEST observation
    (first occurrence wins on ties); script_runs ship verbatim, green
    None meaning the pairing never answered. status law: a green script
    run -> mechanical; else a file-landed line -> file-landed; else
    not_observed (claims alone NEVER promote, ADR-0002; red/unanswered
    runs alone also never promote — 缺資料 != 通過)."""
    evs = _seq_sorted(events)
    if not evs:
        return []
    view = _evidence_view(methodology)
    if view is None:
        return []        # closed plane: no profile claims this id — this
        # face renders NOTHING (iron law 2), never foreign rows.
    root = str(evs[0]["trace"]["run_id"])

    def twin_of(ev):
        return _twin_of(raw_sweep.get(ev["event_id"]))

    def meta_of(ev):
        meta = meta_sweep.get(ev["event_id"])
        return meta if isinstance(meta, dict) else {}

    streams: dict[str, list] = {}
    for ev in evs:
        wid = str(ev["trace"].get("worker_id") or root)
        streams.setdefault(wid, []).append(ev)

    lines: list[dict] = []
    runs: list[dict] = []

    def add_line(hit, strength, path, ev, task_n=_UNSET):
        lines.append({
            "task_n": (_task_of(hit["text"], path) if task_n is _UNSET
                       else task_n),
            "kind": hit["kind"], "text": hit["text"],
            "text_digest": _ev.digest(hit["text"]), "strength": strength,
            "path": path, "event_id": ev["event_id"],
            "raw_ref": ev["source"]["raw_ref"], "ts": ev.get("occurred_at"),
            "_seq": ev["seq"],
        })

    # ---- command face (script registry -> mechanical; append channel ->
    # ---- file-landed channel 2) AND write face (channel 1), on the ONE
    # pairing carrier (_pair_stream slots). F-A3 owner ruling A (12/06):
    # a write/append whose PAIRED result is structured-RED (green is
    # False: exit_code != 0, else live-arm status verdict) declares
    # NOTHING — the lines are dropped, counted nowhere, never demoted to
    # claim-only (symmetry with 1A: the pairing is the carrier for the
    # landing channels too). green-or-unanswered (True/None) keeps
    # file-landed: absence of an answer is not a red, and this stays
    # today's live-arm behavior. Promotion law unchanged: 缺資料 != 通過.
    for wid in sorted(streams, key=lambda w: streams[w][0]["seq"]):
        for slot in _pair_stream(streams[wid], twin_of, meta_of, wid):
            call = slot["call"]
            green, ec = _green_of(slot["result"], twin_of, meta_of)
            cmd = _call_command(call, twin_of(call))
            if cmd is not None:
                script = _ev.script_of_command(cmd, view["scripts"])
                if script is not None:
                    runs.append({
                        "task_n": _ev.script_task_n(cmd, script,
                                             view["scripts"]),
                        "script": script, "green": green, "exit_code": ec,
                        "event_id": call["event_id"],
                        "result_event_id": (slot["result"]["event_id"]
                                           if slot["result"] is not None
                                           else None),
                        "raw_ref": call["source"]["raw_ref"],
                        "ts": call.get("occurred_at"), "_seq": call["seq"],
                    })
                ap = _ev.classify_append(cmd, view["path_re"])
                if ap is not None and green is not False:
                    # channel 2: verbatim bytes carry the ledger lines
                    # (masked-out costume redirects never reached here —
                    # classify_append runs on the F-A2 syntax view)
                    for hit in _ev.matched_ledger_lines(
                            cmd, view["lines"]):
                        add_line(hit, "file-landed", ap["path"], call)
            # ---- write face, channel 1: contract path + content hits
            name = str((call.get("payload") or {}).get("name", ""))
            row = next((r for r in view["write_channels"]
                       if r["tool"] == name), None)
            if row is None or not row["path_keys"] or green is False:
                continue        # unknown tool, documented negative, or
                                # F-A3: the landing attempt was RED
            args = _call_args_full(call, twin_of(call))
            if args is None:
                continue
            path = next((args[k] for k in row["path_keys"]
                         if isinstance(args.get(k), str) and args[k]), None)
            if not (isinstance(path, str) and path
                    and view["path_re"].search(path)):
                continue            # off-contract: declares NOTHING
            content = "\n".join(args[k] for k in row["content_keys"]
                                if isinstance(args.get(k), str))
            for hit in _ev.matched_ledger_lines(content, view["lines"]):
                add_line(hit, "file-landed", path, call)

    # ---- claim face: assistant prose, COMPLETION-CLASS forms only
    # (design §3 non-goal 6: no chat NLP — the negative judgment is
    # 「有宣稱無承載」, never a full-ledger echo); never promotes. A
    # claim line verbatim-identical to a file-carried line collapses into
    # that record by digest (strongest wins); a DIFFERENT claim about the
    # same task renders DUAL beside the file rows (ruling 4A).
    for ev in evs:
        if ev["kind"] != "message":
            continue
        if (ev.get("payload") or {}).get("role") != "assistant":
            continue
        for hit in _ev.matched_claims(_message_text(ev, twin_of(ev)),
                                      view["claims"]):
            add_line(hit, "claim-only", None, ev, task_n=hit["task_n"])

    # ---- dedup one line across channels: strongest, then earliest seq
    best: dict[tuple, dict] = {}
    for rec in sorted(lines, key=lambda r: r["_seq"]):
        key = (rec["task_n"], rec["kind"], rec["text_digest"])
        cur = best.get(key)
        if cur is None or (_STRENGTH_RANK[rec["strength"]]
                           > _STRENGTH_RANK[cur["strength"]]):
            best[key] = rec
    lines = sorted(best.values(), key=lambda r: r["_seq"])
    for rec in runs:
        rec.pop("_seq", None)
    for rec in lines:
        rec.pop("_seq", None)

    # ---- per-task records, conflict-law DUAL rendering (ruling 4A).
    # Absence law: no observation at all -> [] -> the wire key stays
    # ABSENT (absent != empty array, iron law 2). The methodology gate
    # (steps.evidence_plane_open, applied by the caller over the
    # profile table — contracts §20; successor of the old identity-
    # membership seam) is what keeps a run outside the evidence-grammar
    # roster from ever paying this face — inside a recognized run,
    # prose-only claims DO render,
    # graded claim-only / status not_observed (design §1: a claim
    # without a carrier is VISIBLE and believed zero).
    buckets: dict = {}
    for rec in lines:
        buckets.setdefault(rec["task_n"], {"lines": [], "runs": []})
        buckets[rec["task_n"]]["lines"].append(
            {k: v for k, v in rec.items() if k != "task_n"})
    for rec in runs:
        buckets.setdefault(rec["task_n"], {"lines": [], "runs": []})
        buckets[rec["task_n"]]["runs"].append(
            {k: v for k, v in rec.items() if k != "task_n"})
    out = []
    for task_n in sorted(buckets, key=lambda t: (t is not None,
                                                 t if t is not None else 0)):
        b = buckets[task_n]
        if any(g["script"] and g["green"] is True for g in b["runs"]):
            status = TASK_STATUS["mechanical"]
        elif any(l["strength"] == "file-landed" for l in b["lines"]):
            status = TASK_STATUS["file-landed"]
        else:
            status = TASK_STATUS["claim-only"]
        out.append({"task_n": task_n, "status": status,
                    "lines": b["lines"], "script_runs": b["runs"]})
    return out
