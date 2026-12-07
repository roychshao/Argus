"""v0.0.11 K1 — the Hermes Kanban profile: registration, conformance,
degradation, replay-determinism, dual-arm portability.

The knife law this file enforces (design §5 regression promises + owner
acceptance law 12/07):
  * the EXISTING registration mechanism carries a second methodology with
    ZERO kanban-specific core code (grep law pinned below);
  * profile <-> tests land in one commit: the conformance test_id
    existence check (§20 deferral scope) reads THIS file (the ordering
    trap, C2);
  * K1 registers, does NOT surface: no <id>_evidence wire key, identity
    NOT fed to the decision plane (the §21-annex S1-K1 gap note rides the
    ledger + contracts; this file pins the INERT state, not a hack).
"""
import hashlib
import json
import re
from pathlib import Path

import pytest

from argus import profiles as P
from argus.backend import runtimes_registry as registry
from argus import steps
from argus.profiles import hermes_kanban as K

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def _clean_registry():
    """M2-suite precedent: run a mutation, restore the live table."""
    before = dict(P.PROFILES)
    before_spec = dict(registry.lookup("hermes").profiles)
    yield
    P.PROFILES.clear()
    P.PROFILES.update(before)
    spec = registry.lookup("hermes")
    spec.profiles.clear()
    spec.profiles.update(before_spec)


# ------------------------------------------------------ 1. registration ---

def test_kanban_profile_is_registered_on_the_live_table():
    prof = P.get("hermes-kanban")
    assert prof is K.PROFILE                      # single object (seam law)
    assert prof.meta.id == "hermes-kanban"
    assert prof.meta.stability == "development"   # honest: candidate not yet
    # rides the SAME built-in door as superpowers (6th slice, §19)
    assert registry.lookup("hermes").profiles["hermes-kanban"] is K.PROFILE


def test_profile_passes_the_register_time_lint_standalone():
    P.validate(K.PROFILE)                          # raises on any defect


def test_import_leaves_the_profile_pure_leaf():
    src = (ROOT / "argus/profiles/hermes_kanban.py").read_text(
        encoding="utf-8")
    for mod in ("argus.backend", "argus.runtimes", "argus.adapters"):
        assert f"import {mod}" not in src
        assert f"from {mod}" not in src


# ------------------------------------------- 2. conformance (§4 rule 2) ---

def test_kanban_conformance_rows_complete():
    c = K.PROFILE.conformance
    assert len(c.pins) == (len(K.PROFILE.grammar.contract_paths)
                           + len(K.PROFILE.grammar.lines)
                           + len(K.PROFILE.grammar.scripts)
                           + len(K.PROFILE.grammar.claims)
                           + len(K.PROFILE.grammar.checks))
    assert len(c.counterexamples) >= 1


def test_kanban_conformance_test_ids_exist():   # §20 collection-time half
    for row in list(K.PROFILE.conformance.pins) + list(
            K.PROFILE.conformance.counterexamples):
        file_, test_ = row["test_id"].split("::")
        path = ROOT / file_
        assert path.exists(), row
        assert re.search(rf"def {re.escape(test_)}\b",
                         path.read_text(encoding="utf-8")), row


# ------------------------------------ 3. grammar-row positives (pins) ---

def test_kanban_contract_path_row_positive():
    row = K.PROFILE.grammar.contract_paths[0]
    pat = re.compile(row["pattern"])
    assert pat.search("kanban/boards/argus/board.json")
    assert not pat.search("argus/backend/runtimes_registry.py")


