"""v0.0.11 A6 — Q-P6 期末閘刀 end-gate tests (plan §1-A6 / §3-A6; rev2 §4.3).

Phase-1 END GATE: "自建 Skill 不需修改核心或預先註冊即可觀察" must hold
end-to-end. Families:

①  SDD-FAMILY skill-contract mapping — the six research-§7 candidates
    (subagent-driven-development / executing-plans / verification-before-
    completion / test-driven-development / writing-plans / brainstorming)
    run through the real pipeline with their REAL SKILL.md texts (skill_view
    channel transcripts, docs/evidence/v011-a6/sdd/), fake run events in the
    history-arm raw full-text shape. Honest per-row coverage table in
    SDD_ROWS: which parser class each real file lands in.
②  GENERIC zero-registration fixture — tests/fixtures/skills/
    fake-user-skill/SKILL.md (frontmatter + "## Steps" 兩條 + 步驟2 pytest
    token): no profile, no adapter, no maps row ANYWHERE (static scan pin),
    real normalizer→ingest→storage→RunDetail → ASSERT-1..4.
③  TC-7 shuffled-input replay: byte-identical RunDetail on BOTH surfaces
    (generic fixture + SDD mapping corpus).
④  GATE-DIFF — automated assertion (not prose): subprocess `git diff
    --name-only` over this knife's commit span asserts ZERO intersection
    with argus/profiles/** and argus/adapters/**.

TEST-MODE ENTRY: since knife Z-R STAGE 1 (owner ruling 12/09, two-phase
illumination) the deviations-plane gate 1 (deviations.DEVIATIONS_WIRE)
SHIPS LIT — the flip protocol's one legal movement, executed in knife
Z-R — while the A1 flag (skill_def.SKILL_CONTRACTS_WIRE) still ships
OFF (stage 2 waiting list, LIMIT-4). Legs that need the skill_contracts
face light it IN-PROCESS only (monkeypatch), exactly the A1/A3
precedent; gate 2 (the carrier probe) is untouched and keeps
carrier-less runs absent by construction. The derive layer always
computes regardless (golden 不驚動 How).
"""
import hashlib
import json
import random
import re
import subprocess
from pathlib import Path

import pytest

from argus import deviations, skill_def, skill_parser, windows
from argus.backend.ingest import ingest_events
from argus.backend.query import run_detail
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_SDD = ROOT / "docs" / "evidence" / "v011-a6" / "sdd"
FIXTURE_MD = (ROOT / "tests" / "fixtures" / "skills" /
              "fake-user-skill" / "SKILL.md")

#: the knife's base — the settled A5 merge (plan §3-A6 GATE-DIFF span)
A6_BASE = "dec990b"
#: first Phase-1 A-series design knife; the A-knife development span runs
#: from its PLAN knife (docs-only) onward (authoritative endgate artifact,
#: captured once into docs/evidence/v011-a6/gate_diff_full_phase1.txt)
PHASE1_BASE = "48341bf"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.fixture()
def store(tmp_path):
    return Store(tmp_path / "argus.db")


@pytest.fixture()
def lit(monkeypatch, tmp_path):
    """Flag-ON test-mode seam (in-process ONLY; shipped defaults stay off —
    flipping them is knife Z-R, LIMIT-4). ARGUS_DATA is isolated to an
    empty dir so the [skill] declared channel is genuinely silent unless a
    leg writes a declared.toml."""
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", True)
    monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", True)
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "argus-data"))
    return tmp_path


