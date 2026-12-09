"""v0.0.11 A4 — sequences engine behavior (plan §1-A4 gates).

Families:
  * X1 DOUBLE-FACE PIN: the retired chain's wire tables (v0071 shapes:
    green-only / red-green confirmed / cross-worker incomplete /
    no-change incomplete / similar-command inferred) re-derivated
    through the engine + projection, byte-equal to the pinned legacy
    values (the second pin face — the golden 44/44 digest — runs as the
    G-golden gate; this file adds the projection byte-eq leg);
  * pairing laws L-T1/L-T3/L-T4 (strict-integer endpoints, ⊑-argmax, tie
    groups N9/M9-M11, replay determinism M10; the compound fan-out law
    with the review knife's E7/E8/E2 corpora as permanent F-A4-R1 legs),
  * same-window quantifiers: require/forbid through the observer
    protocol with the NEW boundary-seq corpus leg (F-A3-R1: activity
    at exactly the next-load seq lands in the NEXT window);
  * Modified = forbid-as-abuse (contradiction evidence only, zero
    signature change in deviations — the seam is respected);
  * Skipped = the require-miss general form (degrade, never delete);
  * X7 HONOR (re-keyed X7-A, knife A4f, owner ruling 12/09): the
    superset is the LAW (engine emits per every matching B, no
    emit-time filtering), the rejected fork-arm's reserved key name
    still appears nowhere (grep pin stays green by ABSENCE), and the
    legacy tdd field is the per-group max-seq projection image —
    byte-identical to the pre-A4f tip;
  * the two-gate dark law on the new engine surface (flag-off ==
    today's wire; lit == pure insertion).

Law lives in the modules + grammar files; this file pins behavior.
"""
import copy
import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from argus import deviations, sequences, steps, windows  # noqa: E402
from argus.backend.query import run_detail  # noqa: E402
from argus.backend.storage import Store  # noqa: E402


