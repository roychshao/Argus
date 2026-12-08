"""Argus v0.0.11 A3 — execution-window construction (plan §1-A3 ①).

The judgment coordinate of Model B (REV4 §2.2, kept whole by REV5 §0.1):
``W_k = [rank(L_k), rank(L_{k+1}))`` — every skill_view load occurrence L
opens a window whose right bound is the NEXT load's rank, or ``None`` at
the run tail. Field shape is the ONE authoritative object (REV5 §5-5:
「同一物件兩張名片」 — the implementation name follows the FIELD shape
``{load_ordinal, seq_lo, seq_hi}``, schema-spec §2). This module is an
implementer of the schema home (§2/§3), NOT a second definition point
(§9 schema-drift discipline: cite section numbers, never restate law).

Law anchors (cite-only):
  * window = sole judgment coordinate; a run is only its container
    (schema-spec §2 closing, REV4 §2.2, REV5 §2.3 closing note).
  * per-load contract binding (REV4 §2.6, REV3 §3 via REV4 §2.1-(i)):
    a window's declared domain is contract(sha(L_k)) — the SKILL.md raw
    text THIS load returned, parsed at THIS sha. Mid-run edits are
    never retro-applied: a v1 window stays judged under the v1 contract
    (schema-spec §1 version_drift_note row, REV3 §3.2 「不得回溯」).
  * ⊑ total order (REV4 §1 determinism section / E-1 rev3 §1.2):
    rank(p) = (seq, plane, idx) with plane(event)=0 < plane(occurrence)=1.
    Loads are canonical events, and UNIQUE(run_id, seq) (storage.py DDL)
    makes seq a strict total order over them — the tie-break arm is
    carried here for the POOL law (deviations evaluate occurrence-plane
    facts too) but never binds two loads to one rank.
  * membership test (schema-spec §2 window(e) row, REV5 §2.1 form-2
    parenthetical): ``window(e) := the unique W containing seq(e)`` —
    partition + tie-free (E-1 rev3 L-T2: ⊑ plays NO role in window
    semantics; strict integer seq comparison only).
  * inert-window law support (REV4 §2.5 law 2, REV5 §5-8):
    ``attempted(W)`` := at least one grammar-row hit inside W — the
    mechanical effective-window test, zero intent guessing. The hit
    COUNTS live in deviations.py's evaluation; this module only exposes
    the predicate form and the last-attempted (tail) selector that the
    run-terminal completion form needs (schema-spec §4.2 form 1).

Core principle (owner wording, schema-spec §2 verbatim): 「window 結束
不等於 window 完成；沒有證據就不判 Missing」 — this module encodes the
END (the right bound lands when the next load lands) and nothing about
COMPLETION (that predicate lives in deviations.py, single definition
point, schema-spec §4.2).

Pure over data: canonical event dicts + skill_def.load_rows output + the
caller's ONE raw-twin sweep (zero new raw reads, zero new event kinds,
zero storage DDL diff — §22.9 §16/§17 read-plane red lines). Same stream
in any input order => byte-identical windows (replay determinism).
"""
from __future__ import annotations

from argus import skill_parser
from argus.skill_def import result_text_from_raw_text

__all__ = [
    "RANK_PLANE_EVENT", "RANK_PLANE_OCCURRENCE", "rank",
    "build_windows", "window_of", "attempted", "last_attempted",
    "contract_of", "contract_cache", "run_ended", "run_latest_status",
]

# ---------------------------------------------------------------- ⊑ order law
#: pool-plane constants of the REV4 §1 total order (E-1 rev3 §1.2). An
#: occurrence annotates the call it belongs to — the annotation lives
#: AFTER the annotated (plane 1 > plane 0 at equal seq).
RANK_PLANE_EVENT = 0
RANK_PLANE_OCCURRENCE = 1


def rank(seq: int, plane: int = RANK_PLANE_EVENT, idx: int = 0) -> tuple:
    """The ⊑ rank tuple (REV4 §1 determinism / E-1 rev3 §1.2):
    (seq, plane, idx) lexicographic. Window BOUNDS are plain integer seq
    (L-T2) — this function documents the total order the replay-
    determinism pins (TC-7) rely on; UNIQUE(run_id, seq) makes the seq
    arm tie-free for canonical events.
    """
    return (int(seq), int(plane), int(idx))


# ------------------------------------------------------------ window build
def build_windows(load_rows, raw_text_by_event=None):
    """Execution windows for one run, in ⊑ order (schema-spec §2).

    ``load_rows``: the derive rows from ``skill_def.load_rows`` (each
    carries the derive-local ``_seq`` = the skill_view CALL event seq,
    ``skill_id`` and, when the pair landed, ``contract_sha256``). Every
    load occurrence opens one window, run-globally ordered (REV3 §4.1
    「每次載入 L_k 開一個獨立的契約執行窗」): W_k = [seq(L_k), seq(L_{k+1})),
    last window open at the tail (seq_hi == null — schema-spec §2 row 3).

    A load whose result never landed carries NO contract_sha: its window
    still ENDS the previous window (the next load lands), but it owns no
    declared domain (honest absence — no sha, no contract, no assertion
    rows; deviations.py then evaluates nothing there).

    Multi-skill correctness: every window names the ONE skill its load
    returned (宣告域 = that load's contract); rows of other skills are
    never adjudicated inside it. Same-skill repeated loads are the
    multi-load case — each load is its own window ordinal (the
    coalescing of their firing rows is deviations.py, REV4 §2.5 law 1).
    """
    rows = sorted(load_rows, key=lambda r: (r.get("_seq", 0),
                                            str((r.get("_provenance") or {})
                                                .get("call_event_id", ""))))
    out = []
    for k, row in enumerate(rows, start=1):
        prov = row.get("_provenance") or {}
        win = {
            "load_ordinal": k,                       # schema-spec §2 row 1
            "seq_lo": row.get("_seq", 0),            # rank(L_k) — closed
            "seq_hi": (rows[k]["_seq"] if k < len(rows) else None),
            #     ^ rank(L_{k+1}), open (None) at the run tail — §2 row 3
            "skill_id": row.get("skill_id"),
            "contract_sha": row.get("contract_sha256"),
            "load_event_id": prov.get("call_event_id"),
            "result_event_id": prov.get("result_event_id"),
            "raw_ref": prov.get("raw_ref"),
        }
        out.append(win)
    return out