# ------------------------------------------------------------- event kit
class Run:
    """One canonical run: fixed-length ids, seq-ordered events, raw twins
    in the HISTORY-ARM shape (importer/native twin JSON: role=tool,
    tool_name, content == the full raw text). The canonical tool_result
    excerpt is truncated (400) exactly like the golden native form — the
    contract face must ride the raw hop, never the excerpt."""

    def __init__(self, run_id="run-a6", dataset="live", runtime="hermes"):
        self.events = []
        self.twins = []
        self._seq = 0
        self.run_id = run_id
        self.dataset = dataset
        self.runtime = runtime

    def add(self, kind, payload):
        self._seq += 1
        eid = new_event_id()
        ev = {"event_id": eid,
              "occurred_at": "2026-12-08T00:00:%02d+00:00" % min(self._seq, 59),
              "source": {"runtime": self.runtime, "native_id": f"n{self._seq}",
                         "native_type": "probe",
                         "raw_ref": f"raw://{self.dataset}/{eid}"},
              "trace": {"run_id": self.run_id}, "seq": self._seq,
              "kind": kind, "payload": payload, "metadata": {"origin": "test"}}
        self.events.append(ev)
        return ev

    def skill_load(self, skill_arg, full_text):
        self.add("tool_call", {"name": "skill_view",
                               "args_excerpt": json.dumps({"name": skill_arg})})
        res = self.add("tool_result", {"name": "skill_view", "ok": True,
                                       "text_excerpt": full_text[:400]})
        self.twins.append({"ref": res["source"]["raw_ref"],
                           "raw": {"raw_id": res["source"]["raw_ref"],
                                   "received_at": res["occurred_at"],
                                   "dataset_id": self.dataset,
                                   "runtime": self.runtime,
                                   "native_id": res["source"]["native_id"],
                                   "payload": {"session_id": "s1",
                                               "role": "tool",
                                               "tool_name": "skill_view",
                                               "content": full_text}}})

    def ingest(self, store, order=None, origin="live"):
        events = list(self.events)
        if order is not None:
            events = [events[i] for i in order]
        batch = {"events": events, "origin": origin, "_raw_twins": self.twins}
        code, body = ingest_events(store, batch)
        assert code == 200, body

    def shuffled(self, seed):
        order = list(range(len(self.events)))
        random.Random(seed).shuffle(order)
        return order


# ==================================================== ② GENERIC fixture
GENERIC_TEXT = FIXTURE_MD.read_text(encoding="utf-8")
GENERIC_SHA = sha(GENERIC_TEXT)


def _generic_run():
    r = Run()
    r.add("run_started", {"title": "a6 generic zero-registration run"})
    r.skill_load("fake-user-skill", GENERIC_TEXT)
    # step 1 work: a read call (no verification token) — the contract's
    # step-2 pytest verification is NEVER executed in this run.
    r.add("tool_call", {"name": "read_file",
                        "args_excerpt": json.dumps({"path": "notes.md"})})
    r.add("message", {"role": "assistant", "text": "plan restated."})
    r.add("run_status", {"status": "done"})
    return r


def test_fixture_ships_the_rev2_shape():
    """The fixture IS the rev2 §4.3 shape: ONE file, frontmatter +
    '## Steps' with exactly 2 numbered entries, step 2 carrying the
    pytest token, and zero registration of any kind."""
    assert (FIXTURE_MD.parent.name, *[p.name for p in FIXTURE_MD.parent.iterdir()]) == \
        ("fake-user-skill", "SKILL.md")
    parsed = skill_parser.parse_skill(GENERIC_TEXT)
    assert parsed["name"] == "fake-user-skill"
    assert parsed["steps_status"] == "established"
    assert [s["ordinal"] for s in parsed["declared_steps"]] == [1, 2]
    assert parsed["declared_steps"][0]["verification_mention"] is False
    assert parsed["declared_steps"][1]["verification_mention"] is True
    assert "pytest" in parsed["declared_steps"][1]["text"]


def test_zero_registration_static_scan():
    """GATE-DIFF's static twin, corpus-wide: the skill name appears in NO
    profile, NO adapter, NO check_grammars row, NO maps file — only in
    its own fixture, this test, and the A6 evidence/report files."""
    allowed = re.compile(
        r"^(tests/|docs/evidence/v011-a6|\.superpowers/)")
    banned = re.compile(r"^argus/(profiles|adapters|runtimes)/|"
                        r"^argus/check_grammars\.py$|^collector/maps/")
    hits = []
    for path in ROOT.rglob("*.py"):
        if "/.git/" in str(path) or "node_modules" in str(path):
            continue
        rel = str(path.relative_to(ROOT))
        if banned.match(rel) and "fake-user-skill" in path.read_text(
                encoding="utf-8", errors="replace"):
            hits.append(rel)
    assert hits == []


