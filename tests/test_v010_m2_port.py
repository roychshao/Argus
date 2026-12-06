"""v0.0.10 knife M2 — the superpowers PORT suite (profile becomes the
serving read source) + the M1-review pre-fixes.

Covers contracts/semantic-pipeline.md §20 and the mandatory M2 items:

  1. extraction, not duplication: every profile row equals its source
     (evidence_grammar / check_grammars / the moved descriptor tables) —
     the M-5 drift check, per family;
  2. the dual-direction trap (regression pair for the derivator
     parameterization): foreign-tagged bytes claim NOTHING, and the
     same bytes on a superpowers run claim everything — the red
     direction is proven against a deliberately-broken resolver too
     (silent-global-fallback mutation);
  3. wire-face equivalence: the profile-served derivation is
     byte-identical to the legacy module-table path on the REAL corpus
     streams (this is the port's acceptance law, mirrored in-process;
     the full-wire before/after golden lives in
     docs/evidence/v010-m2/golden_wire.py + GOLDEN.sha256);
  4. freeze law: registered Profile slots reject mutation (nested
     dict/tuple/list slots); idempotent; both doors;
  5. withdraw law (M1 minors M-C/M-D + the fingerprint/workflow audit):
     pops are identity-guarded; a door-cross replacement leaves the
     foreign entry and WARNS; a shared-object two-carrier withdraw keeps
     the table populated;
  6. conformance matrix (the §20-scoped collection-time half of spec
     §4 rule 2): every pin/counterexample test_id resolves to a real
     test function;
  7. the shim: adapters/superpowers.py carries zero data (pure
     re-exports + the rewriter functions); single-PROFILES-read roster.
"""
import copy
import json
import re
import subprocess
import warnings
from pathlib import Path

import pytest

from argus import evidence_grammar as eg
from argus import profiles as P
from argus import steps
from argus.adapters import superpowers as sp
from argus.backend import runtimes_registry as registry
from argus.profiles import superpowers as spf

ROOT = Path(__file__).resolve().parent.parent

PORT_PROFILE = P.get("superpowers")


def _spec(**kw):
    return registry.RuntimeSpec(runtime_id=kw.pop("runtime_id", "m2-carrier"),
                                canonicalize=lambda raw: [], **kw)


@pytest.fixture
def clean_table():
    before = dict(P.PROFILES)
    yield
    P.PROFILES.clear()
    P.PROFILES.update(before)


def _streams():
    return json.loads((ROOT / "fixtures" / "synthetic" / "sdd_home"
                       / "streams.json").read_text(encoding="utf-8"))["streams"]


def _twin(ev):
    return {"payload": ev["payload"], "event_id": ev["event_id"]}


def sweep(stream):
    """The (events, raw_sweep, meta_sweep) triple the wire assembles for
    a run — the raw twin is the payload JSON exactly as the ingest door
    lands it (same construction as tests/test_v0081_evidence)."""
    events = sorted(stream, key=lambda e: e["seq"])
    raw = {e["event_id"]: json.dumps(e["payload"], ensure_ascii=False)
           for e in events}
    meta = {e["event_id"]: e.get("metadata") or {} for e in events}
    return events, raw, meta


# ------------------------------------------------- 1. extraction, no dupes ---