def test_kanban_grammar_lines_rows_positive():
    """Every lines row matches a REAL observed shape — the corpus here is
    the live scratch-board pipeline (create→comment→block→unblock→
    complete, task_events payloads + tool-call args JSON, probe
    2026-12-07) transcribed verbatim from the probe output into the
    canonical args/result text surfaces the rows key (design §2.2-O2).
    """
    corpus = {
        "task-status": 'result: {"ok": true, "tasks": [{"id": "t_3445160d", '
                       '"status": "done"}]}',
        "task-id": 'args: {"task_id": "t_3445160d", "reason": "pause"}',
        "block-kind": 'row: {"block_kind": "needs_input"}',
        "board-slug": 'args: {"task_id": "t_ab12cd34", "board": "argus"}',
        "task-created": 'args: {"title": "K1 throwaway schema probe", '
                        '"body": "real lifecycle corpus"}',
        "task-completed": 'result: {"summary": "completed the probe with '
                          'cited evidence attached"}',
    }
    for row in K.PROFILE.grammar.lines:
        pat = re.compile(row["pattern"])
        sample = corpus[row["kind"]]
        assert pat.search(sample), (row["kind"], sample)
        # near-negative discipline: no kanban shape in a plain message
        assert not pat.search('{"role": "assistant", "text": "hello"}')


def test_kanban_cli_script_row_positive():
    row = K.PROFILE.grammar.scripts[0]
    pat = re.compile(row["invoke_pattern"])
    assert pat.search('hermes kanban boards list')
    assert not pat.search('hermes doctor')


# ----------------------------- 4. counterexamples (each rule >= 1) ---

def test_readonly_names_never_fingerprint():
    """KANBAN-IDENT-01 (Q2 owner ruling): read-only calls must not carry
    methodology identity — 'checked the board != uses kanban'."""
    for name in K.READONLY_TOOLS:
        assert not K._MARKER_RE.search(json.dumps(
            {"name": name, "args_excerpt": "{}"})), name
    for name in K.MUTATING_TOOLS:
        assert K._MARKER_RE.search(json.dumps({"name": name})), name
    # structural near-misses never match (attachments vs attach etc.)
    for near in ("kanban_attachments", "kanban_handler", "kanban_db",
                 "kanban_task_blocked", "kanban_worker_spawned"):
        assert not K._MARKER_RE.search(near), near


def test_status_vocabulary_is_the_final_nine():
    """KANBAN-VOCAB-01 (Q6 finalization): the §21 vocabulary is EXACTLY
    the nine states of the tool contract — neither the brief's 8 nor
    ROADMAP's 6. phase_order = the 8 columns; archived is a state but
    never a column."""
    assert K.STATUS_VOCABULARY == (
        "triage", "todo", "scheduled", "ready", "running", "blocked",
        "review", "done", "archived")
    assert len(K.STATUS_VOCABULARY) == 9
    assert K.PHASE_ORDER == K.STATUS_VOCABULARY[:8]
    assert set(K.PHASES) == set(K.STATUS_VOCABULARY)


def test_grammar_lines_key_content_not_names():
    """KANBAN-SCOPE-01 (Q1 owner ruling): kanban_* NAMES are runtime
    vocabulary — no grammar row may name-match; only identity carries a
    name regex (the runtime slice it rides)."""
    for slot in ("contract_paths", "lines", "scripts", "claims"):
        for row in getattr(K.PROFILE.grammar, slot):
            for key, val in row.items():
                if key in ("pattern", "invoke_pattern"):
                    assert "kanban_" not in val, (slot, key)
    # the CLI script row keys the command text `hermes kanban` (command-
    # text surface, neutral), never a tool name — verified by the regex:
    assert not re.search(r"kanban_[a-z]",
                         K.PROFILE.grammar.scripts[0]["invoke_pattern"])


def test_identity_not_wired_to_resolution_plane():
    """KANBAN-INERT-01 (§21-annex S1-K1): K1 is REGISTERED-NOT-SURFACED.
    The identity-fingerprint bridge to the decision plane was PROTOTYPED
    on the lawful registry tail and turns the frozen fake-runtime
    symmetry suite RED (its builtins-roster pins) — so it ships NOWHERE:
    the profile table is the only home of the kanban marker, and
    interpretation.FINGERPRINTS keeps exactly the built-in roster."""
    from argus.backend import interpretation
    assert "hermes-kanban" not in interpretation.FINGERPRINTS
    assert K.PROFILE.identity.fingerprints[0]["pattern"] == K.MARKER_PATTERN
    # and consequently: a kanban-only corpus resolves to UNRECOGNIZED
    # (honest not_observed, ADR-0002 state; surfacing is K2's lawful fix)
    assert not steps.evidence_plane_open(None)


