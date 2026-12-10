"""v0.0.10 knife M1 — the profile MECHANISM suite (Strategy+Spec+Registry).

Covers contracts/semantic-pipeline.md §19 and
docs/architecture/methodology-evidence-profile.md §2/§4:

  1. register-time validation ("註冊即 lint"): every defect raises
     ValueError BEFORE anything is stored — bad block versions, kebab-id
     violations, stability roster, non-compiling regex, cite-less rows,
     unknown/missing slot names, gate vocabulary, non-Profile input;
  2. lookup law: get() misses return None (honest degradation, never
     raise, never guess);
  3. conflict law: duplicate id under a different object refused at BOTH
     doors (direct register() and the RuntimeSpec.profiles slice), same
     object is a no-op;
  4. seam law: the registry's 6th slice merges into the ONE table
     argus.profiles.PROFILES (object identity), withdraws on
     unregister, and does not disturb the runtime-injection slices —
     proven jointly with the UNCHANGED fakeflow suite;
  5. carrier boundary: M1 shipped the mechanism only (the sentinel
     inverted BY DESIGN in M2 — the superpowers port now rides the
     built-in slice seam, see test_builtins_register_the_superpowers_profile);
  6. contract anchors: §19 is pure addition (§§1–18 byte-frozen vs
     BASE, git sentinel like the §15/§16 family) and openapi is
     UNTOUCHED this knife (no wire change).

Registration hygiene mirrors fixtures/fakemethodology: every registration
is torn down — pytest does not isolate module state.
"""
import subprocess
from pathlib import Path

import pytest

from argus import profiles as P
from argus.backend import runtimes_registry as registry

ROOT = Path(__file__).resolve().parent.parent
BASE_REF = "acc4ec6"          # knife M1 branch point (v0.0.9 closeout tip)


def _meta(pid="m1-probe", **kw):
    return P.MetaBlock(version=1, id=pid, **kw)


def _spec(**kw):
    return registry.RuntimeSpec(runtime_id=kw.pop("runtime_id", "m1-carrier"),
                                canonicalize=lambda raw: [], **kw)


@pytest.fixture
def clean_table():
    before = dict(P.PROFILES)
    yield
    P.PROFILES.clear()
    P.PROFILES.update(before)


# ------------------------------------------------- 1. register-time lint ---

def test_validate_rejects_non_profile():
    with pytest.raises(ValueError, match="takes a Profile"):
        P.register({"meta": {"id": "dict-is-not-a-profile"}})


def test_validate_requires_meta_block():
    with pytest.raises(ValueError, match="no meta block"):
        P.validate(P.Profile(gating=P.GatingBlock(version=1)))


@pytest.mark.parametrize("bad_version", ["1", 1.0, True, None])
def test_bad_block_versions_rejected(bad_version):
    blk = P.GatingBlock(version=bad_version)
    with pytest.raises(ValueError, match="version must be an int"):
        P.validate(P.Profile(meta=_meta(), gating=blk))


@pytest.mark.parametrize("bad_version", [0, -3])
def test_block_version_below_one_rejected(bad_version):
    # an int, but not a read-side-tolerant version start
    with pytest.raises(ValueError, match="version must be >= 1"):
        P.validate(P.Profile(meta=_meta(),
                             grammar=P.GrammarBlock(version=bad_version)))


@pytest.mark.parametrize("bad_id", ["Bad_Id", "UPPER", "a b", "", "-x",
                                    "x-", "x--y", "x.yaml"])
def test_id_must_be_kebab(bad_id):
    with pytest.raises(ValueError, match="kebab-string"):
        P.validate(P.Profile(meta=_meta(pid=bad_id)))


@pytest.mark.parametrize("stability", ["beta", "experimental", "", None])
def test_stability_roster(stability):
    with pytest.raises(ValueError, match="stability"):
        P.validate(P.Profile(meta=_meta(stability=stability)))


@pytest.mark.parametrize("gate", ["always", "identityOnly", "", None])
def test_gate_vocabulary_is_18s_two_values(gate):
    with pytest.raises(ValueError, match="observation_gate"):
        P.validate(P.Profile(meta=_meta(),
                             gating=P.GatingBlock(version=1,
                                                  observation_gate=gate)))


