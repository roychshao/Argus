"""v0.0.7.1 Task 1 — evidence-tier detection + the `ambiguous` fifth state +
the RULES / SKILL_STEPS descriptor tables (design C4/C5/C9, rulings R12/R13;
owner brief §2).

What is pinned here, in the brief's order:
  (a) two registered adapters hitting with STRONG evidence in one run ->
      recognition `ambiguous` (unit ladder + the real ingest->scan_run door);
  (b) the v0.0.6 golden regression: every ladder call WITHOUT a conflicts
      kwarg (and with conflicts=None/len<=1) returns byte-identical values
      — the ladder only gained a state, never re-judged an old one
      (Review Focus 1: 翻案只准加態不准改舊態判定);
  (c) the RULES table shape: every rule carries id / tier / pattern-or-
      predicate / counterexample-fixture name (data table, NOT control
      flow — pinned inert against argus/ by a source scan);
  (d) weak evidence alone never recognizes, and medium/weak mixes never
      report a conflict (the ladder semantics are钉死 by test);
  (e) the SKILL_STEPS descriptor: provenance-marked, frozen-value pinned,
      every skill of the 15-skill inventory accounted either as an explicit
      numbered-step skill or honestly stage-direct.

Confidence vocabulary is high|medium|low + rule IDs (R12) — no percentages
anywhere; a grep pin below proves it for the shipped detection copy.
"""
import hashlib
import re
from pathlib import Path

import pytest

from argus import steps
from argus.adapters import superpowers as sp
from argus.backend import ingest
from argus.backend.interpretation import scan_run
from argus.backend.storage import Store
from argus.events import new_event_id
from argus.steps import classify_recognition

from fixtures.fakemethodology import MARKER as FAKE_MARKER
from fixtures.fakemethodology import register, unregister

REPO = Path(__file__).resolve().parent.parent

SP_MARKER = "superpowers:brainstorming"


def _e(seq, kind="message", *, run="r1", payload=None):
    """Canonical event dict, same shape as tests/test_steps_pure._e (the
    full source four-piece set survives CanonicalEvent.from_dict)."""
    return {
        "event_id": f"e{seq}",
        "occurred_at": "2026-12-03T09:00:00",
        "seq": seq,
        "kind": kind,
        "payload": payload or {},
        "trace": {"run_id": run},
        "source": {"runtime": "hermes", "native_id": f"n{seq}",
                   "native_type": "message", "raw_ref": f"raw://hermes/n{seq}"},
    }


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def fakeflow():
    register()
    try:
        yield
    finally:
        unregister()


def _ingest(store, run_id, raw_text, seq=0, kind="message", name=None):
    """One event through the REAL door (mirror of
    test_extensibility_fake_methodology._ingest — same discipline)."""
    eid = new_event_id()
    payload = ({"name": name, "args_excerpt": raw_text}
               if kind == "tool_call" else
               {"role": "user", "text": raw_text})
    ev = {"event_id": eid,
          "occurred_at": "2026-12-03T00:00:00+00:00",
          "source": {"runtime": "hermes", "native_id": f"n-{run_id}-{seq}",
                     "native_type": "session",
                     "raw_ref": f"raw://live/{eid}"},
          "trace": {"run_id": run_id}, "seq": seq, "kind": kind,
          "payload": payload}
    status, body = ingest.ingest_events(
        store, {"events": [ev], "origin": "live"})
    assert status == 200, body
    return ev


# ------------------------------------------------------------------ (a) ladder

def test_ladder_conflicts_gt1_gives_ambiguous():
    """Two adapters' STRONG evidence coexisting -> ambiguous, ahead of the
    recognized answer (brief §2: 多種方法論證據衝突 = 多 adapter 強證據並存)."""
    evs = [_e(1, "run_status", payload={"status": "done"})]
    assert classify_recognition(
        evs, True, conflicts=["fakeflow", "superpowers"]) == "ambiguous"


def test_ladder_single_adapter_conflict_never_ambiguous():
    evs = [_e(1, "run_status", payload={"status": "done"})]
    for conflicts in (None, [], ["superpowers"]):
        assert classify_recognition(evs, True,
                                    conflicts=conflicts) == "recognized"