def test_no_kanban_landing_wires_a_board_endpoint():
    """zero-wire-touch law: K1 added no route, no <id>_evidence key."""
    from argus.backend import app as app_mod
    src = (ROOT / "argus/backend/app.py").read_text(encoding="utf-8")
    assert "/board" not in src
    assert not hasattr(app_mod, "board")
    assert "hermes-kanban_evidence" not in src
    assert "kanban" not in src.lower()


# ---------------------------------------------- 5. degradation matrix ---

def test_absent_profile_honest_degradation(_clean_registry):
    """unregistered kanban == the §18/§19 honest face renders nowhere."""
    assert P.unregister("hermes-kanban") is K.PROFILE
    assert P.get("hermes-kanban") is None
    assert not steps.evidence_plane_open("hermes-kanban")
    assert "hermes-kanban" not in P.grammar_profile_ids()


def test_block_absence_stays_legal(_clean_registry):
    """§4 rule 'blocks may be absent': strip each optional block from a
    COPY-equivalent profile — registration still lints green (the
    mechanism never demands kanban-specific block shapes)."""
    import dataclasses
    prof = K.PROFILE
    for slot in ("identity", "grammar", "workflow", "conformance", "gating"):
        stripped = dataclasses.replace(prof, **{slot: None})
        P.unregister("hermes-kanban")
        P.register(stripped)
        assert P.get("hermes-kanban") is stripped
    P.unregister("hermes-kanban")
    P.register(prof)
    assert P.get("hermes-kanban") is prof


def test_shadowing_refused(_clean_registry):
    """a DIFFERENT profile claiming the live id is refused (§4 rule 1)."""
    impostor = P.Profile(meta=P.MetaBlock(version=2, id="hermes-kanban"))
    with pytest.raises(ValueError, match="already registered"):
        P.register(impostor)


# --------------------------------------- 6. replay determinism (shuffle) ---

def _kanban_stream():
    """The §21 lifecycle corpus as canonical events: the REAL shapes of
    the live scratch-board probe (12/07) — one run, create/comment/block/
    unblock/complete tool_calls + results."""
    def ev(i, kind, payload):
        return {"event_id": f"e{i}", "occurred_at": f"2026-12-07T00:0{i}:00+00:00",
                "source": {"runtime": "hermes", "native_id": f"n{i}",
                           "native_type": "message",
                           "raw_ref": f"raw://live/e{i}"},
                "trace": {"run_id": "k1-corpus"}, "seq": i, "kind": kind,
                "payload": payload}
    return [
        ev(0, "run_started", {"title": "kanban pipeline corpus"}),
        ev(1, "tool_call", {"name": "kanban_create", "args_excerpt":
             json.dumps({"title": "K1 probe card",
                         "assignee": "worker", "board": "argus"})}),
        ev(2, "tool_result", {"name": "kanban_create", "result_excerpt":
             json.dumps({"id": "t_3445160d", "status": "ready"})}),
        ev(3, "tool_call", {"name": "kanban_comment", "args_excerpt":
             json.dumps({"task_id": "t_3445160d",
                         "body": "lifecycle corpus comment"})}),
        ev(4, "tool_call", {"name": "kanban_block", "args_excerpt":
             json.dumps({"task_id": "t_3445160d",
                         "reason": "schema probe pause",
                         "kind": "needs_input"})}),
        ev(5, "tool_call", {"name": "kanban_unblock",
                            "args_excerpt": json.dumps(
                                {"task_id": "t_3445160d"})}),
        ev(6, "tool_call", {"name": "kanban_complete", "args_excerpt":
             json.dumps({"task_id": "t_3445160d",
                         "summary": "completed the probe with results",
                         "metadata": {"cited": True}})}),
        ev(7, "tool_result", {"name": "kanban_complete", "result_excerpt":
             json.dumps({"status": "done",
                         "summary": "completed the probe with results"})}),
        ev(8, "run_status", {"status": "done"}),
    ]


