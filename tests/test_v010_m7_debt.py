"""v0.0.10 M7 — evidence-gated DEBT refactor: regression pins (pool 1-5).

The knife (owner 12/07 「掃描技術債＋善用抽象/design patterns」, discipline
ADR-0005/0006 + karpathy 三律): every abstraction here is paid for by
duplication evidence recorded in docs/evidence/v010-m7/DEBT.md, and each
lane below pins WHAT the evidence-gated form guarantees:

  pool 1  EVIDENCE_METHODOLOGIES derived from the live profile table
          (註冊即出欄 / 除名即除欄 — register-without-touching lists,
          unregister-then-gone, BOTH the compat constant AND the wire
          face) + no hand-maintained row can be reintroduced unnoticed.
  pool 2  skill_steps() bridge derived from profiles; the two surviving
          identity-pinned artifact bridges keep their object-identity law.
  pool 3  trace.Run.methodology widened to the open value space the
          contract already ships — pinned by flowing a SECOND
          methodology id through the pure model, + the wire-impact
          proof (openapi carries NO enum on that field -> no RE-PIN).
  pool 4  test-execution recognition consolidated into ONE global
          policy module (owner ruling 12/07: language-axis GLOBAL,
          profiles may only reference) — byte-identical patterns,
          single-source reference pin, vocabulary-out-of-steps scan.
  pool 5  web runRow tone driven from the roster constant (behavior
          unchanged; see web/src/runRow.test.ts M7 leg).

ADR-0002/iron-law discipline: nothing here guesses; every assertion
names the law it nails.
"""
import json
import re
from pathlib import Path

import pytest
import yaml

from argus import check_grammars as cg
from argus import evidence_grammar as eg
from argus import profiles as P
from argus import steps
from argus import trace
from argus.adapters import superpowers as sp
from argus.backend import runtimes_registry as reg

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())


def _m7_throwaway(profile_id="m7-throwaway", *, grammar=True,
                  skill_steps=None):
    """A minimal LEGAL profile (meta + optional grammar/workflow blocks)
    used only by the register→appear / unregister→gone pins. One grammar
    row replicates the ledger task-complete SHAPE — the test proves the
    lanes key off the BLOCK'S PRESENCE (capability), not off any list
    naming a real methodology."""
    blocks = {"meta": P.MetaBlock(version=1, id=profile_id)}
    if grammar:
        blocks["grammar"] = P.GrammarBlock(
            version=1,
            contract_paths=({"pattern": re.escape(eg.SDD_PLAN_ROOT)
                             + r"[^/]+/progress\.md",
                             "cite": "M7 regression pin row"},),
            lines=({"kind": "task-complete",
                    "pattern": eg.LEDGER_LINES[0]["pattern"].pattern,
                    "cite": "M7 regression pin row (shape of the ledger "
                            "completion row)"},))
    if skill_steps is not None:
        blocks["workflow"] = P.WorkflowBlock(version=1,
                                            skill_steps=skill_steps)
    return P.Profile(**blocks)


@pytest.fixture
def _clean_throwaway():
    yield
    P.unregister("m7-throwaway")


# ------------------------------------------------------ pool 1: derived gate ---

def test_no_hand_maintained_row_can_be_reintroduced_unnoticed():
    """The retired static frozenset stays retired: evidence_grammar must
    not contain an assignment `EVIDENCE_METHODOLOGIES = ...` again — the
    derived face is the only legal form (DEBT.md pool 1)."""
    src = (ROOT / "argus" / "evidence_grammar.py").read_text(
        encoding="utf-8")
    assert not re.search(r"^EVIDENCE_METHODOLOGIES\s*=", src, re.M)


def test_register_makes_the_constant_face_appear(_clean_throwaway):
    """註冊即出欄 (compat-constant lane): a throwaway profile with a
    grammar row surfaces in eg.EVIDENCE_METHODOLOGIES WITHOUT touching
    any hand list — and disappears on unregister."""
    assert "m7-throwaway" not in eg.EVIDENCE_METHODOLOGIES
    P.register(_m7_throwaway())
    assert "m7-throwaway" in eg.EVIDENCE_METHODOLOGIES
    assert "superpowers" in eg.EVIDENCE_METHODOLOGIES   # built-in intact
    P.unregister("m7-throwaway")
    assert "m7-throwaway" not in eg.EVIDENCE_METHODOLOGIES