def test_ladder_duplicate_adapter_list_is_not_a_conflict():
    """F-T3-R1 carry (ledger): the dedup in classify_recognition
    (`len(set(conflicts)) > 1`) was T3-new but UNPINNED — a duplicate
    entry is the SAME adapter observed twice, never 「多種方法論證據衝突」.
    The caller builds from sorted SETS so this is unreachable through the
    real door today; THIS test is what makes the guard load-bearing: the
    mutation that deletes `set()` must redden exactly here."""
    evs = [_e(1, "run_status", payload={"status": "done"})]
    assert classify_recognition(evs, True,
                                conflicts=["a", "a"]) == "recognized"


def test_ladder_conflicts_without_resolution_is_not_ambiguous():
    """A conflict list can only ride STRONG evidence; without a resolved
    methodology the ladder continues unchanged (weak/medium mixes never
    report conflict — semantics钉死)."""
    evs = [_e(1, "run_status", payload={"status": "done"})]
    assert classify_recognition(
        evs, False, conflicts=["fakeflow", "superpowers"]) == "unrecognized"


def test_ladder_ambiguous_precedes_status_silence():
    """Order pin: conflicts are consulted inside the recognized arm — an
    unresolved conflict never suppresses the insufficient-evidence honest
    default (no run end observed)."""
    evs = [_e(1, "message")]
    assert classify_recognition(
        evs, False, conflicts=["a", "b"]) == "insufficient-evidence"


def test_scan_run_two_adapters_ambiguous(store, fakeflow):
    """The real door: one run carrying BOTH a superpowers marker and the
    registered fakeflow marker -> stored recognition ambiguous, methodology
    still the deterministic R-C min() projection (R13: 加態不改欄)."""
    _ingest(store, "am-1", f"ran skill_view {SP_MARKER}",
            kind="tool_call", name="skill_view")
    _ingest(store, "am-1", f"booted under {FAKE_MARKER}", seq=1)
    rec = store.latest_interpretation("am-1")
    assert rec["recognition"] == "ambiguous"
    assert rec["methodology"] == min("fakeflow", "superpowers")
    values = {item["value"] for item in rec["evidence"]}
    assert SP_MARKER in values and FAKE_MARKER in values


def test_scan_run_same_adapter_many_markers_recognized(store):
    """Multi-hit of ONE adapter is NOT a conflict — len(distinct)>1 is the
    signal, not hit count (marker 數量 ≠ 完成數 / ≠ 衝突數)."""
    _ingest(store, "one-1", f"first {SP_MARKER}", kind="tool_call",
            name="skill_view")
    _ingest(store, "one-1", "then superpowers:writing-plans", seq=1)
    assert store.latest_interpretation("one-1")["recognition"] == "recognized"


def test_scan_run_fingerprint_plus_same_declared_not_ambiguous(store):
    """Declared corroborating the SAME registered adapter that already hit
    keeps strong-set cardinality 1 -> recognized (declaration adds an
    evidence item, not a second methodology)."""
    _ingest(store, "dc-1", f"marker {SP_MARKER}", kind="tool_call",
            name="skill_view")
    rec = scan_run(store, "dc-1", {"hermes": "superpowers"})  # [runtime]
    # R-B: evidence-only drift recalculates without appending — either no
    # new record (tuple unchanged) or a fresh one; BOTH must say
    # recognized. The point: a same-adapter declaration adds an evidence
    # item, not a second strong adapter, so ambiguous never appears.
    if rec is not None:
        assert rec["recognition"] == "recognized"
    assert store.latest_interpretation("dc-1")["recognition"] == "recognized"


# --------------------------------------------- (b) v0.0.6 golden regression

#: The §5.4 ladder rows exactly as v0.0.6 shipped them (test_steps_pure
#: matrix, verbatim values). The 翻案 rule: only a STATE was added; every
#: old input must still answer with the SAME word.
GOLDEN = [
    ([_e(1, "run_status", payload={"status": "done"})], True, "recognized"),
    ([], True, "recognized"),
    ([_e(1, "message")], False, "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "running"})], False,
     "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "interrupted"})], False,
     "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "timed_out"})], False,
     "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "unknown"})], False,
     "insufficient-evidence"),
    ([_e(1, "run_status", payload={"status": "done"})], False,
     "unrecognized"),
    ([_e(1, "run_status", payload={"status": "failed"})], False,
     "unrecognized"),
    ([_e(1, "run_status", payload={"status": "running"}),
      _e(2, "run_status", payload={"status": "done"})], False,
     "unrecognized"),
    ([_e(2, "run_status", payload={"status": "running"}),
      _e(1, "run_status", payload={"status": "done"})], False,
     "insufficient-evidence"),
    ([], False, "unknown"),
]