def test_profile_grammar_rows_equal_their_source_tables():
    g = PORT_PROFILE.grammar
    assert [r["kind"] for r in g.lines] == [r["kind"] for r in eg.LEDGER_LINES]
    for prof_row, src_row in zip(g.lines, eg.LEDGER_LINES):
        assert re.compile(prof_row["pattern"]).pattern == src_row["pattern"].pattern
        assert prof_row["cite"] == src_row["cite"]
    assert [r["name"] for r in g.scripts] == [r["name"] for r in eg.SDD_SCRIPTS]
    for prof_row, src_row in zip(g.scripts, eg.SDD_SCRIPTS):
        assert re.compile(prof_row["invoke_pattern"]).pattern == src_row["pattern"].pattern
        assert (("task_arg" in prof_row) == (src_row["task_arg"] is not None))
        if "task_arg" in prof_row:
            assert re.compile(prof_row["task_arg"]).pattern == src_row["task_arg"].pattern
        assert prof_row["cite"] == src_row["cite"]
    assert len(g.contract_paths) == len(eg.SDD_CONTRACT_FILES)
    for prof_row, src_row in zip(g.contract_paths, eg.SDD_CONTRACT_FILES):
        assert src_row["file"] in prof_row["pattern"]
        assert eg.SDD_PLAN_ROOT in prof_row["cite"]
    assert [(r["kind"], re.compile(r["pattern"]).pattern)
            for r in g.claims] == [(r["kind"], r["pattern"].pattern)
                                   for r in eg.CLAIMS]
    from argus import check_grammars as cg
    assert [{k: v for k, v in r.items() if k != "cite"} for r in g.checks] == \
        [{k: v for k, v in r.items()} for r in cg.CHECK_SUMMARY_GRAMMARS]


def test_profile_identity_marker_string_is_verbatim():
    row = PORT_PROFILE.identity.fingerprints[0]
    assert row["pattern"] == r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*"  # §2
    assert re.compile(row["pattern"]).pattern == sp._MARKER_RE.pattern
    assert sp._MARKER_RE is spf._MARKER_RE


def test_profile_workflow_block_equals_the_moved_tables():
    w = PORT_PROFILE.workflow
    assert set(dict(w.phases)) == set(sp.WORKFLOW.values())   # pure view
    assert tuple(w.phase_order) == sp.PHASE_ORDER
    assert tuple(w.evidence_classes) == sp.EVIDENCE_CLASSES
    # the skill_steps slot carries the SAME objects the registry slice
    # serves (MappingProxy view over the owner dict — extraction, §20):
    assert w.skill_steps["brainstorming"] == sp.SKILL_STEPS["brainstorming"]
    for skill in sp.STAGE_DIRECT_SKILLS:
        assert skill not in dict(w.skill_steps)   # absence is the shape