# --- ASSERT-1..4 -------------------------------------------------------
def test_assert1_skill_contracts_pure_generic(store, lit):
    """ASSERT-1 (rev2 §4.3): skill_contracts[] appears, detected_via=event,
    declared_via=absent — zero profile, zero adapter, zero declaration."""
    _generic_run().ingest(store)
    detail = run_detail(store, "run-a6")
    rows = detail[skill_def.SKILL_CONTRACTS_KEY]
    assert [r["skill_id"] for r in rows] == ["fake-user-skill"]
    row = rows[0]
    assert row["detected_via"] == "event"
    assert row["declared_via"] == "absent"
    assert row["contract_sha256"] == GENERIC_SHA          # raw full text
    # A1 time state on this wire face stays steps_status=not_observed —
    # the contract-aware steps face rides the Z-R flip by frozen design
    # (skill_def module docstring); the generic steps face below (derive
    # plane) is what Q-P6 observes through.
    assert row["steps_status"] == "not_observed"


def test_assert2_steps_two_rows_and_unverified_fires(store, lit):
    """ASSERT-2: steps 2 列 (class-(i) rows from the SKILL.md structure,
    derive plane) + Unverified 發列 — the declared pytest verification has
    no execution record -> sub_state=not_executed, with sources[]."""
    _generic_run().ingest(store)
    detail = run_detail(store, "run-a6")
    rows = detail[skill_def.SKILL_CONTRACTS_KEY]
    parsed = _derive_contract_for(store, "run-a6")
    assert parsed["steps_status"] == "established"
    assert len(parsed["declared_steps"]) == 2
    devs = detail[deviations.DEVIATIONS_KEY]
    kinds = {(d["kind"], d["assertion_row_key"]) for d in devs}
    assert ("Unverified", "test") in kinds
    unv = [d for d in devs if d["kind"] == "Unverified"][0]
    assert unv["sub_state"] in ("not_executed", "no_result")
    assert unv["skill_id"] == "fake-user-skill"
    assert unv["sources"] and len(unv["sources"]) == 1
    src = unv["sources"][0]
    assert src["contract_sha"] == GENERIC_SHA
    assert re.fullmatch(r"[0-9a-f]{64}", src["contract_sha"])
    assert src["window"]["load_ordinal"] == 1
    assert src["window"]["seq_lo"] >= 1
    assert unv["contract_versions"] == [{"sha": GENERIC_SHA,
                                         "load_ordinal": 1}]
    assert unv["strength"] == "confirmed"


def test_assert2_no_absence_row_without_detector(store, lit):
    """The honest M3 arm of the generic case: the two class-(i) rows have
    NO registered grammar row (zero registration!) — condition 2 (DET)
    fails, so NO Missing fires; the rows degrade to not_observed notes.
    'Observable without registration' covers the contract + verification
    faces; step-hit observation needs a detector BY LAW (§4.1-2), never
    by inference."""
    _generic_run().ingest(store)
    detail = run_detail(store, "run-a6")
    devs = detail[deviations.DEVIATIONS_KEY]
    assert all(d["kind"] == "Unverified" for d in devs)
    assert not any(d["kind"] in ("Missing", "Skipped") for d in devs)


def test_assert3_methodology_stays_unrecognized(store, lit):
    """ASSERT-3 (TC-4 姊妹): the three planes never collapse — the skill
    face lights while the identity plane says unrecognized."""
    _generic_run().ingest(store)
    detail = run_detail(store, "run-a6")
    assert detail["methodology"] == "unrecognized"
    assert skill_def.SKILL_CONTRACTS_KEY in detail
    assert deviations.DEVIATIONS_KEY in detail


def _detail_bytes(store, run_id):
    return json.dumps(run_detail(store, run_id), sort_keys=True,
                      ensure_ascii=False).encode("utf-8")