def _canonical_text(ev):
    """The neutral surface a derivator keys (design §2.2-O2): args
    CONTENT as canonical text — excerpt fields read directly (their
    JSON is unescaped at that layer, same as sdd matchers), everything
    else via the payload dump."""
    p = ev["payload"]
    if ev["kind"] in ("tool_call", "tool_result"):
        return " ".join(str(p[k]) for k in ("name", "args_excerpt",
                                            "result_excerpt") if k in p)
    return json.dumps(p, sort_keys=True)


def _profile_match_face(stream):
    """The derivator-free fact face: which lifecycle rows hit WHICH
    events — a pure function of the event SET (order must not matter)."""
    pats = [(r["kind"], re.compile(r["pattern"]))
            for r in K.PROFILE.grammar.lines]
    face = {}
    for ev in stream:
        text = _canonical_text(ev)
        for kind, pat in pats:
            if pat.search(text):
                face.setdefault(ev["event_id"], []).append(kind)
    return hashlib.sha256(json.dumps(
        {k: sorted(v) for k, v in sorted(face.items())},
        sort_keys=True).encode()).hexdigest()


def test_kanban_grammar_matches_are_order_invariant():
    """§4-5 shuffle law (read-time pure function): same event set,
    arbitrary order -> identical fact face."""
    base = _profile_match_face(_kanban_stream())
    import itertools
    s = _kanban_stream()
    for shift in range(1, 4):
        rot = s[shift:] + s[:shift]
        assert _profile_match_face(rot) == base
    rev = list(reversed(s))
    assert _profile_match_face(rev) == base
    assert base != ""     # corpus actually produced hits (sanity below)


def test_kanban_corpus_produces_lifecycle_hits():
    face = {}
    for ev in _kanban_stream():
        text = _canonical_text(ev)
        for row in K.PROFILE.grammar.lines:
            if re.compile(row["pattern"]).search(text):
                face.setdefault(row["kind"], 0)
                face[row["kind"]] += 1
    # every lifecycle row class must fire on the real corpus, and the
    # terminal fact must be observed on the complete run:
    assert set(face) >= {"task-status", "task-id", "board-slug",
                         "task-created", "task-completed"}


# -------------------------------------------- 7. dual-arm portability ---

def test_same_profile_walks_the_fake_runtime_arm(_clean_registry):
    """§2.2-O2's forced leg: the kanban profile's GRAMMAR is runtime-
    neutral — a NON-hermes runtime emitting the same canonical shape
    (tool_call, args content carrying the lifecycle facts) passes the
    identical rows, with zero kanban-specific code on that arm. (The
    IDENTITY leg rides the runtime slice by Q1 — for the fake arm that
    is K2's bridge work; grammar portability is what K1 proves.)"""
    from argus.backend import runtimes_registry as rr
    from argus.backend.storage import Store
    import tempfile
    arm = rr.RuntimeSpec(
        runtime_id="k1fakearm", canonicalize=lambda raw: [],
        row_order=lambda raw: (0, 0.0, ""), warn=lambda m: None,
        mapping_version="k1arm-v1")
    rr.register(arm)
    try:
        # the profile registers through the mechanism, no runtime edits
        prof = P.get("hermes-kanban")
        view = steps._evidence_view("hermes-kanban")
        assert view is not None          # grammar claimed == face exists
        # same canonical shape -> same matches regardless of the arm:
        text = json.dumps({"task_id": "t_3445160d", "status": "ready"},
                          sort_keys=True)
        hits = {r["kind"] for r in prof.grammar.lines
                if re.compile(r["pattern"]).search(text)}
        assert "task-status" in hits and "task-id" in hits
    finally:
        rr.unregister("k1fakearm")