def test_regex_slots_must_compile():
    for blk in (P.IdentityBlock(version=1, fingerprints=(
                    {"pattern": "([unclosed", "cite": "docs"},)),
                P.GrammarBlock(version=1, contract_paths=(
                    {"pattern": "*", "cite": "docs"},))):
        with pytest.raises(ValueError, match="does not compile"):
            P.validate(P.Profile(meta=_meta(), identity=blk
                                 if isinstance(blk, P.IdentityBlock)
                                 else None,
                                 grammar=blk if isinstance(blk, P.GrammarBlock)
                                 else None))


def test_grammar_rows_without_cite_rejected():
    with pytest.raises(ValueError, match="cite"):
        P.validate(P.Profile(
            meta=_meta(),
            grammar=P.GrammarBlock(version=1,
                                   lines=({"kind": "ledger",
                                           "pattern": "^Task"},))))


def test_cite_must_be_non_empty_string():
    for cite in ("", "   ", None, 7):
        with pytest.raises(ValueError, match="cite"):
            P.validate(P.Profile(
                meta=_meta(),
                identity=P.IdentityBlock(version=1, fingerprints=(
                    {"pattern": "^x", "cite": cite},))))


def test_unknown_slot_names_rejected():
    # a typo'd slot silently never matches — the roster is the law
    with pytest.raises(ValueError, match="unknown slot"):
        P.validate(P.Profile(
            meta=_meta(),
            grammar=P.GrammarBlock(version=1, lines=(
                {"kind": "ledger", "pattern": "^Task", "cite": "d",
                 "regex": "extra"},))))


def test_missing_required_slot_rejected():
    with pytest.raises(ValueError, match="missing required"):
        P.validate(P.Profile(
            meta=_meta(),
            grammar=P.GrammarBlock(version=1, scripts=(
                {"name": "pytest", "cite": "d"},))))  # invoke_pattern absent


def test_conformance_rows_checked_too():
    with pytest.raises(ValueError, match="missing required"):
        P.validate(P.Profile(
            meta=_meta(),
            conformance=P.ConformanceBlock(
                version=1, pins=({"grammar_row": "lines[0]"},))))


# ---------------------------------------------------------- 2. accept side ---

def test_minimal_meta_only_profile_is_legal():
    prof = P.Profile(meta=_meta())
    P.validate(prof)            # no raise


def test_check_row_cite_is_optional():
    # §2's checks row carries no cite slot — must not be forced
    P.validate(P.Profile(
        meta=_meta(),
        grammar=P.GrammarBlock(version=1, checks=(
            {"check": "lint", "tool": "ruff", "pattern": "^Found",
             "requires_zero_failure": True},))))


def test_script_task_arg_is_optional_slot():
    P.validate(P.Profile(
        meta=_meta(),
        grammar=P.GrammarBlock(version=1, scripts=(
            {"name": "gate", "invoke_pattern": r"\bgate\b", "cite": "d"},
            {"name": "task", "invoke_pattern": r"\btask\b",
             "task_arg": True, "cite": "d"},))))


def test_empty_fingerprints_is_the_legal_norm():
    # Path B 無指紋方法論 (spec §2: 空陣列＝合法常態)
    P.validate(P.Profile(
        meta=_meta(),
        identity=P.IdentityBlock(version=1, fingerprints=(),
                                 declared_ok=True)))


def test_full_six_block_profile_validates():
    P.validate(P.Profile(
        meta=_meta(display_name="M1 Probe", labels={"zh": "探針"},
                   view_hints=["rail"]),
        identity=P.IdentityBlock(version=1, fingerprints=(
            {"pattern": r"^m1-probe:", "cite": "docs §1",
             "event_scope": "tool_call"},), declared_ok=False),
        grammar=P.GrammarBlock(version=2, contract_paths=(
            {"pattern": r"specs/\d+-[a-z-]+/plan\.md", "cite": "docs §2"},),
            lines=({"kind": "ledger", "pattern": r"^Task \d+: complete",
                    "cite": "docs §3"},),
            scripts=({"name": "probe", "invoke_pattern": r"\bprobe\b",
                      "cite": "docs §4"},),
            claims=({"kind": "prose", "pattern": r"claims", "cite": "d"},),
            checks=({"check": "suite", "tool": "pytest",
                     "pattern": r"\d+ passed",
                     "requires_zero_failure": True},)),
        workflow=P.WorkflowBlock(version=1,
                                phases={"plan": "planning"},
                                phase_order=("plan",),
                                skill_steps={"probe-run": (
                                    {"step_id": "S1", "title": "go",
                                     "observable": True,
                                     "evidence": ["plan"]},)},
                                evidence_classes=("artifact",)),
        conformance=P.ConformanceBlock(
            version=1,
            pins=({"grammar_row": "lines[0]", "test_id": "test_x"},),
            counterexamples=({"rule": "no-heart-reading",
                              "test_id": "test_y"},),
            provenance="verbatim extraction, drift-checked"),
        gating=P.GatingBlock(version=1,
                             observation_gate="grammar_scoped")))