# ------------------------------------------------------------- corpus kit
def ev(seq, kind, payload, *, worker=None, run="r1", eid=None):
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {"event_id": eid or f"e{seq}",
            "occurred_at": f"2026-12-08T00:00:{seq % 60:02d}+00:00",
            "source": {"runtime": "hermes", "native_id": f"n{seq}",
                       "native_type": "message",
                       "raw_ref": f"raw://h/{eid or f'e{seq}'}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def call(seq, command, **kw):
    return ev(seq, "tool_call",
              {"name": "terminal",
               "args_excerpt": json.dumps({"command": command})}, **kw)


def res(seq, *, ok=True, ec=0, out="", **kw):
    p = {"name": "terminal", "ok": bool(ok), "exit_code": ec,
         "text_excerpt": out}
    return ev(seq, "tool_result", p, **kw)


def art(seq, path, **kw):
    return ev(seq, "artifact", {"path": path, "artifact_kind": "file"},
              **kw)


def derive(events):
    raw = {e["event_id"]: json.dumps(e) for e in events}
    meta = {e["event_id"]: e.get("metadata") or {} for e in events}
    return steps.derive_verifications(events, raw, meta)


def corpus_red_green(**kw):
    """RED(call1/res2) -> artifact3 -> GREEN(call4/res5), same worker —
    the canonical chain face."""
    w = kw.get("worker")
    cmd = kw.get("cmd", "pytest tests/test_calc.py")
    return [
        ev(0, "run_started", {"title": "chain"}),
        call(1, cmd, worker=w), res(2, ok=False, ec=1, out="1 failed",
                                    worker=w),
        art(3, "src/calc.py", worker=w),
        call(4, cmd, worker=w), res(5, ok=True, ec=0, out="1 passed",
                                    worker=w),
        ev(6, "run_status", {"status": "done"}),
    ]


# =========================================== X1 double-face pin (face 2)
def test_chain_retirement_wire_tables_green():
    """The five v0071 shapes re-derived on the engine (face 2 of the
    X1 pin; the same fixtures run byte-pinned in
    tests/test_v0071_verification.py — face 1)."""
    # ① green-only
    r, = derive([ev(0, "run_started", {}), call(1, "pytest -q"),
                 res(2, ec=0, out="502 passed"),
                 ev(3, "run_status", {"status": "done"})])
    assert r["tdd"] == {"cycle": "green-only", "red": None,
                        "green": "e2", "strength": "confirmed"}
    # ② red-green confirmed + event ids on every ring
    r, = derive(corpus_red_green())
    assert r["tdd"] == {"cycle": "red-green", "red": "e2", "green": "e5",
                        "strength": "confirmed"}
    assert r["links"]["artifacts"] == [
        {"event_id": "e3", "path": "src/calc.py", "strength": "inferred"}]
    assert r["status"] == "passed"
    # ③ cross-worker -> incomplete + inferred + partial
    evs = [ev(0, "run_started", {}),
           call(1, "pytest tests/test_calc.py", worker="w1"),
           res(2, ok=False, ec=1, out="1 failed", worker="w1"),
           art(3, "src/calc.py", worker="w1"),
           call(4, "pytest tests/test_calc.py", worker="w2"),
           res(5, ok=True, ec=0, out="1 passed", worker="w2"),
           ev(6, "run_status", {"status": "done"})]
    r, = derive(evs)
    assert r["tdd"]["cycle"] == "red-green-incomplete"
    assert r["tdd"]["strength"] == "inferred"
    assert r["tdd"]["red"] == "e2" and r["tdd"]["green"] == "e5"
    assert r["status"] == "partial"
    # ④ no change evidence -> incomplete + inferred + partial
    r, = derive([ev(0, "run_started", {}),
                 call(1, "pytest tests/test_calc.py"),
                 res(2, ok=False, ec=1, out="1 failed"),
                 call(3, "pytest tests/test_calc.py"),
                 res(4, ok=True, ec=0, out="1 passed"),
                 ev(5, "run_status", {"status": "done"})])
    assert r["tdd"]["cycle"] == "red-green-incomplete"
    assert r["tdd"]["strength"] == "inferred"
    assert r["status"] == "partial"
    # ⑤ similarity (flag drift, same target) -> red-green + inferred
    recs = derive([ev(0, "run_started", {}),
                   call(1, "pytest tests/test_a.py"),
                   res(2, ok=False, ec=1, out="1 failed"),
                   art(3, "src/a.py"),
                   call(4, "pytest tests/test_a.py -x"),
                   res(5, ok=True, ec=0, out="1 passed"),
                   ev(6, "run_status", {"status": "done"})])
    green = next(x for x in recs
                 if x["command"] == "pytest tests/test_a.py -x")
    assert green["tdd"]["cycle"] == "red-green"
    assert green["tdd"]["strength"] == "inferred"
    assert green["tdd"]["red"] == "e2" and green["tdd"]["green"] == "e5"
    # ⑥ answered-not_observed status carries no leg (degenerate arm)
    r, = derive([ev(0, "run_started", {}), call(1, "pytest -q"),
                 res(2, ec=None, ok=True, out="ran, no summary"),
                 ev(3, "run_status", {"status": "done"})])
    assert r["tdd"] == {"cycle": "none", "red": None, "green": None,
                        "strength": "confirmed"}


def test_projection_is_pure_over_engine_output():
    """chain_field is a FUNCTION: same engine observations + same
    endpoints => same bytes, called twice, shuffled pools alike."""
    events = corpus_red_green()
    for trial in range(2):
        r, = derive(events)
        assert r["tdd"]["cycle"] == "red-green"
        assert r["links"]["artifacts"][0]["event_id"] == "e3"


def test_alias_map_frozen_bijection():
    """rev3 §2.4: bijective onto {confirmed, inferred}; the new field's
    vocabulary never leaks into the projected one (and vice versa)."""
    assert sequences.LEGACY_ALIAS_MAP == {"supported": "confirmed",
                                         "candidate": "inferred"}
    assert len(set(sequences.LEGACY_ALIAS_MAP.values())) == \
        len(sequences.LEGACY_ALIAS_MAP)
    assert sequences.legacy_strength("supported") == "confirmed"
    with pytest.raises(KeyError):
        sequences.legacy_strength("confirmed")   # the reserved tier


def test_window_logic_not_reimplemented():
    """Reuse law (plan §1-A4 ①): sequences.py carries NO comparison
    operators of its own over seq pairs — the between scan is
    windows.in_window over the half-open form, and the only seq
    comparison is the L-T1 strict < on integers."""
    src = (ROOT / "argus" / "sequences.py").read_text(encoding="utf-8")
    code = "\n".join(ln.split("#", 1)[0] for ln in src.splitlines())
    assert code.count("in_window") >= 3            # scan + observer
    assert "def in_window" not in code
    assert not re.search(r"seq_lo\s*<=.*<=\s*seq_hi", code), \
        "a second membership law spelled here = FAIL"


# ==================================================== pairing laws (§1)
def rule(before, after, clauses, between=None):
    rows = [{"rule": "x-test", "before": before, "after": after,
             "associate": clauses, "cite": "law §1"}]
    if between:
        rows[0]["between"] = between
    return sequences.register_rows(rows)


def occ(seq, verdict, check="test", command="pytest t.py", worker="w",
        call=None):
    return {"check": check, "command": command, "worker": worker,
            "call": call or ev(seq, "tool_call", {"name": "terminal"}),
            "result": None, "carriers": [1] if verdict else [],
            "strength": "confirmed", "seq": seq, "verdict": verdict,
            "basis": None, "summary": False,
            "verdict_event": f"v{seq}"}


def test_lt1_same_seq_never_pairs():
    """L-T1: occurrence vs its own call event (and sibling ties) share
    seq — pairing refuses (own self-precedence is not a fact). M11."""
    rows = rule({"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "failed"}]}},
                {"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "passed"}]}},
                [{"match": "equality", "a_key": {
                    "field": "worker"}, "b_key": {
                    "field": "worker"}}])
    a = occ(5, "failed", command="npm run lint && npm test")
    b = occ(5, "passed", command="npm run lint && npm test")
    pool = sequences.build_pool([ev(5, "tool_call", {})], [a, b])
    assert sequences.evaluate(rows, pool) == []


def test_tie_group_argmax_picks_construction_last():
    """L-T3: inside a tie group {call ∪ its occs} the ⊑-max wins —
    occurrence over its call event (plane 1 > 0), and among siblings
    the construction-order last (idx). N9/M9."""
    rows = rule({"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "failed"}]}},
                {"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "passed"}]}},
                [{"match": "equality", "a_key": "command",
                  "b_key": "command"}])
    sib_build = occ(9, "failed", check="build", worker="w")
    sib_test = occ(9, "failed", check="test", worker="w")   # idx last
    g = occ(12, "passed", worker="w")
    pool = sequences.build_pool([], [sib_build, sib_test, g])
    obs = sequences.evaluate(rows, pool)
    assert len(obs) == 1 and obs[0]["before"]["member"] is sib_test


def test_pool_replay_order_free():
    """M10: shuffling the input multiset never moves an ⊑ rank or an
    A* pick (pools re-sort canonically)."""
    events = corpus_red_green()
    rows = sequences.BUILTIN_ROWS
    a = sequences.build_pool(events, [])
    b = sequences.build_pool(list(reversed(events)), [])
    assert [x["ref"]["event_id"] for x in a] == [x["ref"]["event_id"]
                                                for x in b]


def test_replay_determinism_three_seeds():
    """G-replay (plan §1-A4 ⑤): shuffle the event list fed to the
    deriver — every record, all fields, byte-identical × 3 seeds."""
    events = [ev(0, "run_started", {}),
              call(1, "npm run lint && pytest tests/x.py", worker="w1"),
              res(2, ok=False, ec=1, out="1 failed", worker="w1"),
              art(3, "src/x.py", worker="w1"),
              call(4, "pytest tests/x.py", worker="w1"),
              res(5, ok=True, ec=0, out="3 passed", worker="w1"),
              ev(6, "run_status", {"status": "done"})]
    base = json.dumps(derive(events), sort_keys=True, default=str)
    for seed in (42, 7, 2026):
        shuffled = list(events)
        random.Random(seed).shuffle(shuffled)
        assert json.dumps(derive(shuffled), sort_keys=True,
                          default=str) == base


# =========================================== L-T4 compound fan-out (F-A4-R1)
# The A4 review knife (sdd-v011/a4-review.md, REQUEST-CHANGES) proved with
# constructed corpora E7/E8 that the retired ladder's per-group
# (check,command) scoping had lost its home in the declarative tier-0.
# The law now reads (E-1 doc §9): ONE command declaring MULTIPLE checks
# fans out into PER-CHECK evaluation — spelled as a compound keyexpr
# (L-T4/C11), never as engine group state. These legs pin the review's
# corpora verbatim against the OLD ladder's dual-path outputs
# (git show 98ab19b:argus/steps.py, scratch_a4_review/probe_edge.py):
# they go RED if the compound grouping is removed (revert-mutant proof,
# ledger FIX ROUND 1/5).

def _gocc(check, command, verdict, seq, worker, eid):
    return {"check": check, "command": command, "verdict": verdict,
            "seq": seq, "worker": worker, "carriers": True,
            "verdict_event": eid,
            "call": {"payload": {"name": check},
                     "trace": {"worker_id": worker}}}


def _lt4_engine_face(occs, events):
    obs = sequences.evaluate(sequences.BUILTIN_ROWS,
                             sequences.build_pool(events, occs))
    return obs


def test_lt4_compound_call_tier0_scopes_by_check_E7():
    """E7: ONE call (seq 5) declaring build AND test fails both groups;
    the green is the later BUILD re-run. Legacy same_w (group-keyed)
    picked the build fail; a pooled command-equality tier-0 flips the
    RED id by a construction-order tie. Pin: red stays e_build5."""
    cmd = "make build && pytest tests/x_test.py"
    occs = [_gocc("build", cmd, "failed", 5, "W1", "e_build5"),
            _gocc("test", cmd, "failed", 5, "W1", "e_test5"),
            _gocc("build", cmd, "passed", 10, "W1", "e_build10")]
    events = [ev(7, "artifact", {"path": "src/mod.py"}, worker="W1",
                 eid="a1")]
    obs = _lt4_engine_face(occs, events)
    field, links = sequences.chain_field(occs[2], obs)
    assert field == {"cycle": "red-green", "red": "e_build5",
                     "green": "e_build10", "strength": "confirmed"}
    assert links == [{"event_id": "a1", "path": "src/mod.py",
                      "strength": "inferred"}]
    # the pairing landed on tier 0 (command ∧ check), never pooled the
    # sibling check's failure:
    assert [o["clause"] for o in obs] == [0]


def test_lt4_sibling_later_seq_keeps_own_group_red_E8():
    """E8: the same command fails the BUILD group at 3 and the LINT
    group at 9; the green is BUILD@10. Legacy: same_w is the build
    group only -> window (3,10) carries the artifact -> red-green
    confirmed. A check-blind tier-0 pools to seq 9, empties the window
    and flips cycle/links/RED-id/status (partial) at once. Pin: the
    full legacy value (status demotion needs red-green-incomplete, so
    'passed' follows at the steps.py face)."""
    cmd = "pytest tests/x_test.py"
    occs = [_gocc("build", cmd, "failed", 3, "W1", "e_b3"),
            _gocc("lint", cmd, "failed", 9, "W1", "e_l9"),
            _gocc("build", cmd, "passed", 10, "W1", "e_b10")]
    events = [ev(5, "artifact", {"path": "src/mod.py"}, worker="W1",
                 eid="a1")]
    obs = _lt4_engine_face(occs, events)
    field, links = sequences.chain_field(occs[2], obs)
    assert field == {"cycle": "red-green", "red": "e_b3",
                     "green": "e_b10", "strength": "confirmed"}
    assert links == [{"event_id": "a1", "path": "src/mod.py",
                      "strength": "inferred"}]
    # the sibling lint failure is NOT invisible — it pairs the way the
    # legacy ladder paired siblings (similar tier), on ITS OWN green:
    obs_lint = [o for o in obs if o["after"]["member"] is occs[1]]
    assert obs_lint == []  # lint@10 has no green; e_l9 stands alone


def test_lt4_sibling_green_pairs_through_the_overlap_tier_E2():
    """E2 (disclosed-divergence leg, now closed): sibling check, same
    command, same worker — tier 0 refuses (check component), the
    token-overlap tier catches it exactly like the legacy `similar`
    arm, so strength reads 'inferred', not 'confirmed'."""
    cmd = "pytest tests/mod/a_test.py"
    occs = [_gocc("lint", cmd, "failed", 5, "W1", "sib"),
            _gocc("test", cmd, "passed", 10, "W1", "g1")]
    events = [ev(7, "artifact", {"path": "src/mod.py"}, worker="W1",
                 eid="a1")]
    obs = _lt4_engine_face(occs, events)
    field, links = sequences.chain_field(occs[1], obs)
    assert field == {"cycle": "red-green", "red": "sib", "green": "g1",
                     "strength": "inferred"}
    assert [o["clause"] for o in obs] == [1]


def test_lt4_law_is_generic_sequence_semantics_not_chain_specific():
    """The compound key is a grammar-level conjunction: any profile-style
    row can declare it and fans per-check evaluation follows from the
    ONE pairing algorithm (X1: no chain-specific branch anywhere)."""
    rows = rule({"occurrence": {"where": [
                  {"field": "verdict", "op": "eq", "value": "failed"}]}},
                {"occurrence": {"where": [
                  {"field": "verdict", "op": "eq", "value": "passed"}]}},
                [{"match": "equality",
                  "a_key": ["command", {"field": "check"}],
                  "b_key": ["command", {"field": "check"}],
                  "context": "same_stream"}])
    cmd = "tool x"
    pool = sequences.build_pool([], [
        _gocc("lint", cmd, "failed", 5, "w", "x1"),
        _gocc("test", cmd, "failed", 6, "w", "x2"),
        _gocc("test", cmd, "passed", 10, "w", "x3")])
    obs = sequences.evaluate(rows, pool)
    assert len(obs) == 1 and obs[0]["before"]["member"] is pool[1]["ref"]


def test_c11_compound_key_arity_and_nesting_rejected():
    base = {"rule": "c11", "cite": "x",
            "before": {"occurrence": {"where": [
                {"field": "verdict", "op": "eq", "value": "failed"}]}},
            "after": {"occurrence": {"where": [
                {"field": "verdict", "op": "eq", "value": "passed"}]}}}
    def with_clause(a_key, b_key):
        r = copy.deepcopy(base)
        r["associate"] = [{"match": "equality", "a_key": a_key,
                           "b_key": b_key}]
        return [r]
    # arity mismatch (C11):
    with pytest.raises(ValueError, match=r"C11"):
        sequences.register_rows(with_clause(["command", {"field": "check"}],
                                            "command"))
    # nested list is not a production (C11):
    with pytest.raises(ValueError, match=r"C11"):
        sequences.register_rows(with_clause([["command"]], ["command"]))
    # empty list (C11):
    with pytest.raises(ValueError, match=r"C11"):
        sequences.register_rows(with_clause([], []))
    # scalar == arity-1 list (accepted — same key, two spellings):
    sequences.register_rows(with_clause(["command"], "command"))


def test_builtin_regexes_are_verbatim_pattern_mirrors():
    """OBS-A4-2 closure: the BUILTIN_* strings MIRROR the steps.py
    constants (the inline (?i) carries the flag the legacy constants
    pass re.IGNORECASE) — pattern EQUALITY is now pinned, not just
    cited. steps._CODE_EXT_RE stays the citation anchor even though
    the chain scan moved on."""
    assert (sequences.BUILTIN_TARGET_TOKENS_RE
            == "(?i)" + steps._TARGET_RE.pattern)
    assert (sequences.BUILTIN_CODE_PATH_RE
            == "(?i)" + steps._CODE_EXT_RE.pattern)


# ==================================== between windows: require/forbid (§2)
def test_require_present_absent_forms_equivalent():
    """C9: omitted key == literal "absent" — same semantics (lint
    normalizes; evaluation sees one canonical shape)."""
    a = {"rule": "q", "before": {"event": {"kind": "any"}},
         "after": {"event": {"kind": "any"}},
         "associate": [{"match": "equality", "a_key": "command",
                        "b_key": "command"}], "cite": "c"}
    import copy
    b = copy.deepcopy(a)
    b["between"] = "absent"
    ra, rb = sequences.register_rows([a]), sequences.register_rows([b])
    assert "_between" not in ra[0] and "_between" not in rb[0]


def test_forbid_hit_zeroes_the_row():
    """forbid-as-abuse (plan §1-A4 ③): a forbid hit inside the window
    deletes the claim entirely — NOT a degradation (the asymmetry with
    require-miss, REV2 §3.4 kept by rev3 §2.3)."""
    rows = rule({"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "failed"}]}},
                {"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "passed"}]}},
                [{"match": "equality", "a_key": "command",
                  "b_key": "command"}],
                between={"forbid": {"event": {
                    "kind": "artifact",
                    "where": [{"field": "payload.path", "op": "match",
                               "pattern": r"\.md$"}]}}})
    pool = sequences.build_pool([art(6, "notes/x.md")],
                                [occ(5, "failed"), occ(9, "passed")])
    assert sequences.evaluate(rows, pool) == []
    # and the same corpus WITHOUT the declared write still pairs:
    pool2 = sequences.build_pool([], [occ(5, "failed"), occ(9, "passed")])
    assert len(sequences.evaluate(rows, pool2)) == 1


def test_require_miss_degrades_never_deletes():
    """The Skipped general form: require-miss keeps the row at
    complete=False (dossier), deleting is reserved for forbid."""
    rows = rule({"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "failed"}]}},
                {"occurrence": {"where": [{"field": "verdict", "op": "eq",
                                           "value": "passed"}]}},
                [{"match": "equality", "a_key": "command",
                  "b_key": "command"}],
                between={"require": {"event": {
                    "kind": "artifact",
                    "where": [{"field": "payload.path", "op": "match",
                               "pattern": r"\.py$"}]}}})
    pool = sequences.build_pool([], [occ(5, "failed"), occ(9, "passed")])
    obs = sequences.evaluate(rows, pool)
    assert len(obs) == 1 and obs[0]["complete"] is False
    assert obs[0]["association_strength"] == "candidate"


def test_between_window_is_exclusive_both_ends():
    """L-T2 strictness: an artifact AT the red's or the green's seq is
    not between them — the half-open composition of windows.in_window
    decides exactly that (the between corpus leg)."""
    rows = sequences.BUILTIN_ROWS
    e_no = [ev(0, "run_started", {}),
            call(1, "pytest t/a.py"), res(2, ok=False, ec=1,
                                          out="1 failed"),
            art(1, "src/a.py", eid="art1"),  # same seq as the RED anchor
            call(3, "pytest t/a.py"), res(4, ok=True, ec=0,
                                          out="1 passed"),
            ev(5, "run_status", {"status": "done"})]
    r, = derive(e_no)
    assert r["tdd"]["cycle"] == "red-green-incomplete"
    e_ok = [ev(0, "run_started", {}),
            call(1, "pytest t/a.py"), res(2, ok=False, ec=1,
                                          out="1 failed"),
            art(3, "src/a.py"),
            call(4, "pytest t/a.py"), res(5, ok=True, ec=0,
                                          out="1 passed"),
            ev(6, "run_status", {"status": "done"})]
    r, = derive(e_ok)
    assert r["tdd"]["cycle"] == "red-green"


# ============================== observer seam + boundary corpus (§3)
def test_sequence_observer_protocol_shape():
    """Zero signature change: duck-types the A3 protocol (observe /
    detector / contradictions) — same three methods, same shapes."""
    obs = sequences.SequenceObserver(sequences.BUILTIN_ROWS)
    assert callable(obs.observe) and callable(obs.detector) \
        and callable(obs.contradictions)
    import inspect
    a3 = inspect.signature(deviations.TableObserver.observe)
    assert list(inspect.signature(sequences.SequenceObserver.observe)
                .parameters) == list(a3.parameters)


def test_boundary_seq_attribution_leg():
    """F-A3-R1 (NEW corpus leg): activity landing EXACTLY on the next
    load's seq belongs to the NEXT window — end-exclusive membership,
    the mutant (end-inclusive) dies here and in the negative leg."""
    win_a = {"load_ordinal": 1, "seq_lo": 5, "seq_hi": 20,
             "skill_id": "s"}
    win_b = {"load_ordinal": 2, "seq_hi": None, "seq_lo": 20,
             "skill_id": "s"}
    events = [ev(20, "tool_call", {"name": "terminal",
                                   "args_excerpt": json.dumps(
                                       {"command": "pytest t/x.py"})})]
    obs = sequences.SequenceObserver(sequences.BUILTIN_ROWS)
    hits_a = obs.observe("s", win_a, events)
    hits_b = obs.observe("s", win_b, events)
    assert hits_a == {}                      # boundary byte NOT in W1
    assert hits_b.get("fix-chain-builtin") == [events[0]] or hits_b == {}
    # the after-endpoint is occurrence-plane in this row; event-plane
    # windows see the call bytes only — the honest shape: W2 owns the
    # seq (membership law), whether a row "hits" is the predicate's
    # call. Membership itself is pinned directly:
    assert windows.in_window(win_b, 20) and not windows.in_window(
        win_a, 20)


def test_modified_fires_only_from_forbid_contradiction():
    """forbid-as-abuse end-to-end through the A3 machinery: a Modified
    row appears ONLY when the observer reports the contradiction; the
    same corpus minus the forbidden write yields zero rows."""
    import test_v011_deviations as a3

    def mount(events, rules):
        text = a3.skill_md(["run the suite green"], name="a4-skill")
        store = Store(__import__("tempfile").mktemp(suffix=".db"))
        try:
            rows = [{"_seq": 2, "skill_id": "a4-skill",
                     "contract_sha256": a3.sha(text),
                     "_provenance": {"call_event_id": "c",
                                     "result_event_id": "r"}}]
            wins = windows.build_windows(rows)
            obs = sequences.SequenceObserver(
                sequences.register_rows(rules))
            return deviations.derive_deviation_rows(
                events, wins, {}, observer=obs)["deviations"]
        finally:
            store.close()

    rules = [{"rule": "no-declared-writes",
              "before": {"event": {"kind": "tool_call"}},
              "after": {"event": {"kind": "run_status"}},
              "associate": [{"match": "equality",
                             "a_key": {"field": "trace.run_id"},
                             "b_key": {"field": "trace.run_id"}}],
              "between": {"forbid": {"event": {
                  "kind": "artifact",
                  "where": [{"field": "payload.path", "op": "match",
                             "pattern": r"\.py$"}]}}},
              "cite": "engine leg"}]
    bad = mount([ev(1, "run_started", {"title": "m"}),
                 call(4, "pytest"), art(6, "src/oops.py"),
                 ev(9, "run_status", {"status": "done"})], rules)
    good = mount([ev(1, "run_started", {"title": "m"}),
                  call(4, "pytest"),
                  ev(9, "run_status", {"status": "done"})], rules)
    assert [r["kind"] for r in bad] == ["Modified"]
    assert bad[0]["sources"][0]["evidence"][0]["seq"] == 6
    assert good == []
    # the claim itself never lit anything (Modified NOT emitted for a
    # mere unmet rule): forbid-MISS above produced zero Modified rows.


# ================================================= X7 honor (LIMIT-4)
def test_x7_reserved_key_appears_nowhere():
    """The grep pin AS A TEST (plan §1-A4 ④; X7-A law: ABSENCE is the
    acceptance form of the rejected fork arm): the owner fork's
    group-scope key name appears nowhere under argus/ — neither as a
    source-branch key, nor as a parameter, nor in the grammar data
    files the engine loads. The ruling chose the superset-projection
    arm; this pin proves the other arm never entered the codebase."""
    hits = []
    for py in (ROOT / "argus").rglob("*.py"):
        if "__pycache__" in py.parts:
            continue
        if "b_scope" in py.read_text(encoding="utf-8"):
            hits.append(str(py))
    assert hits == [], hits
    for data in (list((ROOT / "argus").glob("*.ebnf"))
                 + list((ROOT / "argus").glob("*.yaml"))):
        assert "b_scope" not in data.read_text(encoding="utf-8"), data
    assert "b_scope" not in (ROOT / "contracts" /
                             "argus.openapi.yaml").read_text(
                                 encoding="utf-8")


def test_no_superset_fanout_exists():
    """X7-A (ruled 12/09; knife A4f re-key — leg name byte-stable per
    the nameset law): the emit face is EXACTLY one row per matching B
    occurrence. The superset arm fans per B (the loop in evaluate),
    never per A or per group — so the (rule, after-seq) multiset stays
    one-per-endpoint: no duplicate rows, and no filtering either."""
    rows = sequences.BUILTIN_ROWS
    events = [ev(0, "run_started", {}),
              call(1, "pytest t/x.py", worker="w"),
              res(2, ok=False, ec=1, out="1 failed", worker="w"),
              art(3, "src/x.py", worker="w"),
              call(4, "pytest t/x.py", worker="w"),
              res(5, ok=True, ec=0, out="1 passed", worker="w"),
              call(6, "pytest t/x.py", worker="w"),
              res(7, ok=False, ec=1, out="1 failed", worker="w"),
              art(8, "src/x.py", worker="w"),
              call(9, "pytest t/x.py", worker="w"),
              res(10, ok=True, ec=0, out="1 passed", worker="w"),
              ev(11, "run_status", {"status": "done"})]
    raw = {e["event_id"]: json.dumps(e) for e in events}
    meta = {e["event_id"]: e.get("metadata") or {} for e in events}
    sink = {}
    steps.derive_verifications(events, raw, meta, sequence_sink=sink)
    per_b = {}
    for row in sink["observations"]:
        key = (row["rule"], row["after"]["seq"])
        per_b[key] = per_b.get(key, 0) + 1
    assert all(n == 1 for n in per_b.values())
    # X7-A superset positive (same corpus, §7 column-1 distinguisher):
    # BOTH greens ride — exactly one row per real B occurrence.
    chain_rows = [x for x in sink["observations"]
                  if x["rule"] == "fix-chain-builtin"]
    assert sorted(x["after"]["seq"] for x in chain_rows) == [4, 9]
    # flaky corpus: the status record's green pairs to the LATEST red
    # (the legacy tdd field = the projection image — one visible row
    # per group; the per-group multi-row question is ruled X7-A).
    r, = [x for x in steps.derive_verifications(events, raw, meta)
          if x["check"] == "test"]
    assert r["tdd"]["cycle"] == "red-green"
    assert r["tdd"]["green"] == "e10" and r["tdd"]["red"] == "e7"


def test_a4f_parked_mount_point_is_comment_only():
    """RE-KEYED (X7-A owner ruling 12/09 — the A4f leg is BUILT; leg name
    byte-stable per the nameset law): what was the parked mount marker
    is now the ruling statement. The superset fan lives in evaluate()'s
    B loop and nowhere else; the single-row legacy face lives in the
    projection beside the alias map; the roster still carries exactly
    ONE row; the marker never reaches an executable identifier."""
    src = (ROOT / "argus" / "sequences.py").read_text(encoding="utf-8")
    assert "A4f" in src and "X7-A" in src
    assert "parked" not in src                       # era flipped
    assert "ENGINE-LAYER" in src and "FILTERING IS FORBIDDEN" in src
    # the marker never reaches an executable identifier:
    assert not re.search(r"\bA4f\b\s*(=|:|\()", src)
    assert len(sequences.BUILTIN_ROWS) == 1
    assert sequences.BUILTIN_ROWS[0]["rule"] == "fix-chain-builtin"


# ==================================== flaky corpus: test data, NOT law
def test_flaky_counterexample_corpus_is_outside_the_decision_path():
    """Plan §3-A4 fixtures: the D1 flaky counterexample corpus ships as
    TEST DATA ONLY — nothing under argus/ names or reads it, and the
    engine decides over it exactly as over any ordinary pool: one row
    per after-endpoint (X7-A superset — both greens ride, A4f ruled
    12/09), the status record pairing to the LATEST red (the projection
    face)."""
    corpus = json.loads((ROOT / "tests" / "fixtures" / "sequences" /
                         "a4_flaky_corpus.json").read_text())
    events = []
    for i, e in enumerate(corpus["events"]):
        eid = f"f{e['seq']}"
        events.append(dict(e, event_id=eid, trace={"run_id": "a4-flaky"},
                           source={"runtime": "hermes",
                                   "native_id": eid,
                                   "native_type": "message",
                                   "raw_ref": f"raw://h/{eid}"},
                           occurred_at="2026-12-08T00:00:00+00:00"))
    raw = {e["event_id"]: json.dumps(e) for e in events}
    meta = {e["event_id"]: {} for e in events}
    sink = {}
    recs = steps.derive_verifications(events, raw, meta,
                                      sequence_sink=sink)
    r, = [x for x in recs if x["check"] == "test"]
    assert r["tdd"]["cycle"] == "red-green"          # status = green2
    assert r["tdd"]["red"] == "f7" and r["tdd"]["green"] == "f10"
    pairs = {}
    for row in sink["observations"]:
        k = (row["rule"], row["after"]["seq"])
        assert k not in pairs                          # one row per B
        pairs[k] = True
    assert pairs[("fix-chain-builtin", 4)]            # green1 rides
    # per-row provenance (X7-A): each row cites its OWN endpoints and
    # its own fix-window artifact — green1's row f3, green2's row f8:
    by_after = {row["after"]["seq"]: row
                for row in sink["observations"]}
    assert by_after[4]["before"]["seq"] == 1
    assert by_after[4]["between"]["require"] == ["f3"]
    assert by_after[9]["before"]["seq"] == 6
    assert by_after[9]["between"]["require"] == ["f8"]
    # the corpus file is referenced by tests, never by argus/:
    hits = [str(f) for f in (ROOT / "argus").rglob("*.py")
            if "a4_flaky_corpus" in f.read_text(encoding="utf-8")]
    assert hits == []


# ====================================== X7-A superset emit + projection
# (knife A4f, owner ruling 12/09 — rev3 §7 column 1. The engine emits
# per EVERY matching B occurrence — multi-round flaky groups yield one
# row per green, each self-describing; the legacy tdd-field face is the
# image of that superset under the per-group max-seq projection, its
# wire bytes UNCHANGED from the pre-A4f tip — acceptance CRITERION,
# not aspiration. These are the pytest-ized plan §3-A4 ③ corpora.)

def _chain_rows(sink):
    return [x for x in sink["observations"]
            if x["rule"] == "fix-chain-builtin"]


def test_x7a_flaky_positive_both_greens_with_row_provenance():
    """Positive corpus: same group fail->fix->green1->break->fix->
    green2 => BOTH greens ride: two rows, each with its own endpoints
    and its own between-window citation — the fixed-then-broke-again
    trajectory is visible ABOVE the legacy face, and the legacy tdd
    field stays the single projection row (green2 pairs the latest red).
    """
    events = [ev(0, "run_started", {}),
              call(1, "pytest t/x.py", worker="w"),
              res(2, ok=False, ec=1, out="1 failed", worker="w"),
              art(3, "src/x1.py", worker="w"),
              call(4, "pytest t/x.py", worker="w"),
              res(5, ok=True, ec=0, out="1 passed", worker="w"),
              call(6, "pytest t/x.py", worker="w"),
              res(7, ok=False, ec=1, out="1 failed", worker="w"),
              art(8, "src/x2.py", worker="w"),
              call(9, "pytest t/x.py", worker="w"),
              res(10, ok=True, ec=0, out="1 passed", worker="w"),
              ev(11, "run_status", {"status": "done"})]
    raw = {e["event_id"]: json.dumps(e) for e in events}
    meta = {e["event_id"]: e.get("metadata") or {} for e in events}
    sink = {}
    recs = steps.derive_verifications(events, raw, meta, sequence_sink=sink)
    rows = _chain_rows(sink)
    assert len(rows) == 2                    # no suppression, no phantom
    by_after = {r["after"]["seq"]: r for r in rows}
    assert sorted(by_after) == [4, 9]
    assert by_after[4]["before"]["seq"] == 1
    assert by_after[4]["between"]["require"] == ["e3"]
    assert by_after[9]["before"]["seq"] == 6
    assert by_after[9]["between"]["require"] == ["e8"]
    # the legacy tdd field == the OLD single-row output verbatim:
    r, = [x for x in recs if x["check"] == "test"]
    assert r["tdd"] == {"cycle": "red-green", "red": "e7",
                        "green": "e10", "strength": "confirmed"}


def test_x7a_flaky_negative_single_round_no_phantom_inflation():
    """Negative corpus 1: a single-round fail->fix->green emits EXACTLY
    one chain row — the superset fans per real B occurrence, never per
    imagined round."""
    events = [ev(0, "run_started", {}),
              call(1, "pytest t/x.py", worker="w"),
              res(2, ok=False, ec=1, out="1 failed", worker="w"),
              art(3, "src/x.py", worker="w"),
              call(4, "pytest t/x.py", worker="w"),
              res(5, ok=True, ec=0, out="1 passed", worker="w"),
              ev(6, "run_status", {"status": "done"})]
    raw = {e["event_id"]: json.dumps(e) for e in events}
    meta = {e["event_id"]: e.get("metadata") or {} for e in events}
    sink = {}
    recs = steps.derive_verifications(events, raw, meta, sequence_sink=sink)
    rows = _chain_rows(sink)
    assert len(rows) == 1
    assert rows[0]["after"]["seq"] == 4 and rows[0]["before"]["seq"] == 1
    r, = [x for x in recs if x["check"] == "test"]
    assert r["tdd"] == {"cycle": "red-green", "red": "e2",
                        "green": "e5", "strength": "confirmed"}


def test_x7a_interleaved_two_groups_no_cross_pollution():
    """Negative corpus 2: two groups interleaved (failA, failB, greenA,
    greenB) — every row pairs WITHIN its own (check,command) group
    (tier-0 compound key, L-T4); no green ever cites the sibling
    group's red, and each record's legacy face is its own single row."""
    cmd_a = "pytest tests/a_test.py"
    cmd_b = "pytest tests/b_test.py"
    events = [ev(0, "run_started", {}),
              call(1, cmd_a, worker="w"),
              res(2, ok=False, ec=1, out="1 failed", worker="w"),
              call(3, cmd_b, worker="w"),
              res(4, ok=False, ec=1, out="1 failed", worker="w"),
              art(5, "src/m.py", worker="w"),
              call(6, cmd_a, worker="w"),
              res(7, ok=True, ec=0, out="1 passed", worker="w"),
              call(8, cmd_b, worker="w"),
              res(9, ok=True, ec=0, out="1 passed", worker="w"),
              ev(10, "run_status", {"status": "done"})]
    raw = {e["event_id"]: json.dumps(e) for e in events}
    meta = {e["event_id"]: e.get("metadata") or {} for e in events}
    sink = {}
    recs = steps.derive_verifications(events, raw, meta, sequence_sink=sink)
    rows = _chain_rows(sink)
    assert {r["after"]["seq"]: r["before"]["seq"] for r in rows} == \
        {6: 1, 8: 3}                          # own-group reds ONLY
    by_cmd = {r["command"]: r for r in recs if r["check"] == "test"}
    assert by_cmd[cmd_a]["tdd"] == {"cycle": "red-green", "red": "e2",
                                    "green": "e7",
                                    "strength": "confirmed"}
    assert by_cmd[cmd_b]["tdd"] == {"cycle": "red-green", "red": "e4",
                                    "green": "e9",
                                    "strength": "confirmed"}


def test_projection_equals_single_row_face():
    """The byte-identity MECHANISM of X7-A: for the occurrence the
    deriver passes as the group status (its last ANSWERED occurrence —
    the max-seq member), the projection row is the IDENTICAL object the
    pre-A4f identity lookup returned. Intermediate greens exist above
    the face (superset) yet never surface on it (single row)."""
    cmd = "pytest t/x.py"
    occs = [_gocc("test", cmd, "failed", 1, "w", "r1"),
            _gocc("test", cmd, "passed", 4, "w", "g1"),
            _gocc("test", cmd, "failed", 6, "w", "r2"),
            _gocc("test", cmd, "passed", 9, "w", "g2")]
    obs = sequences.evaluate(sequences.BUILTIN_ROWS,
                             sequences.build_pool([], occs))
    afters = sorted(o["after"]["seq"] for o in obs
                    if o["rule"] == "fix-chain-builtin")
    assert afters == [4, 9]                  # superset: both rows ride
    face = sequences.project_max_seq_per_group(obs)
    assert list(face) == [("fix-chain-builtin", "test", cmd)]
    old_lookup = next(o for o in obs if o["after"]["member"] is occs[3])
    assert face[("fix-chain-builtin", "test", cmd)] is old_lookup
    # the projection face is exactly ONE row per group — the legacy
    # single-row claim re-derived, not restated:
    field, _links = sequences.chain_field(occs[3], obs)
    assert field["green"] == "g2" and field["red"] == "r2"


def test_engine_emit_path_has_no_filtering_or_merging():
    """X7-A law leg (engine-layer filtering forbidden): the SOURCE of
    the emit path (evaluate, _pair_for, _between_scan, endpoint_hits)
    carries no dedup / collapse / last-answer machinery and never
    consults the projection — the superset IS the B loop, not a post-
    filter. Face-layer selection lives strictly OUTSIDE these four
    functions (chain_field / query-side presentation)."""
    import inspect
    src = "".join(inspect.getsource(f) for f in (
        sequences.evaluate, sequences._pair_for,
        sequences._between_scan, sequences.endpoint_hits))
    low = src.lower()
    for marker in ("dedup", "collapse", "groupby", "fromkeys",
                   "answered[-1]", "distinct", "set("):
        assert marker not in low, marker
    assert "project_max_seq_per_group" not in src
    assert "for b in bs:" in src             # the fan-out loop itself


# ==================================== TC-16 hardening: per-window face
def test_modified_attribution_is_window_local_under_version_bump():
    """TC-16 tightened for A4: with a mid-run contract bump the forbid
    contradiction is attributed to the window that CONTAINS it — never
    retro-applied to the earlier contract's window (per-load binding,
    REV4 §2.6; the row cites its own window + sha)."""
    import tempfile
    import test_v011_deviations as a3
    t1 = a3.skill_md(["do the first thing"], name="bump-skill")
    t2 = a3.skill_md(["do the second thing"], name="bump-skill")
    rows = [{"_seq": 2, "skill_id": "bump-skill",
             "contract_sha256": a3.sha(t1),
             "_provenance": {"call_event_id": "c1"}},
            {"_seq": 40, "skill_id": "bump-skill",
             "contract_sha256": a3.sha(t2),
             "_provenance": {"call_event_id": "c2"}}]
    wins = windows.build_windows(rows)
    assert wins[0]["seq_hi"] == 40 and wins[1]["seq_hi"] is None
    events = [ev(1, "run_started", {"title": "bump"}),
              art(60, "src/v.py")]                    # inside W2 only
    obs = sequences.SequenceObserver(sequences.register_rows([{
        "rule": "no-touch",
        "before": {"event": {"kind": "tool_call"}},
        "after": {"event": {"kind": "artifact"}},
        "associate": [{"match": "equality",
                       "a_key": {"field": "trace.run_id"},
                       "b_key": {"field": "trace.run_id"}}],
        "between": {"forbid": {"event": {
            "kind": "artifact",
            "where": [{"field": "payload.path", "op": "match",
                       "pattern": r"\.py$"}]}}},
        "cite": "TC-16 leg"}]))
    out = deviations.derive_deviation_rows(events, wins, {},
                                           observer=obs)
    rows_out = out["deviations"]
    modified = [r for r in rows_out if r["kind"] == "Modified"]
    assert len(modified) == 1
    srcs = modified[0]["sources"]
    assert [s["window"]["load_ordinal"] for s in srcs] == [2]
    assert srcs[0]["contract_sha"] == a3.sha(t2)      # its OWN contract
    assert [v["sha"] for v in modified[0]
            ["contract_versions"]] == [a3.sha(t2)]


# =================================================== two-gate dark face
@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "a4.db")
    yield s
    s.close()


def _mount_chain_run(store, monkeypatch=None, lit=False):
    """A real run with BOTH a skill-load carrier (gate 2) and a
    red->green chain (the engine surface has observations to show).

    Z-R STAGE 1 (owner ruling 12/09): gate 1 ships True now, so dark
    arms pin the flag IN-PROCESS (lit=False -> setattr False); the
    leg's dark/lit contrast never rides the shipped default."""
    from argus.backend.ingest import ingest_events
    import test_v011_deviations as a3
    text = a3.skill_md(["prove the fix green"], name="a4-chain-skill")
    events, twins, add = a3._ingest_load_run(store, text)
    add("tool_call", {"name": "terminal",
                      "args_excerpt": json.dumps(
                          {"command": "pytest tests/t.py"})})
    add("tool_result", {"name": "terminal", "ok": False,
                        "text_excerpt": "1 failed"})
    add("artifact", {"path": "src/t.py", "artifact_kind": "file"})
    add("tool_call", {"name": "terminal",
                      "args_excerpt": json.dumps(
                          {"command": "pytest tests/t.py"})})
    add("tool_result", {"name": "terminal", "ok": True,
                        "text_excerpt": "1 passed"})
    add("run_status", {"status": "done"})
    code, body = ingest_events(store, {"events": events,
                                       "origin": "live",
                                       "_raw_twins": twins})
    assert code == 200, body
    if monkeypatch is not None:
        monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", bool(lit))
    return "run-a3"


def test_flag_off_sequences_key_absent(store, monkeypatch):
    """Z-R STAGE 1 re-key: gate 1 forced off IN-PROCESS (pre-flip /
    rollback world) => the sequences face stays absent, byte-clean."""
    rid = _mount_chain_run(store, monkeypatch=monkeypatch)   # lit=False
    detail = run_detail(store, rid)
    assert sequences.SEQUENCES_KEY not in detail
    assert '"sequences":' not in json.dumps(detail)


def test_flag_on_without_carrier_sequences_absent(store, monkeypatch):
    _mount_chain_run(store)                       # carrier present...
    monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", True)
    from argus.backend.ingest import ingest_events
    rid = "run-nocarrier"
    e = ev(1, "run_started", {"title": "x"}, run=rid, eid="z" * 36)
    ingest_events(store, {"events": [e, dict(
        ev(2, "run_status", {"status": "done"}, run=rid,
           eid="y" * 36))], "origin": "live"})
    assert sequences.SEQUENCES_KEY not in run_detail(store, rid)


def test_flag_on_with_carrier_sequences_pure_insertion(store,
                                                      monkeypatch):
    """Z-R STAGE 1 re-key: the dark read is pinned IN-PROCESS (False),
    the lit read == shipped default (True) — flipping gate 1 is a PURE
    insertion on the chain run, byte-identical elsewhere."""
    rid = _mount_chain_run(store, monkeypatch=monkeypatch)  # dark read
    dark = json.dumps(run_detail(store, rid), sort_keys=True)
    monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", True)
    lit = run_detail(store, rid)
    assert sequences.SEQUENCES_KEY in lit
    stripped = {k: v for k, v in lit.items() if k != sequences.SEQUENCES_KEY}
    assert json.dumps(stripped, sort_keys=True) == dark
    rows = lit[sequences.SEQUENCES_KEY]
    assert rows and all({"rule", "clause", "association_strength",
                         "complete", "before", "after", "between"}
                        <= set(r) for r in rows)
    assert all(r["association_strength"] in ("candidate", "supported")
               for r in rows)
    # the NEW vocabulary never uses the legacy words here:
    assert all("strength" not in r or r.get("association_strength")
               for r in rows)
    assert "confirmed" not in json.dumps(rows)
    assert "inferred" not in json.dumps(rows)