@pytest.mark.parametrize("evs,resolved,want", GOLDEN,
                         ids=[f"golden{i}" for i in range(len(GOLDEN))])
def test_golden_v006_values_unchanged(evs, resolved, want):
    # no kwarg / None / empty / single-adapter all answer EXACTLY the
    # v0.0.6 value (byte-identical strings, same object semantics).
    assert classify_recognition(evs, resolved) == want
    assert classify_recognition(evs, resolved, conflicts=None) == want
    assert classify_recognition(evs, resolved, conflicts=[]) == want
    assert classify_recognition(evs, resolved,
                                conflicts=["superpowers"]) == want


def test_conflicts_is_keyword_only():
    import inspect
    p = inspect.signature(steps.classify_recognition).parameters["conflicts"]
    assert p.kind is inspect.Parameter.KEYWORD_ONLY
    assert p.default is None


def test_old_records_never_gain_ambiguous_on_read(store):
    """Review Focus 1 (旧 run 五態相容): a legacy NULL-recognition record
    takes the v0.0.6 read-side fallback (query.py calls the ladder WITHOUT
    conflicts) — the read face can never mint ambiguous for an old run."""
    _ingest(store, "lg-1", f"legacy {SP_MARKER}", kind="tool_call",
            name="skill_view")
    conn = store._con  # test seam only; storage.py itself stays untouched
    conn.execute("UPDATE interpretation SET recognition=NULL "
                 "WHERE run_id='lg-1'")
    conn.commit()
    from argus.backend.query import run_detail
    detail = run_detail(store, "lg-1")
    assert detail["recognition"] == "recognized"   # never ambiguous


# ------------------------------------------------------------------ (c) RULES

def test_rules_table_shape():
    assert isinstance(sp.RULES, list) and sp.RULES
    ids = [r["id"] for r in sp.RULES]
    assert len(ids) == len(set(ids)), "rule ids must be unique"
    assert {r["tier"] for r in sp.RULES} == {"strong", "medium", "weak"}
    for rule in sp.RULES:
        assert {"id", "tier", "counterexample_fixture"} <= set(rule)
        has_pattern = "pattern" in rule
        has_predicate = "predicate" in rule
        assert has_pattern != has_predicate, rule["id"]
        if has_pattern:
            assert re.compile(rule["pattern"])
        assert rule["confidence"] in ("high", "medium", "low")
        assert rule["confidence"] == sp.CONFIDENCE_BY_TIER[rule["tier"]]
        assert rule["counterexample_fixture"], rule["id"]


def test_strong_rules_are_the_ladder_inputs_only():
    """The ladder/conflict signal consults ONLY strong tiers: exactly the
    fingerprint channel (SP-STRONG-01) and declared corroboration
    (SP-STRONG-02) — matching the interpretation code paths 1:1."""
    strong = {r["id"] for r in sp.RULES if r["tier"] == "strong"}
    assert strong == {"SP-STRONG-01", "SP-STRONG-02"}


def test_rules_are_data_not_control_flow():
    """No shipped argus/ module imports RULES/SKILL_STEPS as DETECTION
    input — the descriptor is product content for the read faces.

    (v0.0.7.1 T3 AMENDED — the adapter's own table comment always said
    "Task 3 renders it"; the T3 step-layer crossing follows the SAME
    bridge discipline as WORKFLOW: the uppercase tables may be NAMED
    only by their owner (the adapter) and by runtimes_registry.py, the
    single crossing point; every consumer receives them as plain DATA
    through registry faces. RULES stays fully inert everywhere: no
    shipped module names it outside the adapter.)"""
    CROSSING = "runtimes_registry.py"
    # v0.0.10 M2 (port flip): the DATA OWNER is now the profile module —
    # the adapter file skipped below is the compatibility shim re-exporting
    # these very objects (import identity preserved, §20). The inertness
    # claim itself is UNCHANGED: no shipped module READS these tables as
    # detection input; the read faces receive plain data via registry
    # faces exactly as before.
    OWNER = REPO / "argus" / "profiles" / "superpowers.py"
    for path in (REPO / "argus").rglob("*.py"):
        if "adapters" in path.parts:
            continue          # the shim (was: the owner file)
        if path == OWNER:
            continue          # the owner since M2
        text = path.read_text(encoding="utf-8")
        assert "RULES" not in text, path
        if path.name == CROSSING:
            continue          # THE single crossing point (C9/T3)
        assert "SKILL_STEPS" not in text, path