# --------------------------------------------------- 3. lookup & the table ---

def test_lookup_miss_returns_none(clean_table):
    assert P.get("never-registered") is None


def test_direct_door_roundtrip(clean_table):
    prof = P.Profile(meta=_meta())
    P.register(prof)
    assert P.get("m1-probe") is prof
    # M2: the built-in superpowers profile is on the table too — the
    # probe roster reads AROUND the built-ins (the seam law, not the
    # roster law). v0.0.11 K1: hermes-kanban joins the built-in roster —
    # flat list update, mechanism unchanged.
    assert [pid for pid in P.profile_ids()
            if pid not in ("superpowers", "hermes-kanban")] == ["m1-probe"]
    assert P.unregister("m1-probe") is prof
    assert P.unregister("m1-probe") is None
    assert P.get("m1-probe") is None


def test_same_object_reregister_is_noop(clean_table):
    prof = P.Profile(meta=_meta())
    P.register(prof)
    P.register(prof)                     # idempotent, no raise
    assert P.get("m1-probe") is prof


def test_duplicate_id_different_object_refused(clean_table):
    P.register(P.Profile(meta=_meta()))
    with pytest.raises(ValueError, match="already registered"):
        P.register(P.Profile(meta=_meta()))


def test_builtins_register_the_superpowers_profile():
    # M2 boundary INVERSION (was M1's carrier boundary "the mechanism
    # only"): the built-in hermes registration now CARRIES the first
    # full profile — through the registry's built-in 6th-slice seam
    # (contracts §20), i.e. the same door a runtime-declared slice
    # rides, so the entry is owned, withdrawable and frozen like any
    # slice-landed profile.
    assert registry.profiles() is P.PROFILES
    prof = P.get("superpowers")
    assert prof is registry.superpowers_profile()
    assert prof.meta.id == "superpowers" and prof.gating is not None
    assert prof.gating.observation_gate == "identity_scoped"
    spec = registry.lookup("hermes")
    assert spec is not None
    assert spec.profiles.get("superpowers") is prof   # slice ownership
    registry.unregister("hermes")
    try:
        assert P.get("superpowers") is None           # §20 withdraw law
    finally:
        registry.register(spec)                       # re-wire via slice
        assert P.get("superpowers") is prof


# ------------------------------------------- 4. the registry 6th slice ---

def test_slice_and_accessor_share_one_table(clean_table):
    prof = P.Profile(meta=_meta())
    registry.register(_spec(profiles={"m1-probe": prof}))
    try:
        assert registry.profiles() is P.PROFILES
        assert P.get("m1-probe") is prof
    finally:
        registry.unregister("m1-carrier")
    assert P.get("m1-probe") is None        # withdrawn with the runtime


def test_slice_conflict_refuses_shadowing(clean_table):
    a, b = P.Profile(meta=_meta()), P.Profile(meta=_meta())
    registry.register(_spec(runtime_id="m1-c1", profiles={"m1-probe": a}))
    try:
        with pytest.raises(ValueError, match="already registered"):
            registry.register(_spec(runtime_id="m1-c2",
                                    profiles={"m1-probe": b}))
        # refusal is atomic: the second runtime never landed
        assert registry.lookup("m1-c2") is None
        assert P.get("m1-probe") is a
    finally:
        registry.unregister("m1-c1")


def test_slice_malformed_profile_refused_before_mutation(clean_table):
    bad = P.Profile(meta=_meta(), gating=P.GatingBlock(
        version=1, observation_gate="whenever"))
    try:
        registry.register(_spec(profiles={"m1-probe": bad}))
        pytest.fail("malformed profile must not register")
    except ValueError as exc:
        assert "observation_gate" in str(exc)
        assert registry.lookup("m1-carrier") is None
        assert P.get("m1-probe") is None


def test_slice_key_must_match_meta_id(clean_table):
    with pytest.raises(ValueError, match="does not match"):
        registry.register(_spec(profiles={"wrong-key":
                                          P.Profile(meta=_meta())}))


