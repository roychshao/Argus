"""v0.0.6 Task 1 — argus/steps.py pure-derivation tests (design §5.1-§5.4).

Table-driven, zero I/O: every case feeds plain canonical-event dicts in the
FULL canonical shape storage.canonical_by_run yields — event_id/occurred_at/
kind/payload/seq/trace{run_id,worker_id?}/source{runtime,native_id,
native_type,raw_ref} (the source four-piece set from_dict enforces; pinned by
test_fixture_events_are_canonical_valid) — plus markers_by_event and a
workflow descriptor dict.

Roy amendment 1 + F-T1-R1 amendment (§5.2 完成判定): phase status comes ONLY
from run_status/worker_status events — markers never establish status — and
the fold is: every owner's latest == done ∧ run latest ∈ {done,failed} ->
`done`; any failed -> `failed`; any running -> `running`; interrupted/
timed_out/缺失/含糊 -> `unknown` (interrupted is NOT completion). Phase
status vocabulary is done|failed|running|unknown, plus the zero-instance
DISPLAY state `unobserved`. A phase with instances but no terminal evidence
is `unknown`, never `done`.

Import discipline (ADR-0003 core-neutral + brief Interfaces): argus/steps.py
imports nothing from argus.* — pinned here by source scan since
tests/test_import_direction.py only covers argus/backend/.
"""
import json
import re
from pathlib import Path

import pytest