# ----------------------------------------------------------------- (d) weak

def test_weak_prose_mention_never_recognized(store):
    """Brief §2 evidence tier 3: general mentions of plan/review/test,
    skill names in prose without the marker grammar — alone they must not
    recognize and must not reach a conflict claim."""
    _ingest(store, "wk-1", "we did a code review, updated the plan, ran "
                           "pytest — the superpowers methodology sounds "
                           "great but nothing was invoked")
    # explicit run-end event (the message-shaped _ingest helper can't
    # carry a run_status payload, so ride the door directly):
    eid = new_event_id()
    status, body = ingest.ingest_events(store, {"events": [{
        "event_id": eid, "occurred_at": "2026-12-03T00:00:01+00:00",
        "source": {"runtime": "hermes", "native_id": "n-wk-end",
                   "native_type": "session", "raw_ref": f"raw://live/{eid}"},
        "trace": {"run_id": "wk-1"}, "seq": 1, "kind": "run_status",
        "payload": {"status": "done"}}], "origin": "live"})
    assert status == 200, body
    rec = store.latest_interpretation("wk-1")
    assert rec["methodology"] is None
    assert rec["recognition"] == "unrecognized"
    assert rec["recognition"] != "recognized"


def test_generic_tool_use_never_recognized(store):
    """Weak tier 3b: git commit / pytest / file edits — every methodology's
    tools, no methodology evidence."""
    _ingest(store, "gt-1", "ran pytest -q and git commit", kind="tool_call",
            name="terminal")
    rec = store.latest_interpretation("gt-1")
    assert rec["methodology"] is None
    assert rec["recognition"] in ("insufficient-evidence", "unrecognized")


def test_medium_or_weak_mix_never_reports_conflict(store, fakeflow):
    """Two markers of the SAME adapter plus weak prose -> recognized arm,
    never ambiguous; medium/weak evidence contributes no conflict signal."""
    _ingest(store, "mx-1", f"{SP_MARKER} then reviewing the plan files "
                           "with pytest", kind="tool_call", name="skill_view")
    _ingest(store, "mx-1", "superpowers:writing-plans saved the plan", seq=1)
    assert store.latest_interpretation("mx-1")["recognition"] == "recognized"


# ------------------------------------------------------------ (e) SKILL_STEPS

def test_skill_steps_keys_are_the_descriptor_inventory():
    assert set(sp.SKILL_STEPS) <= set(sp.WORKFLOW)
    covered = set(sp.SKILL_STEPS) | set(sp.STAGE_DIRECT_SKILLS)
    assert covered == set(sp.WORKFLOW), \
        "every skill of the 15-skill inventory is accounted: explicit " \
        "numbered steps OR honestly stage-direct"
    assert not set(sp.SKILL_STEPS) & set(sp.STAGE_DIRECT_SKILLS)


def test_skill_steps_entry_shape_and_classes():
    seen = set()
    for skill, rows in sp.SKILL_STEPS.items():
        assert rows, skill                      # never an empty list
        for n, st in enumerate(rows, 1):
            assert set(st) == {"step_id", "title", "evidence", "observable"}
            assert st["step_id"] == f"{skill}:{n}"
            assert st["step_id"] not in seen
            seen.add(st["step_id"])
            assert st["title"]
            assert isinstance(st["observable"], bool)
            if st["observable"]:
                assert st["evidence"], st["step_id"]
            for cls in st["evidence"]:
                assert cls in sp.EVIDENCE_CLASSES, (st["step_id"], cls)