def test_assert4_tc7_generic_shuffled_replay_bytes_equal(tmp_path):
    """ASSERT-4 / TC-7 (generic surface): same events, shuffled ingest
    order => byte-identical RunDetail (both lit keys included)."""
    a = Store(tmp_path / "a.db")
    b = Store(tmp_path / "b.db")
    r = _generic_run()
    r.ingest(a)
    r.ingest(b, order=r.shuffled(seed=6))
    prev = (skill_def.SKILL_CONTRACTS_WIRE, deviations.DEVIATIONS_WIRE)
    skill_def.SKILL_CONTRACTS_WIRE = deviations.DEVIATIONS_WIRE = True
    try:
        assert _detail_bytes(a, "run-a6") == _detail_bytes(b, "run-a6")
    finally:
        skill_def.SKILL_CONTRACTS_WIRE, deviations.DEVIATIONS_WIRE = prev


# --- TC-6 cross-runtime declared leg -------------------------------------
def test_tc6_cross_runtime_declared_only(store, lit, monkeypatch):
    """TC-6 (BASE §F): events from ANOTHER runtime carrying no skill_view
    pair + the [skill] declared section => declared_via=present,
    detected_via=not_observed, methodology unrecognized; NO deviations
    key (no contract carrier this side — iron law 2)."""
    import os
    (Path(os.environ["ARGUS_DATA"])).mkdir(parents=True, exist_ok=True)
    (Path(os.environ["ARGUS_DATA"]) / "declared.toml").write_text(
        '[skill]\n"foreign-ds" = ["fake-user-skill"]\n', encoding="utf-8")
    r = Run(run_id="run-a6", dataset="foreign-ds", runtime="otheragent")
    r.add("run_started", {"title": "cross-runtime run, no load events"})
    r.add("message", {"role": "assistant", "text": "worked without loading"})
    r.add("run_status", {"status": "done"})
    r.ingest(store, origin="historical_import")
    detail = run_detail(store, "run-a6")
    rows = detail[skill_def.SKILL_CONTRACTS_KEY]
    assert rows == [{"skill_id": "fake-user-skill",
                     "declared_via": "present",
                     "detected_via": "not_observed",
                     "steps_status": "not_observed"}]
    assert detail["methodology"] == "unrecognized"
    assert deviations.DEVIATIONS_KEY not in detail    # no carrier, no rows


# ========================================= ① SDD-family six-row mapping
# The REAL SKILL.md texts, fetched through the Hermes skill_view carrier
# (the plugin skills directory is NOT reachable from this sandbox's
# filesystem — provenance is the carrier, same FACT channel as research
# §5.2; the sdd/ evidence files hold the transcripts verbatim minus the
# carrier's bundle-context preamble). Parser verdicts below are what the
# shipped A2/Z-C classifier ACTUALLY returns for the real files — honest
# coverage, no class invented to make a table pretty.
SDD_ROWS = {
    # slug: (evidence file, expected frontmatter name, expected
    #        steps_status class verdict)
    "subagent-driven-development": ("subagent-driven-development.SKILL.md",
                                    "subagent-driven-development", None),
    "executing-plans": ("executing-plans.SKILL.md", "executing-plans", None),
    "verification-before-completion":
        ("verification-before-completion.SKILL.md",
         "verification-before-completion", None),
    "test-driven-development": ("test-driven-development.SKILL.md",
                                "test-driven-development", None),
    "writing-plans": ("writing-plans.SKILL.md", "writing-plans", None),
    "brainstorming": ("brainstorming.SKILL.md", "brainstorming",
                      "not_established"),
}


def _sdd_text(slug):
    fname, _name, _status = SDD_ROWS[slug]
    return (EVIDENCE_SDD / fname).read_text(encoding="utf-8")


def _sdd_run(slug):
    r = Run(run_id="run-a6")
    r.add("run_started", {"title": f"a6 sdd mapping {slug}"})
    r.skill_load(f"superpowers:{slug}", _sdd_text(slug))
    r.add("message", {"role": "assistant", "text": "executed the process."})
    r.add("run_status", {"status": "done"})
    return r