from argus import steps
from argus.steps import (
    VERIFICATION_PATTERNS,
    classify_recognition,
    derive_steps,
    derive_verification,
    extract_markers,
    skill_of,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

# A small synthetic descriptor: skill -> phase, table enumeration order.
# Marker namespace prefix is irrelevant to derivation (skill_of = after colon).
WF = {
    "ignite": "bootstrap",
    "brainstorm": "design",
    "plan-it": "plan",
    "worktree": "setup",
    "execute": "implement",
    "tdd": "implement",
    "review-req": "review",
    "wrap": "finish",
    "meta-skill": "meta",
}


def _e(seq, kind="message", *, run="r1", worker=None, ts="2026-12-02T09:00:00",
       payload=None, eid=None):
    """One canonical event dict (keys per brief Interfaces / binding #6),
    riding the FULL canonical source four-piece set (F-T1-R5) so fixtures
    survive CanonicalEvent.from_dict unchanged — pinned below."""
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    ev = {
        "event_id": eid or f"e{seq}",
        "seq": seq,
        "kind": kind,
        "payload": payload or {},
        "trace": trace,
        "source": {
            "runtime": "hermes",
            "native_id": f"n{seq}",
            "native_type": "message",
            "raw_ref": f"raw://hermes/n{seq}",
        },
    }
    if ts is not _NO_TS:
        ev["occurred_at"] = ts
    return ev


_NO_TS = object()


def _mk(seq, marker=None, **kw):
    """tool_call event slot; its markers arrive via markers_by_event."""
    return _e(seq, "tool_call", payload={"name": "skill_view"}, **kw)


def test_fixture_events_are_canonical_valid():
    # F-T1-R5: the fixtures ride the REAL canonical shape — every kind of
    # event the file builds must survive CanonicalEvent.from_dict (strict)
    # unchanged, so "the shape storage.canonical_by_run yields" is a
    # verifiable claim, not an overclaim.
    from argus.events import CanonicalEvent
    evs = [_mk(1),
           _e(2, "run_status", payload={"status": "done"}),
           _e(3, "worker_status", worker="w1", payload={"status": "failed"}),
           _e(4, "tool_call", payload={"name": "terminal",
                                       "args_excerpt": '{"command": "pytest -q"}'}),
           _e(5, "tool_result", payload={"name": "terminal", "ok": True})]
    for ev in evs:
        rt = CanonicalEvent.from_dict(dict(ev)).to_dict()
        assert rt["source"]["raw_ref"].startswith("raw://")
        assert set(rt["source"]) == {"runtime", "native_id", "native_type",
                                     "raw_ref"}


# ------------------------------------------------------------ import hygiene

def test_steps_py_is_pure_stdlib():
    src = (REPO_ROOT / "argus" / "steps.py").read_text(encoding="utf-8")
    bad = [ln for ln in src.splitlines()
           if re.match(r"\s*(import argus|from argus)", ln)]
    assert not bad, f"argus/steps.py must import zero argus modules: {bad}"


# --------------------------------------------------------- extract_markers

def test_extract_markers_findall_verbatim():
    re_ = re.compile(r"sp:[A-Za-z0-9._-]+")
    assert extract_markers("load sp:brainstorm then sp:plan-it", re_) == \
        ["sp:brainstorm", "sp:plan-it"]
    assert extract_markers("no markers here", re_) == []


def test_extract_markers_raw_fulltext_beyond_excerpt_cap():
    # skeleton/excerpt discipline (§Full-Text): derivation reads RAW full
    # text, so a marker past the 200-char canonical excerpt cap still hits.
    re_ = re.compile(r"sp:[A-Za-z0-9._-]+")
    text = "x" * 250 + ' arguments={"name": "sp:deep-marker"}'
    assert extract_markers(text, re_) == ["sp:deep-marker"]


def test_extract_markers_keeps_duplicates_in_order():
    re_ = re.compile(r"sp:[A-Za-z0-9._-]+")
    assert extract_markers("sp:a sp:b sp:a", re_) == ["sp:a", "sp:b", "sp:a"]


# ------------------------------------------------------------------ skill_of

@pytest.mark.parametrize("marker,skill", [
    ("superpowers:brainstorming", "brainstorming"),
    ("sp:execute", "execute"),
    ("sp:x:y", "x:y"),          # part AFTER the (first) colon
    ("nocolon", ""),
    ("", ""),
    ("sp:", ""),
])
def test_skill_of_table(marker, skill):
    assert skill_of(marker) == skill


# --------------------------------------------------------------- derive_steps

def _phase_rows(out):
    return {row["phase"]: row for row in out["phases"]}


def _row_seq(out):
    return [row["phase"] for row in out["phases"]]


def test_single_instance_phase_done_by_events():
    # One marker, run reached terminal `done` -> phase done (status rides
    # the run_status event, not the marker).
    events = [_mk(1, ts="2026-12-02T09:00:01"),
              _e(2, "run_status", payload={"status": "done"})]
    mbe = {"e1": ["wf:brainstorm"]}
    out = derive_steps(events, mbe, WF)
    row = _phase_rows(out)["design"]
    assert row["status"] == "done"
    assert len(row["instances"]) == 1
    inst = row["instances"][0]
    assert inst == {"marker": "wf:brainstorm", "skill": "brainstorm",
                    "event_id": "e1", "seq": 1,
                    "ts": "2026-12-02T09:00:01", "worker_id": "r1",
                    "ordinal": 1}
    assert row["span"] == {"start": "2026-12-02T09:00:01",
                           "end": "2026-12-02T09:00:01"}
    assert out["order_notes"] == []


def test_repeated_skill_ordinals_per_skill_seq_order():
    # 第 N 次觀察 = per-skill ordinal across seq order (observed fact, no
    # cause inferred). Both instances ride the same phase row.
    events = [_mk(1, ts="2026-12-02T09:00:01"),
              _mk(2, ts="2026-12-02T09:00:02"),
              _mk(3, ts="2026-12-02T09:00:03"),
              _e(4, "run_status", payload={"status": "done"})]
    mbe = {"e1": ["wf:execute"], "e2": ["wf:tdd"], "e3": ["wf:execute"]}
    out = derive_steps(events, mbe, WF)
    insts = _phase_rows(out)["implement"]["instances"]
    assert [(i["skill"], i["ordinal"]) for i in insts] == \
        [("execute", 1), ("tdd", 1), ("execute", 2)]


def test_phase_reversal_order_notes():
    # rework（回收）: finish instance (seq 1) then implement instance (seq 2)
    # — descriptor rank decreases -> order note finish->implement; both
    # instances are listed as observed (§5.2 返工: 兩實例都照列).
    events = [_mk(1, ts="2026-12-02T09:00:01"),
              _mk(2, ts="2026-12-02T09:00:02"),
              _e(3, "run_status", payload={"status": "done"})]
    mbe = {"e1": ["wf:wrap"], "e2": ["wf:execute"]}
    out = derive_steps(events, mbe, WF)
    assert out["order_notes"] == [{"from_phase": "finish", "to_phase": "implement"}]
    assert len(_phase_rows(out)["finish"]["instances"]) == 1
    assert len(_phase_rows(out)["implement"]["instances"]) == 1


def test_order_notes_deduped_and_inforward_order_silent():
    events = [_mk(1), _mk(2), _mk(3), _mk(4),
              _e(5, "run_status", payload={"status": "done"})]
    mbe = {"e1": ["wf:brainstorm"], "e2": ["wf:execute"],
           "e3": ["wf:wrap"], "e4": ["wf:execute"]}
    out = derive_steps(events, mbe, WF)
    # forward: design->implement->finish (no notes); backward finish->implement
    # once (deduped even though implement reappears under the max finish).
    assert out["order_notes"] == [{"from_phase": "finish", "to_phase": "implement"}]
    # normal forward sequence produces nothing
    fwd = derive_steps([_mk(1), _mk(2), _e(3, "run_status",
                        payload={"status": "done"})],
                       {"e1": ["wf:brainstorm"], "e2": ["wf:execute"]}, WF)
    assert fwd["order_notes"] == []


def test_meta_and_bootstrap_excluded_from_order_notes():
    # §5.1: bootstrap/meta are not workflow phases -> never note sources or
    # targets, whatever their descriptor position (binding decision 1).
    events = [_mk(1), _mk(2), _mk(3), _e(4, "run_status",
              payload={"status": "done"})]
    mbe = {"e1": ["wf:execute"], "e2": ["wf:meta-skill"], "e3": ["wf:ignite"]}
    out = derive_steps(events, mbe, WF)
    assert out["order_notes"] == []
    assert _phase_rows(out)["meta"]["instances"][0]["skill"] == "meta-skill"
    assert _phase_rows(out)["bootstrap"]["instances"][0]["skill"] == "ignite"


def test_zero_instance_phases_are_unobserved_rows():
    # observed-absence: descriptor phase with zero instances rides a row,
    # status "unobserved" (UI owns the 「未觀察到」 wording — no copy here).
    events = [_mk(1), _e(2, "run_status", payload={"status": "done"})]
    out = derive_steps(events, {"e1": ["wf:brainstorm"]}, WF)
    rows = _phase_rows(out)
    assert rows["setup"]["status"] == "unobserved"
    assert rows["setup"]["instances"] == []
    assert rows["setup"]["span"] is None
    assert rows["bootstrap"]["status"] == "unobserved"


def test_missing_ts_yields_span_none():
    # 時間未提供: instances without occurred_at -> ts None, phase span None.
    events = [_mk(1, ts=_NO_TS), _mk(2, ts=_NO_TS),
              _e(3, "run_status", payload={"status": "done"})]
    mbe = {"e1": ["wf:execute"], "e2": ["wf:tdd"]}
    out = derive_steps(events, mbe, WF)
    row = _phase_rows(out)["implement"]
    assert row["span"] is None
    assert [i["ts"] for i in row["instances"]] == [None, None]


def test_partial_missing_ts_span_from_known_only():
    events = [_mk(1, ts=_NO_TS), _mk(2, ts="2026-12-02T09:05:00"),
              _e(3, "run_status", payload={"status": "done"})]
    out = derive_steps(events, {"e1": ["wf:execute"], "e2": ["wf:tdd"]}, WF)
    assert _phase_rows(out)["implement"]["span"] == {
        "start": "2026-12-02T09:05:00", "end": "2026-12-02T09:05:00"}


def test_child_worker_membership_and_union_status():
    # delegation: instances ride trace.worker_id; the child's OWN
    # worker_status decides its phases (root run_status alone is not enough).
    events = [
        _mk(1, ts="2026-12-02T09:00:01"),
        _mk(2, worker="w-child", ts="2026-12-02T09:00:02"),
        _e(3, "worker_status", worker="w-child",
           payload={"status": "done"}),
        _e(4, "run_status", payload={"status": "done"}),
    ]
    mbe = {"e1": ["wf:brainstorm"], "e2": ["wf:execute"]}
    out = derive_steps(events, mbe, WF)
    assert _phase_rows(out)["implement"]["instances"][0]["worker_id"] == "w-child"
    assert _phase_rows(out)["implement"]["status"] == "done"

    # child still running -> its phase rides "running" (run done is irrelevant)
    events2 = [
        _mk(1, ts="2026-12-02T09:00:01"),
        _mk(2, worker="w-child", ts="2026-12-02T09:00:02"),
        _e(3, "worker_status", worker="w-child", payload={"status": "running"}),
        _e(4, "run_status", payload={"status": "done"}),
    ]
    out2 = derive_steps(events2, mbe, WF)
    assert _phase_rows(out2)["implement"]["status"] == "running"
    assert _phase_rows(out2)["design"]["status"] == "done"


def test_multi_worker_union_phase_waits_for_slowest_owner():
    # multi-worker phase = union over owning workers: done only when EVERY
    # owning worker's LATEST status is `done` (F-T1-R1 fold).
    events = [
        _mk(1, ts="2026-12-02T09:00:01"),
        _mk(2, worker="w-a", ts="2026-12-02T09:00:02"),
        _e(3, "worker_status", worker="w-a", payload={"status": "done"}),
        _e(4, "run_status", payload={"status": "done"}),
    ]
    out = derive_steps(events, {"e1": ["wf:execute"], "e2": ["wf:execute"]}, WF)
    assert _phase_rows(out)["implement"]["status"] == "done"
    # w-a not terminal yet -> union not done, and root alone running is not
    # enough to say running -> unknown (status never guesses).
    events2 = [ev for ev in events if ev["seq"] != 3]
    out2 = derive_steps(events2, {"e1": ["wf:execute"], "e2": ["wf:execute"]}, WF)
    assert _phase_rows(out2)["implement"]["status"] == "unknown"


def test_failed_run_status_never_yields_done_for_root_owned_phase():
    # F-T1-R1 amendment fold: root owner's latest read IS the run's latest
    # run_status, so a failed run folds its root-owned phases to `failed`
    # (the new failed arm) — never `done`, and no longer `unknown`.
    events = [_mk(1), _e(2, "run_status", payload={"status": "failed"})]
    out = derive_steps(events, {"e1": ["wf:brainstorm"]}, WF)
    assert _phase_rows(out)["design"]["status"] == "failed"


def test_failed_worker_status_sinks_its_phase_only():
    events = [
        _mk(1, ts="2026-12-02T09:00:01"),
        _mk(2, worker="w-child", ts="2026-12-02T09:00:02"),
        _e(3, "worker_status", worker="w-child", payload={"status": "failed"}),
        _e(4, "run_status", payload={"status": "done"}),
    ]
    mbe = {"e1": ["wf:brainstorm"], "e2": ["wf:execute"]}
    out = derive_steps(events, mbe, WF)
    assert _phase_rows(out)["design"]["status"] == "done"
    # any failed owner -> `failed` (F-T1-R1 amendment: failed joins the
    # phase vocabulary; it used to collapse into unknown)
    assert _phase_rows(out)["implement"]["status"] == "failed"


def test_worker_interrupted_on_done_run_is_unknown_not_done():
    # F-T1-R1 (the CONFIRMED defect): `interrupted` is terminal in the
    # six-value worker plane but NOT completion — the done gate is
    # all(s == "done"). Clean done run does not launder it into done.
    events = [
        _mk(1, worker="w-child", ts="2026-12-02T09:00:02"),
        _e(2, "worker_status", worker="w-child",
           payload={"status": "interrupted"}),
        _e(3, "run_status", payload={"status": "done"}),
    ]
    out = derive_steps(events, {"e1": ["wf:execute"]}, WF)
    assert _phase_rows(out)["implement"]["status"] == "unknown"


def test_worker_timed_out_on_done_run_is_unknown_not_done():
    # Same arm for timed_out (F-T1-R1): never-guesses — unknown.
    events = [
        _mk(1, worker="w-child", ts="2026-12-02T09:00:02"),
        _e(2, "worker_status", worker="w-child",
           payload={"status": "timed_out"}),
        _e(3, "run_status", payload={"status": "done"}),
    ]
    out = derive_steps(events, {"e1": ["wf:execute"]}, WF)
    assert _phase_rows(out)["implement"]["status"] == "unknown"


def test_mixed_done_and_interrupted_owners_folds_to_unknown():
    # union rule (reviewer-recommended pin): owners {root done, child
    # interrupted} -> not ALL latest are done -> unknown, not done.
    events = [
        _mk(1, ts="2026-12-02T09:00:01"),
        _mk(2, worker="w-child", ts="2026-12-02T09:00:02"),
        _e(3, "worker_status", worker="w-child",
           payload={"status": "interrupted"}),
        _e(4, "run_status", payload={"status": "done"}),
    ]
    mbe = {"e1": ["wf:execute"], "e2": ["wf:tdd"]}
    out = derive_steps(events, mbe, WF)
    assert _phase_rows(out)["implement"]["status"] == "unknown"


def test_run_terminal_non_end_never_yields_done_for_clean_child():
    # F-T1-R1: even with every owner latest == done, the run gate stands —
    # an interrupted/timed_out run end is NOT {done,failed}, so no phase
    # claims completion (synthetic run-level arms, both statuses).
    for st in ("interrupted", "timed_out"):
        events = [
            _mk(1, worker="w-child", ts="2026-12-02T09:00:01"),
            _e(2, "worker_status", worker="w-child",
               payload={"status": "done"}),
            _e(3, "run_status", payload={"status": st}),
        ]
        out = derive_steps(events, {"e1": ["wf:execute"]}, WF)
        assert _phase_rows(out)["implement"]["status"] == "unknown", st


def test_failed_outranks_running_in_fold_order():
    # design §5.2 fold ORDER is binding: 「any failed」 is evaluated before
    # 「any running」 — a phase with one failed and one running owner is
    # failed, not running.
    events = [
        _mk(1, worker="w-a", ts="2026-12-02T09:00:01"),
        _mk(2, worker="w-b", ts="2026-12-02T09:00:02"),
        _e(3, "worker_status", worker="w-a", payload={"status": "failed"}),
        _e(4, "worker_status", worker="w-b", payload={"status": "running"}),
        _e(5, "run_status", payload={"status": "running"}),
    ]
    mbe = {"e1": ["wf:execute"], "e2": ["wf:tdd"]}
    out = derive_steps(events, mbe, WF)
    assert _phase_rows(out)["implement"]["status"] == "failed"


def test_worker_done_on_failed_run_yields_done_f_t1_r6():
    # F-T1-R6 explicit pin (was an accident of the old gate): phase status
    # rides the OWNING worker's own latest event (amendment 1), and the
    # done rule's run gate accepts run latest failed — a child that
    # finished cleanly before the run failed elsewhere is done; run failure
    # sinks only phases whose owner read IS the run (see
    # test_failed_run_status_never_yields_done_for_root_owned_phase).
    events = [
        _mk(1, worker="w-child", ts="2026-12-02T09:00:01"),
        _e(2, "worker_status", worker="w-child", payload={"status": "done"}),
        _e(3, "run_status", payload={"status": "failed"}),
    ]
    out = derive_steps(events, {"e1": ["wf:execute"]}, WF)
    assert _phase_rows(out)["implement"]["status"] == "done"


def test_no_run_status_instances_are_unknown_not_done():
    # 不猜測落格: instances exist but no terminal evidence -> unknown.
    events = [_mk(1)]
    out = derive_steps(events, {"e1": ["wf:brainstorm"]}, WF)
    assert _phase_rows(out)["design"]["status"] == "unknown"


def test_interrupted_run_leaves_instances_unknown():
    # interrupted is terminal but not clean: done requires no failed AND the
    # run itself ended done|failed (binding decision 2); interrupted is not
    # a run end -> the phase rides unknown, never done.
    events = [_mk(1), _e(2, "run_status", payload={"status": "interrupted"})]
    out = derive_steps(events, {"e1": ["wf:execute"]}, WF)
    assert _phase_rows(out)["implement"]["status"] == "unknown"


def test_running_run_status_marks_running():
    events = [_mk(1), _e(2, "run_status", payload={"status": "running"})]
    out = derive_steps(events, {"e1": ["wf:execute"]}, WF)
    assert _phase_rows(out)["implement"]["status"] == "running"


def test_empty_workflow_returns_none():
    events = [_mk(1), _e(2, "run_status", payload={"status": "done"})]
    assert derive_steps(events, {"e1": ["wf:execute"]}, {}) is None
    assert derive_steps(events, {"e1": ["wf:execute"]}, None) is None


def test_markers_for_undescrbed_skills_are_skipped():
    events = [_mk(1), _mk(2), _e(3, "run_status", payload={"status": "done"})]
    mbe = {"e1": ["wf:not-in-table"], "e2": ["wf:brainstorm"]}
    out = derive_steps(events, mbe, WF)
    assert sum(len(r["instances"]) for r in out["phases"]) == 1


def test_duplicate_marker_same_event_counts_once():
    # R-A dedupe: one (event, marker) pair is one observation.
    events = [_mk(1), _e(2, "run_status", payload={"status": "done"})]
    out = derive_steps(events, {"e1": ["wf:brainstorm", "wf:brainstorm"]}, WF)
    assert len(_phase_rows(out)["design"]["instances"]) == 1


def test_events_unsorted_input_is_seq_ordered():
    events = [_e(4, "run_status", payload={"status": "done"}),
              _mk(3, worker=None, ts="2026-12-02T09:00:03"),
              _mk(1, ts="2026-12-02T09:00:01")]
    out = derive_steps(events, {"e1": ["wf:execute"], "e3": ["wf:tdd"]}, WF)
    insts = _phase_rows(out)["implement"]["instances"]
    assert [i["seq"] for i in insts] == [1, 3]
    assert [i["ordinal"] for i in insts] == [1, 1]


def test_phase_row_order_bootstrap_first_phases_then_meta():
    # §5.5: rail grammar — bootstrap fixed first, descriptor workflow
    # phases (first-appearance table order == PHASE_ORDER), meta single last.
    events = [_e(9, "run_status", payload={"status": "done"})]
    out = derive_steps(events, {}, WF)
    assert _row_seq(out) == ["bootstrap", "design", "plan", "setup",
                             "implement", "review", "finish", "meta"]
    assert all(r["status"] == "unobserved" for r in out["phases"])


def test_real_superpowers_workflow_end_to_end():
    from argus.adapters.superpowers import WORKFLOW
    marker_re = re.compile(r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*")
    events = [
        _mk(1, ts="2026-12-02T09:00:01"),
        _mk(2, ts="2026-12-02T09:01:00"),
        _mk(3, ts="2026-12-02T09:02:00"),
        _mk(4, worker="w-sub", ts="2026-12-02T09:03:00"),
        _e(5, "worker_status", worker="w-sub", payload={"status": "done"}),
        _e(6, "run_status", payload={"status": "done"}),
    ]
    texts = {1: '{"name": "superpowers:brainstorming"}',
             2: '{"name": "superpowers:writing-plans"}',
             3: '{"name": "superpowers:executing-plans"}',
             4: 'delegate: follow superpowers:test-driven-development now'}
    mbe = {f"e{s}": extract_markers(texts[s], marker_re) for s in texts}
    out = derive_steps(events, mbe, WORKFLOW)
    rows = _phase_rows(out)
    assert _row_seq(out) == ["bootstrap", "design", "plan", "setup",
                             "implement", "review", "finish", "meta"]
    assert rows["design"]["status"] == "done"
    assert rows["plan"]["status"] == "done"
    assert rows["implement"]["status"] == "done"   # root + child both done
    assert rows["setup"]["status"] == "unobserved"
    assert rows["implement"]["instances"][1]["worker_id"] == "w-sub"
    assert rows["implement"]["instances"][1]["skill"] == "test-driven-development"
    assert out["order_notes"] == []


# ---------------------------------------------------- classify_recognition

def _run_done():
    return [_e(1, "run_status", payload={"status": "done"})]


@pytest.mark.parametrize("events,resolved,want", [
    # recognized comes from evidence, not from status:
    (None, True, "recognized"),                    # None -> any run
    (_run_done(), True, "recognized"),
    ([], True, "recognized"),                     # ladder order pin
    # insufficient-evidence arm (never silently unrecognized):
    ([_e(1, "message")], False, "insufficient-evidence"),          # no run_status
    ([_e(1, "run_status", payload={"status": "running"})], False,
     "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "interrupted"})], False,
     "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "timed_out"})], False,
     "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "unknown"})], False,
     "insufficient-evidence"),                     # off-vocabulary: never guesses
    # unrecognized arm (terminal end observed, zero evidence):
    ([_e(1, "run_status", payload={"status": "done"})], False, "unrecognized"),
    ([_e(1, "run_status", payload={"status": "failed"})], False, "unrecognized"),
    ([_e(1, "run_status", payload={"status": "running"}),
      _e(2, "run_status", payload={"status": "done"})], False, "unrecognized"),
    # latest = by SEQ, not by value-precedence:
    ([_e(2, "run_status", payload={"status": "running"}),
      _e(1, "run_status", payload={"status": "done"})], False,
     "insufficient-evidence"),
    # defensive cell (store-level only):
    ([], False, "unknown"),
], ids=lambda v: str(v) if not isinstance(v, list) else "ev")
def test_recognition_matrix(events, resolved, want):
    evs = _run_done() if events is None else events
    assert classify_recognition(evs, resolved) == want


def test_recognition_status_events_only_from_run_status_kind():
    # worker_status is not a run end: run with only worker_status + zero
    # evidence stays insufficient-evidence.
    evs = [_e(1, "worker_status", worker="w", payload={"status": "done"})]
    assert classify_recognition(evs, False) == "insufficient-evidence"


# ------------------------------- classify_recognition — conflicts (v0.0.7.1 T1)

@pytest.mark.parametrize("evs,resolved,conflicts,want", [
    # ambiguous ONLY inside the recognized arm, ONLY with >1 strong adapter:
    (_run_done(), True, ["fakeflow", "superpowers"], "ambiguous"),
    (_run_done(), True, ["superpowers"], "recognized"),   # len 1 = no conflict
    (_run_done(), True, [], "recognized"),                # empty = no signal
    (_run_done(), True, None, "recognized"),              # legacy call shape
    # unresolved runs never consume the signal (ladder arms untouched):
    ([_e(1, "run_status", payload={"status": "done"})], False,
     ["a", "b"], "unrecognized"),
    ([_e(1, "message")], False, ["a", "b"], "insufficient-evidence"),
    ([], False, ["a", "b"], "unknown"),                   # defensive cell wins
])
def test_recognition_conflicts_branch(evs, resolved, conflicts, want):
    assert classify_recognition(evs, resolved, conflicts=conflicts) == want


# ------------------------------------------------------- derive_verification

def _terminal_call(seq, command, *, ts=None):
    return _e(seq, "tool_call", ts=ts or f"2026-12-02T09:0{seq}:00",
              payload={"name": "terminal",
                       "args_excerpt": json.dumps({"command": command})})


def test_verification_test_observed_ok_passthrough():
    call = _e(1, "tool_call", ts="2026-12-02T09:00:01",
               payload={"name": "terminal",
                        "args_excerpt": '{"command": "python -m pytest -q"}'})
    res = _e(2, "tool_result", ts="2026-12-02T09:00:09",
             payload={"name": "terminal", "ok": True})
    hints = derive_verification([call, res],
                                {"e1": call["payload"]["args_excerpt"]},
                                VERIFICATION_PATTERNS)
    assert hints == [{"hint": "test-observed", "event_id": "e1",
                      "ts": "2026-12-02T09:00:01", "ok": True}]


def test_verification_ok_false_and_unanswered_none():
    call = _e(1, "tool_call", payload={"name": "terminal",
               "args_excerpt": '{"command": "npm test"}'})
    res = _e(2, "tool_result", payload={"name": "terminal", "ok": False})
    hints = derive_verification([call, res], {"e1": call["payload"]["args_excerpt"]},
                                VERIFICATION_PATTERNS)
    assert hints[0]["ok"] is False
    # unanswered -> ok None (JSON null), never defaulted True/False
    lone = derive_verification([_e(1, "tool_call",
                                  payload={"name": "terminal",
                                           "args_excerpt": "cargo test"})],
                               {"e1": "cargo test"}, VERIFICATION_PATTERNS)
    assert lone == [{"hint": "test-observed", "event_id": "e1",
                     "ts": "2026-12-02T09:00:00", "ok": None}]


def test_verification_vcs_observed_and_both_patterns():
    call = _e(1, "tool_call", payload={"name": "terminal",
               "args_excerpt": "git commit -m wip && npm run test"})
    raws = {"e1": call["payload"]["args_excerpt"]}
    hints = derive_verification([call], raws, VERIFICATION_PATTERNS)
    assert [h["hint"] for h in hints] == ["test-observed", "vcs-observed"]
    assert all(h["event_id"] == "e1" for h in hints)


def test_verification_beyond_200_chars_still_hits():
    # §5.3: sweep runs on RAW FULL TEXT — a command past the canonical
    # 200-char excerpt cap must not be a miss surface.
    text = "f" * 300 + "pytest tests/test_steps_pure.py -q"
    call = _e(1, "tool_call", payload={"name": "terminal", "args_excerpt": "f" * 200})
    hints = derive_verification([call], {"e1": text}, VERIFICATION_PATTERNS)
    assert [h["hint"] for h in hints] == ["test-observed"]


def test_verification_fifo_pairing_two_calls():
    c1 = _e(1, "tool_call", payload={"name": "terminal",
           "args_excerpt": "pytest a"})
    c2 = _e(3, "tool_call", payload={"name": "terminal",
           "args_excerpt": "pytest b"})
    r1 = _e(2, "tool_result", payload={"name": "terminal", "ok": True})
    r2 = _e(4, "tool_result", payload={"name": "terminal", "ok": False})
    raws = {"e1": "pytest a", "e3": "pytest b"}
    hints = derive_verification([c1, r1, c2, r2], raws, VERIFICATION_PATTERNS)
    assert {h["event_id"]: h["ok"] for h in hints} == {"e1": True, "e3": False}


def test_verification_result_event_hit_uses_own_ok():
    # command text surfacing on a result row: its ok is the event's own value
    res = _e(2, "tool_result", ts="2026-12-02T09:00:05",
             payload={"name": "terminal", "ok": True})
    hints = derive_verification([res], {"e2": "running vitest ..."},
                                VERIFICATION_PATTERNS)
    assert hints == [{"hint": "test-observed", "event_id": "e2",
                      "ts": "2026-12-02T09:00:05", "ok": True}]


def test_verification_ok_semantics_unified_both_paths():
    # F-T1-R8: ONE rule for both carriers — ok = the tool_result payload's
    # ok when a result exists; None when there is nothing to reference
    # (unanswered call, or a result whose source never said ok). The old
    # asymmetry (missing ok -> False on the call-pair path but None on the
    # own-hit path) is a guess; absence is absence (ADR-0002).
    call = _e(1, "tool_call", payload={"name": "terminal",
               "args_excerpt": "pytest x"})
    silent = _e(2, "tool_result", payload={"name": "terminal"})  # no ok key
    paired = derive_verification([call, silent], {"e1": "pytest x"},
                                 VERIFICATION_PATTERNS)
    assert paired == [{"hint": "test-observed", "event_id": "e1",
                       "ts": "2026-12-02T09:00:00", "ok": None}]
    own = derive_verification([_e(3, "tool_result",
                                  payload={"name": "terminal"})],
                              {"e3": "pytest y"}, VERIFICATION_PATTERNS)
    assert own[0]["ok"] is None            # same answer on the own-hit path
    # a result that DOES say ok=False keeps False on both paths:
    said_false = _e(2, "tool_result", payload={"name": "terminal",
                                               "ok": False})
    p2 = derive_verification([_e(1, "tool_call", payload={
                                  "name": "terminal",
                                  "args_excerpt": "pytest x"}), said_false],
                              {"e1": "pytest x"}, VERIFICATION_PATTERNS)
    assert p2[0]["ok"] is False
    o2 = derive_verification([said_false], {"e2": "pytest z"},
                             VERIFICATION_PATTERNS)
    assert o2[0]["ok"] is False


def test_verification_no_match_and_missing_raw_is_empty():
    msg = _e(1, "message", payload={"role": "user", "text": "hello"})
    assert derive_verification([msg], {}, VERIFICATION_PATTERNS) == []
    assert derive_verification([msg], {"e1": "just prose"},
                               VERIFICATION_PATTERNS) == []


def test_verification_patterns_are_design_verbatim():
    # v0.0.10 M7 (DEBT.md pool 4): the test-observed vocabulary MOVED
    # VERBATIM to the single global policy module (check_grammars.
    # TEST_OBSERVED_PATTERN); this design-§5.3 pin stays ENFORCED here on
    # the public steps surface (byte-identical), with the single-source
    # leg added in tests/test_v010_m7_debt.py.
    # v0.0.10 M8 amendment (this knife's mandate, §9 平面歸屬法 + owner
    # 12/07 「越多越好」): the §5.3 core is PINNED AS THE FROZEN PREFIX of
    # the pattern and the design's runner vocabulary ADDS cite-verified
    # alternation arms after it. The verbatim-preservation duty now
    # binds the core bytes (prefix assert below), not the closed world
    # of five runners — the openapi hints description always declared
    # the value space open ("test-observed, vcs-observed — open string
    # value space"), and no wire enum moved.
    assert set(VERIFICATION_PATTERNS) == {"test-observed", "vcs-observed"}
    _core = r"pytest|npm (run )?test|cargo test|vitest|jest"
    assert VERIFICATION_PATTERNS["test-observed"].pattern.startswith(_core)
    assert VERIFICATION_PATTERNS["vcs-observed"].pattern == \
        r"git commit|push|merge|rebase"
    # table-driven arms of both regexes, verbatim vocabulary:
    t = VERIFICATION_PATTERNS["test-observed"].search
    assert all(t(s) for s in ("python -m pytest -q", "npm test", "npm run test",
                              "cargo test", "npx vitest run", "jest --ci"))
    assert not t("latest suggestions") and not t("conttest")
    v = VERIFICATION_PATTERNS["vcs-observed"].search
    assert v("git commit -m x") and v("git push origin main")
    assert v("do the merge now") and v("git rebase -i HEAD~2")
    assert not v("git status") and not v("git log")
    # M8 arms ride the same search plane (full expansion pinned in
    # tests/test_v010_m8_runners.py::test_test_observed_pattern_extends_
    # design_core — including the negatives this knife must not widen
    # into: approved/provenance/proves stay silent).
    assert all(t(s) for s in ("bundle exec rspec spec",
                              "dotnet test", "mvn -q test",
                              "./mvnw -q test",
                              "python -m unittest discover",
                              "npx mocha"))


# ------------------------------------------- registry workflow slice (mirror)

def test_registry_workflows_bridge_and_live_aggregate():
    from argus.adapters.superpowers import WORKFLOW
    from argus.backend import runtimes_registry as reg

    assert reg.adapter_workflow("superpowers") is WORKFLOW
    agg = reg.workflows()
    assert agg is reg.workflows()          # live object, identity stable
    assert agg["superpowers"] is WORKFLOW
    assert reg.lookup("hermes").workflows["superpowers"] is WORKFLOW


def test_registry_workflow_conflict_and_withdrawal():
    from argus.adapters.superpowers import WORKFLOW
    from argus.backend import runtimes_registry as reg

    other = {"made-up": "implement"}
    spec = reg.RuntimeSpec(runtime_id="t1-fake", canonicalize=lambda raw: [],
                           workflows={"superpowers": other})
    with pytest.raises(ValueError):
        reg.register(spec)
    assert "t1-fake" not in reg.RUNTIMES
    assert reg.workflows()["superpowers"] is WORKFLOW

    # same adapter id + SAME dict object is not a conflict (mirror rule).
    # NOTE: withdrawal is by adapter id (exact fingerprint semantics), so the
    # restore below re-registers the built-in spec afterwards.
    hermes_spec = reg.lookup("hermes")
    same = reg.RuntimeSpec(runtime_id="t1-fake2", canonicalize=lambda raw: [],
                           workflows={"superpowers": WORKFLOW})
    try:
        reg.register(same)
    finally:
        assert reg.unregister("t1-fake2") is same
        reg.register(hermes_spec)
    assert reg.workflows()["superpowers"] is WORKFLOW  # hermes owns it again


def test_new_runtime_can_contribute_own_workflow_id():
    from argus.backend import runtimes_registry as reg

    wf = {"step-a": "design"}
    spec = reg.RuntimeSpec(runtime_id="t1-fake3", canonicalize=lambda raw: [],
                           workflows={"some-new-methodology": wf})
    try:
        reg.register(spec)
        assert reg.workflows()["some-new-methodology"] is wf
    finally:
        reg.unregister("t1-fake3")
    assert "some-new-methodology" not in reg.workflows()