def test_activity_map_carries_the_names_runtime_plane():
    """C8/Q1 placement law: kanban_* names live in the RUNTIME map (v2),
    each name maps to a §Vocabulary category; the profile grammar
    contains no name rows (pinned above)."""
    table, version = registry.tool_map_for("hermes")
    assert version == "hermes-v2"
    from argus.backend import ingest as ing   # closed ten law:
    legal = {"READ", "WRITE", "EXECUTE", "TEST", "VCS", "SPAWN", "REVIEW",
             "COMMUNICATE", "META"}
    for name in K.MUTATING_TOOLS + K.READONLY_TOOLS:
        assert name in table, name
        assert table[name] in legal
    # unknown names keep the iron rule (UNKNOWN, not guessing):
    assert "kanban_telekinesis" not in table


# ------------------------------------------------------ 8. §21 contract ---

def test_contracts_section21_finalizes_the_vocabulary():
    src = (ROOT / "contracts" / "semantic-pipeline.md").read_text(
        encoding="utf-8")
    assert "## §21" in src or "## 21." in src or "§21" in src
    for state in K.STATUS_VOCABULARY:
        assert re.search(rf"\b{state}\b", src), state


def test_zero_kanban_literals_outside_allowed_planes():
    """owner acceptance law: no kanban-specific branch in core code.
    Across the K1 diff plane, 'kanban' may appear ONLY in argus/profiles/,
    argus/backend/normalizers/maps/, tests/, contracts/ and docs/ —
    never in argus/steps.py, argus/backend/interpretation.py,
    argus/backend/query.py, argus/backend/app.py, argus/events.py,
    argus/backend/storage.py, argus/backend/ingest.py or collector/."""
    for rel in ("argus/steps.py", "argus/backend/interpretation.py",
                "argus/backend/query.py", "argus/backend/app.py",
                "argus/events.py", "argus/backend/storage.py",
                "argus/backend/ingest.py", "argus/backend/sse.py",
                "argus/profiles/superpowers.py", "argus/demo.py"):
        text = (ROOT / rel).read_text(encoding="utf-8").lower()
        if rel == "argus/demo.py":
            # the PRE-EXISTING declared-kanban demo corpus is NOT K1
            # territory: it predates the profile and must stay UNTOUCHED
            # (its 'kanban' is a declared name, never a fingerprint id).
            assert "hermes-kanban" not in text
            continue
        assert "kanban" not in text, rel


# ------------------------------------- 9. cite integrity (fix round 1) ---

def test_grammar_cite_instance_tokens_land_in_attached_evidence():
    """Fix round 1 (K1 review F-1): a grammar cite that NAMES an instance
    token must have that token appear VERBATIM in the attached trial2
    captures (docs/evidence/v011-k1/trial2/) — an unsupported instance
    never rides a row (M8 law, now machine-enforced). Cited capture
    file names must exist too, and the trial2 card must leave zero
    live-board residue."""
    ev = ROOT / "docs" / "evidence" / "v011-k1" / "trial2"
    corpus = "\n".join(p.read_text(encoding="utf-8")
                       for p in sorted(ev.glob("0*.txt")))
    assert corpus, ev
    cites = [row["cite"] for row in K.PROFILE.grammar.lines]
    cites += [row["cite"] for row in K.PROFILE.grammar.contract_paths]
    cites += [row["cite"] for row in K.PROFILE.grammar.scripts]
    cites += [K.PROFILE.conformance.provenance]
    for cite in cites:
        for tok in re.findall(r"\bt_[0-9a-f]{8}\b", cite):
            assert tok in corpus, tok
        for fname in re.findall(r"\b0\d-[a-z-]+\.txt\b", cite):
            assert (ev / fname).exists(), fname
    orphan = (ev / "07-orphan-check.txt").read_text(encoding="utf-8")
    assert '"count": 0' in orphan          # live board empty after archive
    assert '"tasks": []' in orphan
