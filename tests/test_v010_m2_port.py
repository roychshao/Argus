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
import json  # noqa: E401
from collections import Counter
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
def store(tmp_path):
    from argus.backend.storage import Store
    st = Store(tmp_path / "m2.db")
    yield st
    st.close()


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
    # M8: cite passthrough — the profile checks face is now the FULL
    # global row (including its citation), so the pre-M8 asymmetry
    # (profile-only constant cite, stripped here) is gone: strict
    # equality proves zero private vocabulary AND zero private
    # provenance in the profile.
    assert [dict(r) for r in g.checks] == \
        [dict(r) for r in cg.CHECK_SUMMARY_GRAMMARS]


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
    # M2 review MINOR: the old probe passed lines=() — a tuple already, so
    # deleting the door's freeze() stayed GREEN (vacuous pin). Rows carry
    # MUTABLE inner dicts: only the door's freeze actually makes them
    # read-only, so removing freeze now goes RED.
    prof = P.Profile(
        meta=P.MetaBlock(version=1, id="m2-slice"),
        grammar=P.GrammarBlock(version=1,
                               contract_paths=({"pattern": "^m2-slice/",
                                                "cite": "suite probe"},),
                               lines=()))
    registry.register(_spec(profiles={"m2-slice": prof}))
    try:
        stored = P.get("m2-slice")
        assert type(stored.grammar.lines).__name__ == "tuple"
        with pytest.raises(AttributeError):
            stored.grammar.lines.append({})
        with pytest.raises(TypeError):      # proves the DOOR froze it
            stored.grammar.contract_paths[0]["pattern"] = "evil"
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
    others: no) — identity_scoped gating preserved (= behavior law).

    v0.0.10 M7 re-homed note: EVIDENCE_METHODOLOGIES is now the SAME
    derivation as the gate (a live view over the profile table), so this
    cross-check pins against the PRE-M7 static content VERBATIM — the
    behavior law the golden proves; reading the constant here would be
    self-referential and is therefore retired from this pin (DEBT.md
    pool 1)."""
    LEGACY_STATIC_SEAM = {"superpowers"}   # frozenset content, pre-M7
    for mid in ("superpowers",):
        assert steps.evidence_plane_open(mid) == (
            mid in LEGACY_STATIC_SEAM)
    for mid in ("fakeflow", "kiro-sdd", "spec-kit", "openspec", None,
                "anything-else"):
        assert steps.evidence_plane_open(mid) == (
            mid in LEGACY_STATIC_SEAM)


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


# ------------------------------------------- 7. OWNER LAW 12/07 — the
# ------------------------------------------- profile is RUNTIME-NEUTRAL --
# "Profile 不能依賴於 runtime — 同一個 profile 不能只有 hermes 能跑通."
# Every matcher-bearing field of the profile keys on runtime-neutral
# canonical surfaces: marker TEXT, file paths, ledger-line shapes,
# COMMAND text, assistant prose. Per-runtime tool names (write_file,
# skill_view, tool_calls row shapes) live EXCLUSIVELY where they already
# lived — the runtime slice + the read-path vocabulary mapping (v0.0.6
# law; WRITE_CHANNELS rows in the grammar module) — never in a profile
# row. The cite/provenance STRING fields are legal history and are not
# matchers (spec §3: profiles carry no judgment).

_RUNTIME_TOKENS = (r"\bskill_view\b|\bdelegate_task\b|\bexecute_code\b"
                   r"|\bwrite_file\b|\bterminal\b|args_excerpt"
                   r"|tool_calls|worker_id|session_id|state\.db|\bhermes\b")


def _matcher_fields():
    """(label, value) for EVERY field the derivation can match with."""
    p = PORT_PROFILE
    out = []
    for i, r in enumerate(p.identity.fingerprints):
        out += [(f"identity.fingerprints[{i}].{k}", str(v))
                for k, v in r.items() if k != "cite"]
    for slot in ("contract_paths", "lines", "scripts", "claims", "checks"):
        for i, r in enumerate(getattr(p.grammar, slot)):
            out += [(f"grammar.{slot}[{i}].{k}", str(v))
                    for k, v in r.items()
                    if k != "cite"]
    for skill, steps in p.workflow.skill_steps.items():
        for st in steps:
            out.append((f"workflow.skill_steps[{skill}].evidence",
                        " ".join(st["evidence"])))
    out.append(("workflow.phase_order", " ".join(p.workflow.phase_order)))
    out.append(("workflow.evidence_classes",
                " ".join(p.workflow.evidence_classes)))
    return out


def test_portability_audit_zero_runtime_tokens_in_matcher_fields():
    hits = [(label, v) for label, v in _matcher_fields()
            if re.search(_RUNTIME_TOKENS, v, re.IGNORECASE)]
    assert not hits, (
        "owner law 12/07 violated — runtime-bound matcher field:", hits)


def test_portability_identity_marker_is_runtime_arm_agnostic(store):
    """A CLAUDE-CODE-shaped event (foreign runtime id, its own arg
    surface) carrying the same marker TEXT hits the SAME identity —
    the profile's fingerprints key on text, not on any Hermes tool
    name. (Identity-plane law unchanged: fingerprint/declared only.)"""
    from argus.backend import ingest, interpretation
    eid = events_new_id()
    ev = {"event_id": eid, "occurred_at": "2026-12-07T00:00:00+00:00",
          "source": {"runtime": "claudecode", "native_id": "cc-1",
                     "native_type": "tool_use",
                     "raw_ref": f"raw://live/{eid}"},
          "trace": {"run_id": "cc-portable-1"}, "seq": 0,
          "kind": "tool_call",
          "payload": {"name": "LoadSkill",
                      "args_excerpt": '{"skill": "superpowers:brainstorming"}'}}
    status, body = ingest.ingest_events(store, {"events": [ev],
                                               "origin": "live"})
    assert status == 200, body
    interpretation.scan_run(store, "cc-portable-1", {})   # idempotent door
    rec = store.latest_interpretation("cc-portable-1")
    assert rec is not None
    assert rec["methodology"] == "superpowers"
    assert any(e["type"] == "fingerprint" and
               e["value"] == "superpowers:brainstorming"
               for e in rec["evidence"])


def _sdd_multiset(store):
    """(task_n, status, lines, script_runs) over every run's read-time
    sdd face — path-independent by construction (no event ids, no raw
    refs, no timestamps in a key; the fullflow dual-arm precedent)."""
    from argus.backend.query import run_detail
    ms = Counter()
    for run_id in store.run_ids():
        for rec in run_detail(store, run_id).get("sdd_evidence", []):
            ms[(rec["task_n"], rec["status"],
                tuple(sorted((l["kind"], l["text"], l["strength"],
                              l["path"] or "") for l in rec["lines"])),
                tuple(sorted((g["script"], str(g["green"]))
                             for g in rec["script_runs"])))] += 1
    return ms


def test_portability_dual_arm_identical_profile_observations(tmp_path):
    """THE portability golden (owner law 12/07): the same superpowers
    corpus lands through BOTH doors — the live /ingest shape (payload
    twins) and the importer shape (state.db rows) — and the PROFILE-
    served observations are IDENTICAL multisets. The profile rows are
    arm-blind because they match canonical surfaces only."""
    from argus.backend import ingest
    from argus.backend.importer import import_home
    from argus.backend.storage import Store
    from conftest import (assistant, call, make_real_format_home,
                          user)   # shared REAL-format builder

    ledger = "Task 1: complete (commits aa11bb2..cc33dd4, review clean)."
    path = ".superpowers/sdd/p2p/progress.md"
    args = {"path": path, "content": ledger}

    # ---------------- live arm: canonical events, payload raw twins
    live = Store(tmp_path / "p2p-live.db")
    def ev(seq, kind, payload, eid):
        return {"event_id": eid,
                "occurred_at": f"2026-12-07T00:00:{seq:02d}+00:00",
                "source": {"runtime": "xrun", "native_id": f"L{seq}",
                           "native_type": "message",
                           "raw_ref": f"raw://live/{eid}"},
                "trace": {"run_id": "p2p-live"}, "seq": seq,
                "kind": kind, "payload": payload}
    live_events = [
        ev(0, "run_started", {"title": "p2p live"},
           "01a229f1-2800-700b-8000-000000000001"),
        ev(1, "tool_call",
           {"name": "LoadSkill",
            "args_excerpt": '{"skill": "superpowers:brainstorming"}'},
           "01a229f1-2800-700b-8000-000000000002"),
        ev(2, "tool_call", {"name": "write", "args_excerpt":
            json.dumps(args)}, "01a229f1-2800-700b-8000-000000000003"),
        ev(3, "tool_call", {"name": "run_command", "args_excerpt":
            json.dumps({"command": "bash scripts/task-brief 2"})},
           "01a229f1-2800-700b-8000-000000000004"),
        ev(4, "message", {"role": "assistant",
                          "text": "Task 2 done, I believe"},
           "01a229f1-2800-700b-8000-000000000005"),
        ev(5, "run_status", {"status": "done"},
           "01a229f1-2800-700b-8000-000000000006"),
    ]
    status, body = ingest.ingest_events(live, {"events": live_events,
                                              "origin": "live"})
    assert status == 200, body
    assert sum(1 for x in body["results"]
               if x["disposition"] == "rejected") == 0

    # ---------------- importer arm: same LOGICAL stream, real-format
    # ---------------- home (sqlite rows as raw twins, different shapes)
    home = make_real_format_home(tmp_path / "p2p-home", sessions=[
        {"id": "p2p-sess", "started_at": 1764460800.0,
         "ended_at": 1764460860.0, "end_reason": "cli_close",
         "title": "p2p import",
         "messages": [
             user("kick off", ts=1764460801.0),
             assistant(None, ts=1764460810.0,
                       calls=[call("LoadSkill",
                                   arguments={"skill":
                                            "superpowers:brainstorming"},
                                   result=None, id="c-1"),
                              call("write", arguments=args, result=None,
                                   id="c-2"),
                              call("run_command",
                                   arguments={"command":
                                            "bash scripts/task-brief 2"},
                                   result=None, id="c-3")]),
             assistant("Task 2 done, I believe", ts=1764460820.0),
         ]}])
    imp = Store(tmp_path / "p2p-imp.db")
    r = import_home(imp, home, dataset_id="p2p")
    assert r["rejected"] == 0 and r["accepted"] > 0, r

    ms_live, ms_imp = _sdd_multiset(live), _sdd_multiset(imp)
    assert sum(ms_live.values()) > 0, "corpus produced no sdd records"
    assert ms_live == ms_imp, (
        "owner law 12/07 — profile observations are arm-dependent:\n"
        f"live-only: {ms_live - ms_imp}\nimport-only: {ms_imp - ms_live}")
    live.close(); imp.close()


def events_new_id():
    from argus import events as _ev
    return _ev.new_event_id()


def test_portability_runtime_coupling_lives_in_the_slice():
    """The complement of the neutrality law: the RUNTIME-VOCABULARY
    face (WRITE_CHANNELS tool rows) is module data reached through the
    read path, NOT a profile row — the profile grammar has no channels
    slot at all (§19 roster); a hermes-shaped tool name can therefore
    never gate a foreign-runtime observation."""
    assert not any(
        re.search(r"\bwrite_file\b|\bpatch\b", str(r.get(k, "")))
        for slot in ("contract_paths", "lines", "scripts", "claims",
                     "checks")
        for r in getattr(PORT_PROFILE.grammar, slot)
        for k in r if k != "cite")
    import dataclasses
    assert "channels" not in {f.name for f in
                              dataclasses.fields(PORT_PROFILE.grammar)}