def test_grammarless_profile_stays_out_of_the_gate(_clean_throwaway):
    """M7 review finding (F1): the block-presence law needs BOTH faces —
    a REGISTERED profile WITHOUT a grammar block must NOT enter
    EVIDENCE_METHODOLOGIES (kills the `has_grammar -> always True`
    mutation that survived the original suite)."""
    prof = P.Profile(meta=P.MetaBlock(version=1, id="m7-grammarless"))
    assert "m7-grammarless" not in eg.EVIDENCE_METHODOLOGIES
    P.register(prof)
    assert "m7-grammarless" not in eg.EVIDENCE_METHODOLOGIES
    P.unregister("m7-grammarless")


def test_register_makes_the_wire_face_appear(_clean_throwaway):
    """註冊即出欄 (wire/gate lane + DERIVATION lane, the full loop): the
    throwaway's grammar rows PRODUCE EVIDENCE — the sdd face renders for
    a run tagged to it — then vanishes on unregister. No shipped file
    was edited between the two observations."""
    stream = [{
        "event_id": "01a229f1-2800-700a-8000-0000000000d1",
        "occurred_at": "2026-11-30T00:00:00+00:00",
        "source": {"runtime": "m7", "native_id": "n0",
                   "native_type": "message",
                   "raw_ref": "raw://live/01a229f1-2800-700a-8000-0000000000d1"},
        "trace": {"run_id": "m7-face-1"}, "seq": 0, "kind": "tool_call",
        "payload": {"name": "write_file",
                    "args_excerpt": json.dumps(
                        {"path": ".superpowers/sdd/t1/progress.md",
                         "content": "Task 9: complete (commits a..b, "
                                    "review clean)."})}}]
    raw = {e["event_id"]: json.dumps(e["payload"], ensure_ascii=False)
           for e in stream}
    meta = {e["event_id"]: e.get("metadata") or {} for e in stream}

    P.register(_m7_throwaway())
    assert steps.evidence_plane_open("m7-throwaway")
    recs = steps.derive_sdd_evidence(stream, raw, meta,
                                     methodology="m7-throwaway")
    assert recs and recs[0]["status"] == "file-landed", recs

    P.unregister("m7-throwaway")
    assert not steps.evidence_plane_open("m7-throwaway")
    assert steps.derive_sdd_evidence(stream, raw, meta,
                                     methodology="m7-throwaway") == []


def test_superpowers_gating_untouched_by_the_derivation(_clean_throwaway):
    """§18/§20 behavior law restated at the M7 seam: the derivation
    feeds the grammar_scoped/roster lane ONLY — superpowers keeps its
    identity_scoped gate (its profile still DECLARES identity_scoped,
    and the wire seam is unchanged from the M2 golden)."""
    prof = P.get("superpowers")
    assert prof.gating.observation_gate == "identity_scoped"
    assert steps.evidence_plane_open("superpowers")
    # v0.0.11 K1: 「註冊即出欄」means what it says — the second built-in
    # profile (hermes-kanban, grammar block present) joins the DERIVED
    # roster with zero roster-keeping code. superpowers' OWN face (line
    # above) is untouched: the lane growth is exactly M7's law.
    assert eg.EVIDENCE_METHODOLOGIES == frozenset({"superpowers",
                                                   "hermes-kanban"})


# --------------------------------------------------- pool 2: bridge collapse ---

def test_skill_steps_bridge_is_derived_from_profiles(_clean_throwaway):
    """The hand row is gone: registering a profile with a step table
    surfaces it through reg.skill_steps() with NO edit to the registry;
    unregistering degrades the row away (steps projection back to
    stage-direct, never an invented step)."""
    steps_table = {"m7-skill": [{"step_id": "m7-skill:1",
                                 "title": "pin the bridge",
                                 "evidence": ["tool-call"],
                                 "observable": True}]}
    P.register(_m7_throwaway(skill_steps=steps_table))
    table = reg.skill_steps().get("m7-throwaway")
    assert table is not None
    assert [dict(r) for r in table["m7-skill"]] == steps_table["m7-skill"]
    P.unregister("m7-throwaway")
    assert reg.skill_steps().get("m7-throwaway") is None


def test_skill_steps_superpowers_row_is_the_module_table():
    """Single source preserved through derivation: the contributed rows
    are literally the profile module's table objects (§19/§20 freeze law
    — a view, not a copy)."""
    table = reg.skill_steps()["superpowers"]
    assert table.keys() == sp.SKILL_STEPS.keys()
    for skill, rows in table.items():
        assert rows is sp.SKILL_STEPS[skill]