def test_marker_regex_literal_occurs_once_in_shipped_code():
    hits = subprocess.run(
        ["grep", "-rn", "--include=*.py", "-F", "superpowers:[A-Za-z0-9]",
         "argus"],
        cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    foreign = [h for h in hits
               if not h.startswith("argus/profiles/superpowers.py:")]
    assert not foreign, foreign                # the OWNER file alone
    assert any("MARKER_PATTERN" in h for h in hits)


def test_conformance_test_ids_exist():          # §20 deferral-scope half
    c = PORT_PROFILE.conformance
    assert len(c.pins) == (len(PORT_PROFILE.grammar.contract_paths)
                           + len(PORT_PROFILE.grammar.lines)
                           + len(PORT_PROFILE.grammar.scripts)
                           + len(PORT_PROFILE.grammar.claims)
                           + len(PORT_PROFILE.grammar.checks))
    seen_rows = set()
    for row in c.pins:
        file_, test_ = row["test_id"].split("::")
        assert (ROOT / file_).exists(), row
        src = (ROOT / file_).read_text(encoding="utf-8")
        assert re.search(rf"def {re.escape(test_)}\b", src), row
        seen_rows.add(row["grammar_row"])
    for slot, rows in (("contract_paths", PORT_PROFILE.grammar.contract_paths),
                       ("lines", PORT_PROFILE.grammar.lines),
                       ("scripts", PORT_PROFILE.grammar.scripts),
                       ("claims", PORT_PROFILE.grammar.claims),
                       ("checks", PORT_PROFILE.grammar.checks)):
        for i in range(len(rows)):
            assert f"{slot}[{i}]" in seen_rows
    for row in c.counterexamples:
        file_, test_ = row["test_id"].split("::")
        assert re.search(rf"def {re.escape(test_)}\b",
                         (ROOT / file_).read_text(encoding="utf-8")), row


# ------------------------------------------------- 2. the dual-direction trap ---

TRAP_LEDGER = "Task 1: complete (commits 1a2b3c4..5d6e7f8, review clean)."
TRAP_PATH = ".superpowers/sdd/t1/progress.md"


def _trap_stream(run_id="trap-1"):
    def ev(seq, kind, payload, nid):
        return {"event_id": f"01a229f1-2800-700a-8000-00000000000{nid}",
                "occurred_at": f"2026-11-30T0{seq}:00:00+00:00",
                "source": {"runtime": "hermes", "native_id": f"n{seq}",
                           "native_type": "message",
                           "raw_ref": f"raw://live/01a229f1-2800-700a-8000-00000000000{nid}"},
                "trace": {"run_id": run_id}, "seq": seq, "kind": kind,
                "payload": payload}
    return [
        ev(0, "run_started", {"title": "trap corpus"}, "1"),
        ev(1, "tool_call", {"name": "write_file",
                            "args_excerpt": json.dumps(
                                {"path": TRAP_PATH,
                                 "content": TRAP_LEDGER})}, "2"),
        ev(2, "run_status", {"status": "done"}, "3"),
    ]


def test_trap_direction_foreign_tag_claims_nothing(clean_table):
    """§20 no-inheritance law: a run tagged to a profile-LESS methodology
    derives ZERO sdd records — even when its bytes are verbatim
    superpowers contract landings. (Before parameterization this path
    didn't exist at the derive level; before the profile it existed only
    as the static EVIDENCE_METHODOLOGIES exclusion — same behavior, now
    with the regression nailed at the derivator itself.)"""
    stream = _trap_stream()
    events, raw, meta = sweep(stream)
    assert steps.derive_sdd_evidence(events, raw, meta,
                                     methodology="fakeflow") == []
    assert not steps.evidence_plane_open("fakeflow")
    assert steps.evidence_plane_open("superpowers")   # the other direction
    assert not steps.evidence_plane_open(None)        # untagged == closed


def test_trap_direction_superpowers_claims_everything(clean_table):
    """The mirror leg: identical bytes, tagged superpowers -> the
    file-landed record ships. A resolver regression in EITHER direction
    goes RED here."""
    stream = _trap_stream()
    events, raw, meta = sweep(stream)
    recs = steps.derive_sdd_evidence(events, raw, meta,
                                     methodology="superpowers")
    assert recs and recs[0]["status"] == "file-landed"
    assert recs[0]["lines"][0]["text"] == TRAP_LEDGER


def test_trap_mutation_silent_global_fallback_is_dead(clean_table,
                                                      monkeypatch):
    """RED proof for the pair: break the adaptation point the forbidden
    way (profile-absent -> legacy rows as a GLOBAL default) and the
    foreign-tag leg must go RED — showing the tests guard the trap, not
    a tautology."""
    stream = _trap_stream()
    events, raw, meta = sweep(stream)
    real = steps._evidence_view

    def broken(methodology):
        v = real(methodology)
        return v if v is not None else steps._LEGACY_EVIDENCE_VIEW

    monkeypatch.setattr(steps, "_evidence_view", broken)
    assert steps.derive_sdd_evidence(events, raw, meta,
                                     methodology="fakeflow") != []  # red leg


def test_wire_gone_without_profile(clean_table):
    """The gate face reads the table live: unregister the profile and
    even a superpowers-tagged derivation yields nothing (§20: an
    unregistered profile's face renders nowhere — never the legacy rows
    as a fallback)."""
    stream = _trap_stream("trap-2")
    events, raw, meta = sweep(stream)
    assert steps.derive_sdd_evidence(events, raw, meta,
                                     methodology="superpowers") != []
    P.unregister("superpowers")
    try:
        assert steps.derive_sdd_evidence(events, raw, meta,
                                         methodology="superpowers") == []
    finally:
        P.register(registry.superpowers_profile())


# --------------------------------- 3. wire-face equivalence (in-process) ---

@pytest.mark.parametrize("fam", sorted(_streams()))
def test_profile_view_matches_legacy_view_on_corpus(fam):
    """The port's acceptance law at the derivator level: for EVERY
    family of the sdd_home corpus, derive over the legacy module-table
    view and over the PROFILE view must be byte-identical JSON."""
    events, raw, meta = sweep(_streams()[fam])
    legacy = steps.derive_sdd_evidence(events, raw, meta)
    ported = steps.derive_sdd_evidence(events, raw, meta,
                                       methodology="superpowers")
    assert json.dumps(ported, sort_keys=True) == \
        json.dumps(legacy, sort_keys=True), fam


def test_views_compile_to_equal_grammars():
    lv = steps._evidence_view(None)
    pv = steps._evidence_view("superpowers")
    for t in (".superpowers/sdd/x/progress.md",
              "/repo/.superpowers/sdd/v0081-famA/task-2-brief.md",
              "x/sdd/progress.md", ".superpowers/sdd/x/review-pkg.md",
              ".superpowers/sdd/x/notes.md",
              ".superpowers/sdd/a/b.diff"):
        assert bool(pv["path_re"].search(t)) == bool(lv["path_re"].search(t)), t
        assert [m.group(0) for m in pv["path_re"].finditer(t)] == \
               [m.group(0) for m in lv["path_re"].finditer(t)], t
    assert [r["kind"] for r in pv["lines"]] == \
        [r["kind"] for r in lv["lines"]]
    assert [r["name"] for r in pv["scripts"]] == \
        [r["name"] for r in lv["scripts"]]
    assert [r["kind"] for r in pv["claims"]] == [r["kind"] for r in lv["claims"]]
    for text in ("bash scripts/task-done 2 && echo x",
                 "git commit -m 'task-done 5 # x'",
                 "true; bash scripts/review-package 3",
                 "cat >> .superpowers/sdd/v1/progress.md <<EOF\n"
                 "Task 1: complete (review clean).\nEOF"):
        assert eg.script_of_command(text, pv["scripts"]) == \
            eg.script_of_command(text, lv["scripts"]), text
        assert eg.classify_append(text, pv["path_re"]) == \
            eg.classify_append(text, lv["path_re"]), text
        assert eg.matched_ledger_lines(text, pv["lines"]) == \
            eg.matched_ledger_lines(text, lv["lines"]), text


# ---------------------------------------------------------- 4. freeze law ---

def test_registered_profile_slots_reject_mutation(clean_table):
    """M1 review minor 3, closed at the port knife (big skill_steps
    dicts land here): post-lint mutation of registered nested slots is
    impossible, NOT merely undiscoverable."""
    prof = P.Profile(
        meta=P.MetaBlock(version=1, id="m2-freeze"),
        workflow=P.WorkflowBlock(version=1, phases={"plan": "p"},
                                 skill_steps={"s": [{"step_id": "S1"}]}),
        identity=P.IdentityBlock(
            version=1, fingerprints=({"pattern": r"^m2-freeze:",
                                       "cite": "suite probe"},)))
    P.register(prof)
    stored = P.get("m2-freeze")
    with pytest.raises(TypeError):
        stored.workflow.phases["k"] = "v"
    with pytest.raises(TypeError):
        stored.workflow.skill_steps["other"] = ()
    with pytest.raises(TypeError):          # row dicts are read-only views
        stored.identity.fingerprints[0]["pattern"] = r"evil"
    with pytest.raises(AttributeError):
        stored.meta.id = "renamed"
    P.unregister("m2-freeze")


def test_freeze_is_idempotent_and_keeps_object_identity(clean_table):
    prof = P.Profile(meta=P.MetaBlock(version=1, id="m2-idem",
                                       labels={"zh": "釘"}))
    P.register(prof)
    P.register(prof)                        # re-register: still a no-op
    assert P.get("m2-idem") is prof
    P.freeze(prof)
    assert P.get("m2-idem") is prof
    P.unregister("m2-idem")


def test_registry_door_freezes_slice_profiles(clean_table):
    prof = P.Profile(
        meta=P.MetaBlock(version=1, id="m2-slice"),
        grammar=P.GrammarBlock(version=1, lines=()))
    registry.register(_spec(profiles={"m2-slice": prof}))
    try:
        assert type(P.get("m2-slice").grammar.lines).__name__ == "tuple"
        with pytest.raises(AttributeError):
            P.get("m2-slice").grammar.lines.append({})
    finally:
        registry.unregister("m2-carrier")


# ------------------------------------------- 5. withdraw law (M-C / M-D) ---

def test_two_carriers_sharing_one_profile_object_no_false_withdraw(clean_table):
    """M1 minor M-C: the SAME Profile object in two spec slices; popping
    one carrier must leave the table populated for the surviving one."""
    prof = P.Profile(meta=P.MetaBlock(version=1, id="m2-shared"))
    registry.register(_spec(runtime_id="m2-c1", profiles={"m2-shared": prof}))
    registry.register(_spec(runtime_id="m2-c2", profiles={"m2-shared": prof}))
    try:
        registry.unregister("m2-c1")        # keeps the c2-owned entry
        assert P.get("m2-shared") is prof
    finally:
        registry.unregister("m2-c2")
    assert P.get("m2-shared") is None


def test_door_cross_replacement_withdraw_leaves_and_warns(clean_table):
    """M1 minor M-D: the direct door replaced id X while runtime R
    'owned' the key; unregistering R must NOT pop R' never-owned entry."""
    a = P.Profile(meta=P.MetaBlock(version=1, id="m2-x"))
    b = P.Profile(meta=P.MetaBlock(version=1, id="m2-x"))
    registry.register(_spec(runtime_id="m2-c3", profiles={"m2-x": a}))
    P.unregister("m2-x")
    P.register(b)                            # direct door replaced X
    with pytest.warns(UserWarning, match="skipped key"):
        spec = registry.unregister("m2-c3")
    assert P.get("m2-x") is b                # b stays; a never reclaimed it
    assert spec is not None
    P.unregister("m2-x")


def test_fingerprint_and_workflow_withdraw_same_guard():
    """The §20 pattern audit on the OTHER slices: a key the live table
    handed to a foreign object (door-cross replacement simulated via the
    bridge accessor) survives its former carrier's unregister — and
    warns. Popping it anyway is the M-D drift the M1 review reproduced."""
    pat_a = re.compile(r"m2fp:[a-z]+")
    pat_b = re.compile(r"m2fp:[0-9]+")
    wf_a, wf_b = {"s": "x"}, {"s": "y"}
    registry.register(_spec(runtime_id="m2-c4",
                            fingerprints={"m2-fp": pat_a},
                            workflows={"m2-wf": wf_a}))
    registry.fingerprints()["m2-fp"] = pat_b     # foreign takeover
    registry.workflows()["m2-wf"] = wf_b
    with pytest.warns(UserWarning, match="skipped key"):
        registry.unregister("m2-c4")
    assert registry.fingerprints().get("m2-fp") is pat_b
    assert registry.workflows().get("m2-wf") is wf_b
    # test hygiene: drop the m2 keys ONLY — the built-in superpowers
    # entries were never touched by this test and must not be rewritten.
    registry.fingerprints().pop("m2-fp", None)
    registry.workflows().pop("m2-wf", None)


def test_hermes_carrier_roundtrip_keeps_profile_lifecycle(clean_table):
    """The built-in wiring's withdraw symmetry: unregistering the
    carrier drops the profile WITH it (spec-slice ownership recorded at
    the §20 registry tail); re-registering restores it."""
    spec = registry.lookup("hermes")
    assert spec.profiles.get("superpowers") is PORT_PROFILE
    registry.unregister("hermes")
    try:
        assert P.get("superpowers") is None
    finally:
        registry.register(spec)
    assert P.get("superpowers") is PORT_PROFILE


# ------------------------------------------------------------- 6. the shim ---

def test_adapter_is_a_data_free_shim():
    src = (ROOT / "argus" / "adapters" / "superpowers.py").read_text()
    for table_marker in ("WORKFLOW = {", "SKILL_STEPS = {", "RULES = [",
                         "EVIDENCE_CLASSES = (", "PHASE_ORDER = ("):
        assert table_marker not in src, table_marker
    # re-exports: SAME objects, zero restatement
    assert sp.WORKFLOW is spf.WORKFLOW
    assert sp.SKILL_STEPS is spf.SKILL_STEPS
    assert sp.RULES is spf.RULES
    assert sp.EVIDENCE_CLASSES is spf.EVIDENCE_CLASSES
    assert sp.STAGE_DIRECT_SKILLS is spf.STAGE_DIRECT_SKILLS
    assert sp._MARKER_RE is spf._MARKER_RE
    assert sp.PHASE_ORDER is spf.PHASE_ORDER


def test_profiles_table_read_roster_is_small():
    """§20: shipped reads of the live profile TABLE live at the doors
    (runtimes_registry) and the ONE adaptation point (steps). A fourth
    site would be a second adaptation point — refuse it by pin."""
    readers = []
    for py in (ROOT / "argus").rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        if "PROFILES" in text and py.name != "__init__.py" \
                and "profiles/__init__" not in str(py):
            readers.append(str(py.relative_to(ROOT)))
    assert sorted(readers) == sorted([
        "argus/backend/runtimes_registry.py", "argus/steps.py"]) or \
        set(readers) <= {"argus/backend/runtimes_registry.py",
                         "argus/steps.py"}


def test_gate_face_matches_legacy_seam_membership():
    """For EVERY methodology id in play, the profile-derived gate answers
    exactly what the old static seam answered (superpowers: yes; all
    others: no) — identity_scoped gating preserved (= behavior law)."""
    for mid in ("superpowers",):
        assert steps.evidence_plane_open(mid) == (
            mid in eg.EVIDENCE_METHODOLOGIES)
    for mid in ("fakeflow", "kiro-sdd", "spec-kit", "openspec", None,
                "anything-else"):
        assert steps.evidence_plane_open(mid) == (
            mid in eg.EVIDENCE_METHODOLOGIES)


def test_wire_sdd_face_still_gates_absent_key():
    """The E2E half of the gate switch, through the real app door: an
    unrecognized run carries NO sdd_evidence key; a superpowers run
    carries the byte-comparable face."""
    from fastapi.testclient import TestClient
    from argus.backend.app import create_app
    from argus.backend.storage import Store
    from argus.backend.sse import EventBus
    import tempfile
    db = Path(tempfile.mkdtemp(prefix="argus-m2-gate-")) / "a.db"
    store = Store(db)
    client = TestClient(create_app(store, EventBus()))
    fam = _streams()
    for name in ("famA", "famD"):
        r = client.post("/ingest", json={"events": fam[name], "origin": "live"})
        assert r.status_code == 200, r.text
    run_a = fam["famA"][0]["trace"]["run_id"]
    run_d = fam["famD"][0]["trace"]["run_id"]
    detail_a = client.get(f"/api/v1/runs/{run_a}").json()
    detail_d = client.get(f"/api/v1/runs/{run_d}").json()
    assert "sdd_evidence" in detail_a
    assert "sdd_evidence" not in detail_d
    legacy_a = steps.derive_sdd_evidence(*sweep(fam["famA"]))
    assert detail_a["sdd_evidence"] == json.loads(
        json.dumps(legacy_a))        # the profile-served face == legacy bytes


def test_golden_manifest_is_committed():
    manifest = ROOT / "docs" / "evidence" / "v010-m2" / "GOLDEN.sha256"
    assert manifest.exists(), "run docs/evidence/v010-m2/golden_wire.py " \
        "before/after and commit the byte-equal manifest"
    assert re.fullmatch(r"[0-9a-f]{64}\n", manifest.read_text())