def test_skill_steps_provenance_marked():
    """v0.0.8 T3 RE-PIN: the 12/03 zh wording was superseded by the 12/04
    extractor re-pull — provenance now cites the authorized skill_view
    extraction channel; the stale zh string pins retire with this blade."""
    assert "controller 12/03" in sp.SKILL_STEPS_PROVENANCE
    assert "12/04 extractor" in sp.SKILL_STEPS_PROVENANCE
    assert "skill_view" in sp.SKILL_STEPS_PROVENANCE
    assert not re.search(r"[\u4e00-\u9fff]", sp.SKILL_STEPS_PROVENANCE)


def test_skill_steps_titles_match_committed_inventory():
    """Review Focus #5 provenance leg: a self-referential frozen table can
    lock in its own transcription error — this leg re-reads the 12/04
    extraction evidence file AT TEST TIME and demands the adapter titles
    equal its verbatim English column. Spot-checked ids span 11 skills
    (>= 5 rows / >= 3 skills required); the full 52 are then compared."""
    inv_text = (REPO / "docs" / "evidence"
                / "skill-step-inventory-2026-12-04.md").read_text("utf-8")
    rows = re.findall(
        r"^\| ([a-z0-9-]+:\d+) \| (.+?) \| .+? \| "
        r"(MATCH|REWORDED|ADDED|DROPPED) \|$", inv_text, re.M)
    en = {sid: title for sid, title, flag in rows if flag == "MATCH"}
    assert len(rows) == 52 and len(en) == 52, "52 MATCH rows pinned"
    table = {st["step_id"]: st
             for rows_ in sp.SKILL_STEPS.values() for st in rows_}
    spot = ["brainstorming:1", "using-git-worktrees:3", "executing-plans:4",
            "subagent-driven-development:2",
            "verification-before-completion:5", "requesting-code-review:1",
            "receiving-code-review:6", "finishing-a-development-branch:4",
            "diagnosing-superpowers:6", "systematic-debugging:3",
            "dispatching-parallel-agents:1"]
    skills = {sid.split(":")[0] for sid in spot}
    assert len(spot) >= 5 and len(skills) >= 3
    for sid in spot:
        assert table[sid]["title"] == en[sid], sid
    for sid, st in table.items():
        assert st["title"] == en[sid], sid