@pytest.mark.parametrize("slug", sorted(SDD_ROWS))
def test_sdd_row_pipeline_contract_face(store, lit, slug):
    """One binding leg per research-§7 candidate (plan §3-A6): the real
    contract is parsed and surfaced with zero registration; steps_status
    lands in the classifier's honest class for this file; no class-(i)
    claim -> NO absence-type deviation row is ever emitted (no contract
    claim, no absence proposition — REV5 §5-6 / §1 產物面)."""
    _fname, expect_name, expect_status = SDD_ROWS[slug]
    text = _sdd_text(slug)
    parsed = skill_parser.parse_skill(text)
    assert parsed["name"] == expect_name
    assert parsed["steps_status"] == expect_status
    _sdd_run(slug).ingest(store)
    detail = run_detail(store, "run-a6")
    rows = detail[skill_def.SKILL_CONTRACTS_KEY]
    assert [r["skill_id"] for r in rows] == [slug]
    assert rows[0]["contract_sha256"] == sha(text)
    # the identity plane rides the frozen fingerprint rail INDEPENDENTLY:
    # these qualified loads carry real superpowers marker bytes, so the
    # methodology column says superpowers — the skill face lights the
    # SAME way whether the rail fires or not (三態不坍潰, BASE §C.4).
    assert detail["methodology"] == "superpowers"


@pytest.mark.parametrize("slug", sorted(SDD_ROWS))
def test_sdd_row_no_class_i_no_absence(store, lit, slug):
    _sdd_run(slug).ingest(store)
    detail = run_detail(store, "run-a6")
    if SDD_ROWS[slug][2] != "established":
        # every one of the six real files lands OUTSIDE class-(i)
        # (zero or (ii) verdicts — see the coverage table in
        # docs/evidence/v011-a6/endgate.txt): deviations must be absent
        # entirely (iron law 2: no claim -> the key itself does not ship
        # an empty row family).
        parsed = skill_parser.parse_skill(_sdd_text(slug))
        assert not parsed["declared_steps"]
        assert deviations.DEVIATIONS_KEY not in detail


def test_sdd_brainstorming_candidate_registered(store, lit):
    """The (ii) face of the table: brainstorming's ONE numbered list under
    '## First: What Do You Actually Know?' registers as a candidate (4
    items, honest uncertain) and NEVER enters an absent judgment."""
    parsed = skill_parser.parse_skill(_sdd_text("brainstorming"))
    assert parsed["steps_status"] == "not_established"
    assert len(parsed["candidates"]) == 1
    cand = parsed["candidates"][0]
    assert cand["item_n"] == 4 and cand["class"] == "(ii)"
    assert re.fullmatch(r"[0-9a-f]{64}", cand["sha256"])


# --- the deviation-face mechanism leg (class-(i) + skipped step) --------
def test_sdd_family_deviation_face_when_contract_step_skipped():
    """'deviation rows where contract step skipped' — honest form: none of
    the six REAL files is class-(i) by the shipped classifier (their
    steps ride H3 headings), so the family's contract rows enter this face
    THROUGH THE SKILL_STEPS transcription DATA (the 43-row table read as
    plain data — zero registry query, zero touch): a two-entry class-(i)
    contract built from REAL SDD-family step titles, step 1 observed,
    step 2 skipped on a DONE terminal run -> Missing fires with sources[]
    (RuleObserver = the documented test-mode observer, the CR-4 corpus
    form)."""
    from argus.profiles.superpowers import SKILL_STEPS   # read as DATA
    rows = SKILL_STEPS["subagent-driven-development"]
    titles = [rows[0]["title"], rows[1]["title"]]
    entries = [titles[0], titles[1] + " then run `pytest` on the result."]
    body = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(entries))
    text = f"---\nname: sdd-contract-projection\n---\n\n## Steps\n\n{body}\n"
    c = Corpus()
    c.load("sdd-contract-projection", text)
    c.hit()          # the step-1 carry: a task-brief script call
    c.status("done")
    obs = deviations.RuleObserver(
        rules={skill_parser._row_key(entries[0]):
               lambda ev: "task-brief" in json.dumps(ev.get("payload", {})),
               skill_parser._row_key(entries[1]): None})
    out = c.derive(obs)
    kinds = {(d["kind"], d["assertion_row_key"]) for d in out["deviations"]}
    key0 = skill_parser._row_key(entries[0])
    key1 = skill_parser._row_key(entries[1])
    assert ("Missing", key1) in kinds
    assert not any(k == "Missing" and rk == key0
                   for k, rk in kinds)                 # step 1 was observed
    miss = [d for d in out["deviations"] if d["kind"] == "Missing"][0]
    assert miss["sources"][0]["contract_sha"] == sha(text)
    assert miss["strength"] == "confirmed"
    # the Unverified companion (step 2's declared pytest, never executed):
    unv = deviations.unverified_rows(
        [(("test", None, "S2"))], c.windows(), "sdd-contract-projection")
    assert [(r["kind"], r["sub_state"], r["sources"][0]["contract_sha"])
            for r in unv] == [("Unverified", "not_executed", sha(text))]