def window_of(windows, seq):
    """window(e): the unique W containing seq — a pure membership test
    over the §2 field shape (schema-spec §2, REV5 §2.1 form-2
    parenthetical). None when seq precedes the first load (the window
    partition starts at the first load; pre-load bytes belong to no
    contract's domain). Partition + tie-free by construction: seq_lo
    strictly ascending, seq_hi == the next seq_lo, tail open.
    """
    for w in windows:
        if w["seq_lo"] <= seq and (w["seq_hi"] is None or seq < w["seq_hi"]):
            return w
    return None


def in_window(w, seq):
    """Membership arm of the same test, spelled out for callers."""
    return w["seq_lo"] <= seq and (w["seq_hi"] is None or seq < w["seq_hi"])


# ------------------------------------------------------------ attempted law
def attempted(window, hit_count):
    """Mechanical effective-window test (REV4 §2.5 law 2; REV5 §5-8):
    at least ONE grammar-row hit inside W. Zero intent guessing — the
    count comes from the attribution scan in deviations.py.
    """
    return int(hit_count) >= 1


def last_attempted(windows, attempted_flags):
    """The last window flagged attempted (schema-spec §4.2 form 1: done
    authorises exactly THIS window — the「最後一個有效窗」). None when the
    run carries no attempted window at all (a done run over fully inert
    windows => completion has no target => zero Missing, REV5 §5-8).
    """
    tail = None
    for w, flag in zip(windows, attempted_flags):
        if flag:
            tail = w
    return tail


# ------------------------------------------------- per-load contract binding
def contract_cache():
    """A derive-run's sha-keyed parse cache (REV4 §2.6 per-load binding:
    「contract(sha(L_k))」 — same content => same rows, loaded twice;
    mid-run version bump => two entries, each window judged under ITS
    OWN sha's rows — the retro-eval guard, schema-spec §1 version_drift
    row. Never a latest-version-wins fold (REV3 §3.2 evidence-loss).
    """
    return {}


def contract_of(window, raw_text_by_event, cache):
    """Parse (or reuse) the contract of ONE window: the SKILL.md raw text
    face its OWN load returned, at its OWN sha. Returns None when the
    window owns no contract (no result landed / no raw text face —
    honest absence, never an invented contract); otherwise the
    skill_parser face (name, steps_status, declared_steps, candidates).

    The parse consumes ONLY class-(i) rows as assertion rows: the 彙總律
    already gates not_established/None there (REV4 §3.2; schema-spec §6
    產物面 — class (ii) NEVER enters an absent judgment, REV5 §5-6).
    """
    sha = window.get("contract_sha")
    if not sha:
        return None
    if sha in cache:
        return cache[sha]
    text = None
    eid = window.get("result_event_id")
    if eid and raw_text_by_event is not None:
        text = result_text_from_raw_text(raw_text_by_event.get(eid))
    if text is None:
        return None
    parsed = skill_parser.parse_skill(text)
    if parsed.get("contract_sha256") != sha:
        # The raw face no longer hashes to the pinned sha (a v1 window
        # re-adjudicated after the SKILL.md moved on): binding law —
        # the WINDOW keeps the v1 contract; without the v1 text the
        # declared domain is unobservable, never the current file.
        # Honest degradation: no rows, note-level, deviations.py side.
        return None
    cache[sha] = parsed
    return parsed


# ------------------------------------------------------------- run terminal
#: six->four terminal projection, storage-policy §5 mirror (same table
#: steps._project_status_local documents; local copy keeps this module
#: free of the legacy chain that A4 retires — seam citation in steps.py).
_STATUS_LOCAL = {"done": "done", "failed": "failed", "interrupted": "failed",
                 "timed_out": "failed", "running": "running"}

_END_STATUSES = frozenset({"done", "failed"})


def run_latest_status(events):
    """The latest run_status projection over the stream (schema-spec
    §4.2 form 1 reads 「最新終態」): seq-ascending scan, last wins.
    Canonical-stream facts only — no interpretation, no inference plane.
    """
    latest = None
    for ev in sorted(events, key=lambda e: (e.get("seq", 0),
                                            e.get("event_id", ""))):
        if ev.get("kind") == "run_status":
            latest = _STATUS_LOCAL.get(
                (ev.get("payload") or {}).get("status"), "unknown")
    return latest


def run_ended(events):
    """ENDED: a terminal run_status landed (schema-spec §4.2 form 1 arm
    「∧ ENDED ∧ 最新終態 == done」 — this is the ENDED half; status
    separately via run_latest_status; the positive-completion-evidence
    half rides the shipped runtime terminal facts (REV5 §2.1 form-1
    cite), evaluated at the deviations.py single definition point)."""
    return run_latest_status(events) in _END_STATUSES