def test_skill_steps_full_table_frozen():
    """Freeze pin (same discipline as WORKFLOW's table pin in
    test_superpowers_adapter): the C9 inventory. v0.0.8 T3 (ruling 2A):
    titles are now the plugin SKILL.md files' VERBATIM English step
    names (evidence anchor: docs/evidence/skill-step-inventory-
    2026-12-04.md, 12/04 extractor pull, 52/52 MATCH); step_id,
    evidence and observable are the frozen 12/03 values, unchanged."""
    assert sp.SKILL_STEPS == {
        "brainstorming": [
            {"step_id": "brainstorming:1",
             "title": "Lay out the approaches in a message of their own, and have your human partner pick one (see Lay out the approaches).",
             "evidence": ["message"], "observable": True},
            {"step_id": "brainstorming:2",
             "title": "Write the design doc, short or full (see Size the Work).",
             "evidence": ["artifact"], "observable": True},
            {"step_id": "brainstorming:3",
             "title": "Get their approval of that doc.",
             "evidence": ["message"], "observable": True},
            {"step_id": "brainstorming:4",
             "title": "Invoke the superpowers:writing-plans skill.",
             "evidence": ["skill-marker", "tool-call"], "observable": True},
        ],
        "using-git-worktrees": [
            {"step_id": "using-git-worktrees:1",
             "title": "Step 0: Detect Existing Isolation",
             "evidence": ["tool-call", "tool-result"], "observable": True},
            {"step_id": "using-git-worktrees:2",
             "title": "Step 1: Create Isolated Workspace",
             "evidence": ["tool-call", "tool-result", "artifact"], "observable": True},
            {"step_id": "using-git-worktrees:3",
             "title": "Step 2: Project Setup",
             "evidence": ["tool-call", "tool-result"], "observable": True},
            {"step_id": "using-git-worktrees:4",
             "title": "Step 3: Verify Clean Baseline",
             "evidence": ["tool-call", "tool-result", "test-run"], "observable": True},
        ],
        "executing-plans": [
            {"step_id": "executing-plans:1",
             "title": "1. Take the task",
             "evidence": ["tool-call"], "observable": True},
            {"step_id": "executing-plans:2",
             "title": "2. Work the steps",
             "evidence": ["tool-call", "tool-result", "test-run", "git-commit"],
             "observable": True},
            {"step_id": "executing-plans:3",
             "title": "3. The completion contract",
             "evidence": ["tool-call", "tool-result"], "observable": True},
            {"step_id": "executing-plans:4",
             "title": "4. Complete the task",
             "evidence": ["tool-call", "tool-result", "artifact", "git-commit"],
             "observable": True},
        ],
        "subagent-driven-development": [
            {"step_id": "subagent-driven-development:1",
             "title": "1. Dispatch the implementer",
             "evidence": ["tool-call", "delegation"], "observable": True},
            {"step_id": "subagent-driven-development:2",
             "title": "2. Handle the report",
             "evidence": ["message", "artifact"], "observable": True},
            {"step_id": "subagent-driven-development:3",
             "title": "3. Review the task",
             "evidence": ["delegation", "tool-call"], "observable": True},
            {"step_id": "subagent-driven-development:4",
             "title": "4. The fix loop",
             "evidence": ["delegation", "tool-call", "git-commit"], "observable": True},
            {"step_id": "subagent-driven-development:5",
             "title": "5. Complete the task",
             "evidence": ["artifact"], "observable": True},
        ],
        "dispatching-parallel-agents": [
            {"step_id": "dispatching-parallel-agents:1",
             "title": "1. Identify Independent Domains",
             "evidence": ["tool-call", "test-run"], "observable": True},
            {"step_id": "dispatching-parallel-agents:2",
             "title": "2. Create Focused Agent Tasks",
             "evidence": ["tool-call", "message"], "observable": True},
            {"step_id": "dispatching-parallel-agents:3",
             "title": "3. Dispatch in Parallel",
             "evidence": ["delegation"], "observable": True},
            {"step_id": "dispatching-parallel-agents:4",
             "title": "4. Review and Integrate",
             "evidence": ["tool-call", "tool-result", "test-run", "git-commit"],
             "observable": True},
        ],
        "systematic-debugging": [
            {"step_id": "systematic-debugging:1",
             "title": "Phase 1: Root Cause Investigation",
             "evidence": ["tool-call", "tool-result", "test-run"], "observable": True},
            {"step_id": "systematic-debugging:2",
             "title": "Phase 2: Pattern Analysis",
             "evidence": ["tool-call"], "observable": True},
            {"step_id": "systematic-debugging:3",
             "title": "Phase 3: Hypothesis and Testing",
             "evidence": ["tool-call", "test-run"], "observable": True},
            {"step_id": "systematic-debugging:4",
             "title": "Phase 4: Implementation",
             "evidence": ["tool-call", "tool-result", "test-run", "git-commit"],
             "observable": True},
        ],
        "requesting-code-review": [
            {"step_id": "requesting-code-review:1",
             "title": "1. Get git SHAs:",
             "evidence": ["tool-call", "tool-result"], "observable": True},
            {"step_id": "requesting-code-review:2",
             "title": "2. Dispatch code reviewer subagent:",
             "evidence": ["delegation"], "observable": True},
            {"step_id": "requesting-code-review:3",
             "title": "3. Act on feedback:",
             "evidence": ["git-commit", "message"], "observable": True},
        ],
        "receiving-code-review": [
            {"step_id": "receiving-code-review:1",
             "title": "READ: Complete feedback without reacting",
             "evidence": [], "observable": False},
            {"step_id": "receiving-code-review:2",
             "title": "UNDERSTAND: Restate requirement in own words (or ask)",
             "evidence": [], "observable": False},
            {"step_id": "receiving-code-review:3",
             "title": "VERIFY: Check against codebase reality",
             "evidence": ["tool-call"], "observable": True},
            {"step_id": "receiving-code-review:4",
             "title": "EVALUATE: Technically sound for THIS codebase?",
             "evidence": [], "observable": False},
            {"step_id": "receiving-code-review:5",
             "title": "RESPOND: Technical acknowledgment or reasoned pushback",
             "evidence": ["message"], "observable": True},
            {"step_id": "receiving-code-review:6",
             "title": "IMPLEMENT: One item at a time, test each",
             "evidence": ["tool-call", "tool-result", "git-commit"], "observable": True},
        ],
        "finishing-a-development-branch": [
            {"step_id": "finishing-a-development-branch:1",
             "title": "Step 1: Verify Tests",
             "evidence": ["tool-call", "tool-result", "test-run"], "observable": True},
            {"step_id": "finishing-a-development-branch:2",
             "title": "Step 2: Detect Environment",
             "evidence": ["tool-call", "tool-result"], "observable": True},
            {"step_id": "finishing-a-development-branch:3",
             "title": "Step 3: Determine Base Branch",
             "evidence": ["tool-call", "message"], "observable": True},
            {"step_id": "finishing-a-development-branch:4",
             "title": "Step 4: Present Options",
             "evidence": ["message"], "observable": True},
            {"step_id": "finishing-a-development-branch:5",
             "title": "Step 5: Execute Choice",
             "evidence": ["tool-call", "git-commit"], "observable": True},
            {"step_id": "finishing-a-development-branch:6",
             "title": "Step 6: Cleanup Workspace",
             "evidence": ["tool-call", "tool-result"], "observable": True},
        ],
        "verification-before-completion": [
            {"step_id": "verification-before-completion:1",
             "title": "1. IDENTIFY: What command proves this claim?",
             "evidence": [], "observable": False},
            {"step_id": "verification-before-completion:2",
             "title": "2. RUN: Execute the FULL command (fresh, complete)",
             "evidence": ["tool-call", "tool-result"], "observable": True},
            {"step_id": "verification-before-completion:3",
             "title": "3. READ: Full output, check exit code, count failures",
             "evidence": ["tool-result"], "observable": True},
            {"step_id": "verification-before-completion:4",
             "title": "4. VERIFY: Does output confirm the claim?",
             "evidence": [], "observable": False},
            {"step_id": "verification-before-completion:5",
             "title": "5. ONLY THEN: Make the claim",
             "evidence": ["message"], "observable": True},
        ],
        "diagnosing-superpowers": [
            {"step_id": "diagnosing-superpowers:1",
             "title": "Problem intake.",
             "evidence": ["message"], "observable": True},
            {"step_id": "diagnosing-superpowers:2",
             "title": "Locate.",
             "evidence": ["tool-call", "artifact"], "observable": True},
            {"step_id": "diagnosing-superpowers:3",
             "title": "Triage.",
             "evidence": ["delegation", "tool-call"], "observable": True},
            {"step_id": "diagnosing-superpowers:4",
             "title": "Report.",
             "evidence": ["artifact", "message"], "observable": True},
            {"step_id": "diagnosing-superpowers:5",
             "title": "GitHub issues — when report §7 says possible or likely, or your partner asks.",
             "evidence": ["tool-call", "message"], "observable": True},
            {"step_id": "diagnosing-superpowers:6",
             "title": "Export — only when your partner asks for a bundle; never build one unprompted.",
             "evidence": ["artifact", "delegation"], "observable": True},
            {"step_id": "diagnosing-superpowers:7",
             "title": "Similar sessions — when asked.",
             "evidence": ["tool-call", "delegation"], "observable": True},
        ],
    }


def test_evidence_classes_vocabulary_frozen():
    assert sp.EVIDENCE_CLASSES == (
        "skill-marker", "declared", "tool-call", "tool-result", "test-run",
        "git-commit", "artifact", "message", "delegation", "status")


# ------------------------------------------------- R12: no percentages pin

def test_no_percentage_in_detection_copy():
    """Confidence is expressed ONLY as high/medium/low + rule IDs (R12)."""
    for blob in (sp.__file__ and Path(sp.__file__).read_text("utf-8"),):
        # percent signs only ever allowed inside %-format code, and there
        # is none in this data table: pin zero '%' characters outside the
        # file's leading docstring regex examples.
        body = blob.split('"""', 2)[2] if blob.count('"""') >= 2 else blob
        assert "%" not in body.replace("%s", "").replace("%d", "")