def test_surviving_artifact_bridges_keep_object_identity():
    """The PROVEN minimal bridges (DEBT.md pool 2, rejected-derivation
    rows): marker/workflow faces must keep returning the exact compiled
    /dict objects the identity-plane pins bind."""
    assert reg.adapter_marker("superpowers") is sp._MARKER_RE
    assert reg.adapter_workflow("superpowers") is sp.WORKFLOW
    assert reg.fingerprints()["superpowers"] is sp._MARKER_RE


# ------------------------------------------------------ pool 3: trace widen ---

def test_second_methodology_id_flows_the_legacy_model():
    """A second methodology id (the shape P-091 will introduce) flows
    through the pure Run model untouched: construction, to_dict and
    summary_row all pass the name through verbatim — the old Literal was
    a type-checker-only lock, never a runtime gate."""
    run = trace.Run(session_id="s1", methodology="kiro-sdd")
    assert run.to_dict()["methodology"] == "kiro-sdd"
    assert run.summary_row()["methodology"] == "kiro-sdd"
    assert trace.Run(session_id="s2").methodology == "unrecognized"


def test_wire_has_no_methodology_enum_no_repin_needed():
    """The zero-wire-impact proof for pool 3: every wire schema's
    `methodology` field is an open string with NO enum — the Literal
    removal cannot change a single response byte (hence: no RE-PIN)."""
    for name, schema in DOC["components"]["schemas"].items():
        props = (schema or {}).get("properties", {})
        if "methodology" in props:
            assert "enum" not in props["methodology"], name


# --------------------------------------------- pool 4: global recognition ----

def test_test_recognition_has_one_global_home_single_source():
    """The consolidation law: steps compiles the REFERENCE, so the
    pattern string exists exactly once in shipped code — HERE (the
    pre-M7 state had it in steps.py:58 while this module owned the
    classifier/upgrade planes — the split the owner ruling closed).

    M8 amendment (this knife's mandate): the byte-identical leg now
    binds the design §5.3 CORE as the frozen PREFIX of the global
    pattern (the widening adds cite-verified alternation arms AFTER
    it — tests/test_v010_m8_runners.py pins the arm list); the single-
    home equality (steps compiles the reference) is UNCHANGED."""
    assert steps.VERIFICATION_PATTERNS["test-observed"].pattern == \
        cg.TEST_OBSERVED_PATTERN
    # the move was a pure relocation of the §5.3 bytes (pre-M7 pin),
    # and M8 kept them byte-identical at the head:
    assert cg.TEST_OBSERVED_PATTERN.startswith(
        r"pytest|npm (run )?test|cargo test|vitest|jest")


def test_steps_hints_construction_carries_no_runner_names():
    """R15 law, widened to the hints plane (the same block-scan idiom as
    test_grammar_law_code_holds_no_tool_names on CHECK_PATTERNS): the
    VERIFICATION_PATTERNS construction lines in steps.py contain zero
    runner vocabulary — a reintroduced literal reddens this pin."""
    import inspect
    src = inspect.getsource(steps)
    block = re.search(r"(?ms)^VERIFICATION_PATTERNS = \{.*?^\}", src)
    assert block, "VERIFICATION_PATTERNS construction block not found"
    for name in ("pytest", "vitest", "jest", "cargo", "eslint",
                 "tsc", "mocha", "rspec", "rubocop"):
        assert name not in block.group(0), name


def test_check_pattern_composition_byte_identical_after_move():
    """The classifier stays the SUPERSET it was: hints pattern + the
    registered `go test` increment, composed from the one global home."""
    assert steps.CHECK_PATTERNS["test"].pattern == (
        cg.TEST_OBSERVED_PATTERN + "|" + cg.CHECK_COMMAND_CLASSES["test"])


def test_recognition_stays_global_not_profile_scoped():
    """Owner ruling 12/07 出口條件: the table is GLOBAL — the superpowers
    profile only REFERENCES these rows (its grammar.checks rows are
    extracted from this module); it must not own a private runner
    vocabulary."""
    prof = P.get("superpowers")
    assert len(prof.grammar.checks) == len(cg.CHECK_SUMMARY_GRAMMARS)
    for prow, grow in zip(prof.grammar.checks, cg.CHECK_SUMMARY_GRAMMARS):
        assert prow["tool"] == grow["tool"] and \
            prow["pattern"] == grow["pattern"]