class Corpus:
    """In-memory derivation corpus (the A3 kit's shape, kept local so the
    end-gate file stays self-contained)."""

    def __init__(self):
        self.events = []
        self.texts = {}
        self.rows = []
        self._seq = 0

    def add(self, kind, payload):
        self._seq += 1
        eid = f"x{self._seq:03d}"
        self.events.append({"event_id": eid, "seq": self._seq,
                            "kind": kind, "payload": payload,
                            "trace": {"run_id": "run-a6"},
                            "source": {"raw_ref": f"raw://live/{eid}"},
                            "occurred_at": "2026-12-08T00:00:00+00:00"})
        return eid

    def hit(self, kind="tool_call"):
        # the step-1 carry event: a task-brief script call
        return self.add(kind, {"name": "bash",
                               "command": "bash scripts/task-brief PLAN_FILE 1"})

    def load(self, skill, text):
        call = self.add("tool_call", {"name": "skill_view",
                                      "args_excerpt": json.dumps({"name": skill})})
        res = self.add("tool_result", {"name": "skill_view", "ok": True,
                                       "text_excerpt": text[:400]})
        self.texts[res] = json.dumps({"session_id": "s1", "role": "tool",
                                      "tool_name": "skill_view",
                                      "content": text})
        self.rows.append({"skill_id": skill, "contract_sha256": sha(text),
                          "_seq": self._seq - 1,
                          "_provenance": {"call_event_id": call,
                                          "result_event_id": res,
                                          "raw_ref": f"raw://live/{res}"}})

    def status(self, st):
        self.add("run_status", {"status": st})

    def windows(self):
        return windows.build_windows(self.rows, self.texts)

    def derive(self, observer, order=None):
        evs = list(self.events)
        if order is not None:
            evs = [evs[i] for i in order]
        return deviations.derive_deviation_rows(evs, self.windows(),
                                               self.texts, observer=observer)


# --- TC-7 on the mapping corpus surface ---------------------------------
@pytest.mark.parametrize("slug", sorted(SDD_ROWS))
def test_tc7_sdd_shuffled_replay_bytes_equal(tmp_path, slug):
    a, b = Store(tmp_path / "a.db"), Store(tmp_path / "b.db")
    r = _sdd_run(slug)
    r.ingest(a)
    r.ingest(b, order=r.shuffled(seed=11))
    prev = (skill_def.SKILL_CONTRACTS_WIRE, deviations.DEVIATIONS_WIRE)
    skill_def.SKILL_CONTRACTS_WIRE = deviations.DEVIATIONS_WIRE = True
    try:
        assert _detail_bytes(a, "run-a6") == _detail_bytes(b, "run-a6")
    finally:
        skill_def.SKILL_CONTRACTS_WIRE, deviations.DEVIATIONS_WIRE = prev