def test_reregistration_replaces_own_slice_atomically(clean_table):
    a = P.Profile(meta=_meta())
    registry.register(_spec(profiles={"m1-probe": a}))
    try:
        b = P.Profile(meta=_meta(),
                      gating=P.GatingBlock(version=1,
                                           observation_gate="grammar_scoped"))
        registry.register(_spec(profiles={"m1-probe": b}))
        assert P.get("m1-probe") is b        # replacement, not conflict
    finally:
        registry.unregister("m1-carrier")


def test_profile_slice_inert_to_runtime_planes(clean_table):
    """6th slice without disturbing the others: fingerprints/workflows
    aggregates keep their exact built-in rosters before, during and after
    a profile-only registration (the fakeflow suite re-proves the full
    behavior law UNCHANGED; this pins the aggregate identity here)."""
    fp_before, wf_before = registry.fingerprints(), registry.workflows()
    fp_keys, wf_keys = sorted(fp_before), sorted(wf_before)
    registry.register(_spec(profiles={"m1-probe": P.Profile(meta=_meta())}))
    try:
        assert registry.fingerprints() is fp_before   # THE live objects
        assert registry.workflows() is wf_before
        assert sorted(registry.fingerprints()) == fp_keys
        assert sorted(registry.workflows()) == wf_keys
    finally:
        registry.unregister("m1-carrier")
    assert sorted(registry.fingerprints()) == fp_keys
    assert sorted(registry.workflows()) == wf_keys


def test_runtime_spec_default_slice_is_empty_dict():
    spec = registry.RuntimeSpec(runtime_id="plain", canonicalize=lambda r: [])
    assert spec.profiles == {}


# ------------------------------------------------ 5. contract §19 anchors ---

def _git_show(ref: str, rel: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{rel}"],
                          capture_output=True, text=True, check=True).stdout


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2 convention: git-history sentinel "
                    "needs a .git checkout; skip cleanly without one")
def test_semantic_pipeline_19_is_additive_only():
    text = (ROOT / "contracts" / "semantic-pipeline.md").read_text()
    assert "## 19. §Profile-Registration" in text
    for word in ("sixth registry slice", "argus.profiles.PROFILES",
                 "註冊即 lint", "零 runtime schema validator",
                 "kebab", "pure-data leaf"):
        assert word in text, word
    head = text.split("## 19.")[0]
    base = _git_show(BASE_REF, "contracts/semantic-pipeline.md")
    assert head.strip() in base        # §1–§18 byte-verbatim anchor


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2 convention: git-history sentinel "
                    "needs a .git checkout; skip cleanly without one")
def test_contracts_diff_vs_base_is_pure_additive():
    diff = subprocess.run(["git", "-C", str(ROOT), "diff", BASE_REF, "--",
                           "contracts/semantic-pipeline.md"],
                          capture_output=True, text=True, check=True).stdout
    minus = [ln for ln in diff.splitlines()
             if ln.startswith("-") and not ln.startswith("---")]
    assert not minus, minus


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2 convention: git-history sentinel "
                    "needs a .git checkout; skip cleanly without one")
def test_openapi_untouched_this_knife():
    """M1 is mechanism-only: zero wire change, so zero RE-PIN — the
    openapi file must be byte-identical to BASE (§19 states the law).

    RE-KEYED by the v0.0.10.2 Knife-3 schema amendment (OWNER「H4做」
    12/10): ToolResultPayload required:[ok] -> OPTIONAL tristate joins
    the file's legitimate-edit history (same discipline as the v0.0.11
    RE-PIN blade did for 附錄 A): the diff must now contain NOTHING but
    that one minus line + H4-commented additions; the whole-file hash
    sentinel (test_storage_migration_v006) carries the re-pin, and
    tests/test_v0102_h4_tristate.py pins the semantic law."""
    diff = subprocess.run(["git", "-C", str(ROOT), "diff", BASE_REF, "--",
                           "contracts/argus.openapi.yaml"],
                          capture_output=True, text=True, check=True).stdout
    minus = [ln for ln in diff.splitlines()
             if ln.startswith("-") and not ln.startswith("---")]
    assert minus == ["-      required: [ok]"], minus
    plus = [ln for ln in diff.splitlines()
            if ln.startswith("+") and not ln.startswith("+++")]
    assert plus, "H4 amendment must carry its documentation lines"


def test_gate_law_roster_matches_contract_text():
    # the two §18 values are the closed vocabulary — sync sentinel between
    # the module constant and the contract file it implements
    text = (ROOT / "contracts" / "semantic-pipeline.md").read_text()
    for value in P.OBSERVATION_GATES:
        assert value in text
    assert {"identity_scoped", "grammar_scoped"} == set(P.OBSERVATION_GATES)