def test_tc7_derive_plane_corpus_shuffle_invariant():
    """TC-7 also on the deviation derive plane (the A3 kit's law, re-run
    end-gate style over the class-(i) mapping corpus)."""
    text = FIXTURE_MD.read_text(encoding="utf-8")
    c = Corpus()
    c.load("fake-user-skill", text)
    c.status("done")
    obs = deviations.RuleObserver(rules={})
    base = c.derive(obs)
    for seed in range(3):
        out = c.derive(obs, order=_shuffle(range(len(c.events)), seed))
        assert (json.dumps(base, sort_keys=True, default=str) ==
                json.dumps(out, sort_keys=True, default=str))


def _shuffle(rng, seed):
    order = list(rng)
    random.Random(seed).shuffle(order)
    return order


# --- helper: derive-plane contract for a stored run ---------------------
def detail_events(store):
    return store.canonical_by_run("run-a6")


def _sweep(store):
    texts = {}
    for ev in store.canonical_by_run("run-a6"):
        raw = store.get_raw(ev["event_id"])
        if raw is not None:
            texts[ev["event_id"]] = json.dumps(raw["payload"] if isinstance(raw, dict) and "payload" in raw else raw)
    return texts


def _derive_contract_for(store, run_id):
    evs = store.canonical_by_run(run_id)
    texts = {}
    for ev in evs:
        raw = store.get_raw(ev["event_id"])
        if raw is not None:
            texts[ev["event_id"]] = json.dumps(raw["payload"] if isinstance(raw, dict) and "payload" in raw else raw)
    rows = skill_def.load_rows(evs, texts)
    wins = windows.build_windows(rows, texts)
    assert len(wins) == 1
    return windows.contract_of(wins[0], texts, windows.contract_cache())


# ============================================================ GATE-DIFF
def _git(args):
    return subprocess.run(["git", "-C", str(ROOT)] + args,
                          capture_output=True, text=True)


def test_gate_diff_profiles_adapters_zero_touch():
    """GATE-DIFF (plan §1-A6 / §3-A6, owner 硬性: 自動化斷言 not prose):
    over this knife's commit span (base = the settled A5 merge),
    `git diff --name-only` has ZERO intersection with argus/profiles/**
    and argus/adapters/**. HONEST SCOPE NOTE: this leg's span is THIS
    knife's commits (plus any later review commits on the branch); the
    authoritative full-Phase-1 capture lives once in
    docs/evidence/v011-a6/gate_diff_full_phase1.txt (also asserted below)."""
    probe = _git(["rev-parse", "--git-dir"])
    if probe.returncode != 0:
        pytest.fail("GATE-DIFF is an automated assertion — a git checkout "
                    "is REQUIRED; refusing to prose-claim it (this is "
                    "exactly the failure mode the leg exists for)")
    res = _git(["diff", "--name-only", f"{A6_BASE}...HEAD"])
    assert res.returncode == 0, res.stderr
    touched = [p for p in res.stdout.splitlines() if p]
    offenders = [p for p in touched
                 if p.startswith("argus/profiles/")
                 or p.startswith("argus/adapters/")]
    assert offenders == [], (
        "A6 end-gate touched registration/adapter files — the zero-"
        "registration claim would be a design failure; escalate honestly: "
        + ", ".join(offenders))


def test_gate_diff_full_phase1_capture_is_on_disk_and_clean():
    """The endgate endgate.txt cites the FULL Phase-1 A-knife span, so
    the same zero-touch assertion is verified live over that span too,
    and the committed capture file must exist with its PASS verdict."""
    res = _git(["diff", "--name-only", f"{PHASE1_BASE}...HEAD"])
    if res.returncode != 0:
        pytest.skip("base objects not present in this clone")
    touched = [p for p in res.stdout.splitlines() if p]
    offenders = [p for p in touched
                 if p.startswith("argus/profiles/")
                 or p.startswith("argus/adapters/")]
    assert offenders == []
    capture = ROOT / "docs" / "evidence" / "v011-a6" / "gate_diff_full_phase1.txt"
    assert capture.is_file()
    text = capture.read_text(encoding="utf-8")
    assert "VERDICT: PASS" in text
    # the capture's roster is not stale against a moved branch tip:
    assert "argus/profiles/" not in text and "argus/adapters/" not in text
