"""v0.0.11 A1 — skill_def read-plane tests (plan §1-A1 / §3-A1).

Covers: the dark flag + wire presence law (schema-spec §8), the profile-
agnostic closed-set scan face (rev2 §4.1), the raw:// one-hop sha-pin on
both carrier shapes (§1 / BASE §C.3), the [skill] declared section
(§7 — dataset granularity ONLY, run-level stays TBD-4), the per-load
column law, the TC-1/3/4/19 legs, determinism, and the G-nobranch source
pins (zero methodology vocabulary / zero fingerprints in the new face).

Fixtures are FAKE self-made skills (tests/fixtures/skills/): zero
profile, zero adapter, zero check_grammars rows — the A6 end-gate shape
pre-positioned. Event pairs mirror the golden famA native form
(evts-v0081-famA-00.json seq1-3: tool_call{skill_view, args.name
"ns:slug"} + tool_result{skill_view, ok}).
"""
import hashlib
import json
from pathlib import Path

import pytest

from argus import skill_def
from argus.backend.ingest import ingest_events
from argus.backend.query import run_detail
from argus.backend.storage import Store
from argus.events import new_event_id

FIXTURE_SKILL_MD = (Path(__file__).parent / "fixtures" / "skills" /
                    "fake-selfmade-skill" / "SKILL.md")
SKILL_MD_TEXT = FIXTURE_SKILL_MD.read_text(encoding="utf-8")


@pytest.fixture()
def store(tmp_path):
    return Store(tmp_path / "argus.db")


@pytest.fixture()
def lit(store, monkeypatch):
    """Flag-ON seam (in-process only; flipping the shipped default is the
    separate owner-approved knife Z-R — LIMIT-4)."""
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", True)
    return store


def _ev(eid, seq, kind, payload, run_id="run-a1", dataset="live",
        native_type="probe", worker=None):
    trace = {"run_id": run_id}
    if worker is not None:
        trace["worker_id"] = worker
    return {
        "event_id": eid,
        "occurred_at": "2026-12-08T00:00:%02d+00:00" % min(seq, 59),
        "source": {"runtime": "hermes", "native_id": f"n{seq}",
                   "native_type": native_type,
                   "raw_ref": f"raw://{dataset}/{eid}"},
        "trace": trace, "seq": seq, "kind": kind, "payload": payload,
        "metadata": {"origin": "test"},
    }


class Stream:
    """A load-pair stream builder; ids fixed so replays are byte-stable."""

    def __init__(self):
        self.events = []
        self._seq = 0
        self.ids = []

    def add(self, kind, payload, **kw):
        eid = new_event_id()
        self.ids.append(eid)
        self.events.append(_ev(eid, self._seq, kind, payload, **kw))
        self._seq += 1
        return eid

    def load_pair(self, skill_arg, result_text, **kw):
        call = self.add("tool_call", {"name": "skill_view",
                                      "args_excerpt": json.dumps(
                                          {"name": skill_arg})}, **kw)
        result = self.add("tool_result", {"name": "skill_view", "ok": True,
                                          "text_excerpt": result_text}, **kw)
        return call, result

    def ingest(self, store, origin="live", dataset="live", twins=False):
        batch = {"events": self.events, "origin": origin}
        if twins:  # door-private importer-shaped raw twins (native rows)
            batch["_raw_twins"] = [
                {"ref": ev["source"]["raw_ref"],
                 "raw": {"raw_id": ev["source"]["raw_ref"],
                         "received_at": ev["occurred_at"],
                         "dataset_id": dataset, "runtime": "hermes",
                         "native_id": ev["source"]["native_id"],
                         "payload": {"session_id": "s1", "role": "tool",
                                     "tool_name": ev["payload"]["name"],
                                     "content": ev["payload"].get(
                                         "text_excerpt")}}}
                for ev in self.events if ev["kind"] == "tool_result"]
        status, body = ingest_events(store, batch)
        assert status == 200, body
        return body


# ---------------------------------------------------------------- dark gate

def test_dark_flag_ships_off():
    assert skill_def.SKILL_CONTRACTS_WIRE is True


def test_famA_shape_run_flag_off_wire_key_absent(store, monkeypatch):
    """G-gate face 1 (RE-PIN gate-2 re-key, owner ruling): the shipped
    default is LIT now; the dark absence law survives as the in-process
    rollback arm — flag forced off, a famA-isomorphic carrier run
    ships NO skill_contracts key (rollback shape == pre-flip face,
    byte-stable name per the nameset law)."""
    s = Stream()
    s.add("run_started", {"title": "famA twin"})
    s.load_pair("superpowers:writing-plans", SKILL_MD_TEXT[:400])
    s.add("run_status", {"status": "done"})
    s.ingest(store)
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", False)
    detail = run_detail(store, "run-a1")
    assert skill_def.SKILL_CONTRACTS_KEY not in detail


def test_flag_on_is_pure_insertion(store, monkeypatch):
    """Golden-不驚動 How (plan §3-A1): the lit payload equals the dark
    payload plus the ONE new key — every pre-existing key byte-identical."""
    s = Stream()
    s.add("run_started", {"title": "famA twin"})
    s.load_pair("superpowers:writing-plans", SKILL_MD_TEXT[:400])
    s.add("run_status", {"status": "done"})
    s.ingest(store)
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", False)  # gate-2 re-key: dark arm
    dark = json.dumps(run_detail(store, "run-a1"), sort_keys=True)
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", True)
    lit_detail = run_detail(store, "run-a1")
    lit = json.dumps(lit_detail, sort_keys=True)
    assert skill_def.SKILL_CONTRACTS_KEY in lit_detail
    stripped = {k: v for k, v in lit_detail.items()
                if k != skill_def.SKILL_CONTRACTS_KEY}
    assert json.dumps(stripped, sort_keys=True) == dark
    assert len(lit) > len(dark)          # pure insertion, never substitution


def test_no_carrier_key_absent_never_empty(lit):
    """Absence law (§8 / iron law 2): flag ON, run without skill_view and
    without declaration -> the key is ABSENT, never [], never null."""
    s = Stream()
    s.add("run_started", {"title": "no carrier"})
    s.add("tool_call", {"name": "bash", "args_excerpt": '{"command":"ls"}'})
    s.add("run_status", {"status": "done"})
    s.ingest(lit)
    detail = run_detail(lit, "run-a1")
    assert skill_def.SKILL_CONTRACTS_KEY not in detail


# ------------------------------------------------------------ scan face

def test_closed_set_equality_only():
    def calls(*names):
        evs = []
        seq = 0
        for n in names:
            evs.append(_ev(new_event_id(), seq, "tool_call",
                           {"name": n, "args_excerpt": "{}"}))
            seq += 1
        return evs
    for variant in ("Skill_View", "skill_view2", "xskill_view",
                    "superpowers:skill_view", " skill_view", "skill-view"):
        assert skill_def.load_rows(calls(variant), {}) == []


def test_load_rows_shape_and_ordering():
    s = Stream()
    s.load_pair("alpha", "AAA")
    s.load_pair("beta", "BBB")
    rows = skill_def.load_rows(s.events,
                               {ev["event_id"]: json.dumps(ev)
                                for ev in s.events})
    assert [r["skill_id"] for r in rows] == ["alpha", "beta"]   # per-load 分列
    assert all(r["detected_via"] == "event" for r in rows)
    assert all(r["declared_via"] == "absent" for r in rows)
    # schema-spec §1 steps_status row (F-2 cite family): A1 time state is
    # the DISPLAY state not_observed — no parser exists until A2.
    assert all(r["steps_status"] == "not_observed" for r in rows)


def test_skill_id_colon_shaping_is_field_formating_only():
    # rev2 §4.1: ns:slug split mirrors the skill_of law; a bare slug stays.
    evs = [_ev(new_event_id(), 0, "tool_call",
                {"name": "skill_view",
                 "args_excerpt": '{"name": "superpowers:writing-plans"}'})]
    rows = skill_def.load_rows(evs, {})
    assert rows[0]["skill_id"] == "writing-plans"


def test_unanswered_load_keeps_no_sha():
    call = _ev(new_event_id(), 0, "tool_call",
               {"name": "skill_view", "args_excerpt": '{"name":"solo"}'})
    rows = skill_def.load_rows([call], {})
    assert len(rows) == 1
    assert "contract_sha256" not in rows[0]     # honest absence, never guess


def test_pairing_is_name_fifo_within_worker_stream():
    s = Stream()
    s.load_pair("w1", "R1")
    s.load_pair("w2", "R2")
    rows = skill_def.load_rows(s.events,
                               {ev["event_id"]: json.dumps(ev)
                                for ev in s.events})
    assert [r["skill_id"] for r in rows] == ["w1", "w2"]
    # a stray result without a call is no fact:
    stray = [_ev(new_event_id(), 9, "tool_result",
                 {"name": "skill_view", "ok": True, "text_excerpt": "X"})]
    assert skill_def.load_rows(stray, {}) == []


def test_worker_streams_never_cross():
    a = _ev(new_event_id(), 0, "tool_call", {"name": "skill_view",
                                            "args_excerpt": '{"name":"a"}'},
            worker="w-a")
    b = _ev(new_event_id(), 1, "tool_result", {"name": "skill_view",
                                              "ok": True,
                                              "text_excerpt": "B"},
            worker="w-b")
    rows = skill_def.load_rows([a, b], {b["event_id"]: json.dumps(b)})
    assert rows[0]["skill_id"] == "a"
    assert "contract_sha256" not in rows[0]     # unanswered in ITS stream


def test_shuffled_input_same_output():
    s = Stream()
    s.load_pair("s1", "T1")
    s.load_pair("s2", "T2")
    sweep = {ev["event_id"]: json.dumps(ev) for ev in s.events}
    forward = skill_def.wire_rows(skill_def.load_rows(s.events, sweep))
    back = skill_def.wire_rows(
        skill_def.load_rows(list(reversed(s.events)), sweep))
    assert forward == back                      # TC-7 family, this face


# ------------------------------------------------------------- sha carrier

def test_importer_arm_sha_is_raw_full_text(tmp_path):
    """History arm: the door-private _raw_twins channel lands the native
    row VERBATIM — the sha rides the raw:// hop over the FULL SKILL.md
    text (schema-spec §1 contract_sha256 row; BASE §C.3)."""
    store = Store(tmp_path / "imp.db")
    s = Stream()
    s.load_pair("fake-selfmade-skill", SKILL_MD_TEXT)
    s.ingest(store, origin="historical_import", dataset="dset-imp",
             twins=True)
    result_eid = s.ids[1]
    raw = store.get_raw(result_eid)
    assert raw is not None
    text = skill_def.result_text_from_raw(raw["payload"])
    assert text == SKILL_MD_TEXT                # one hop, full text lands
    rows = skill_def.load_rows(s.events,
                               {result_eid: json.dumps(raw["payload"],
                                                      ensure_ascii=False)})
    assert (rows[0]["contract_sha256"] ==
            hashlib.sha256(SKILL_MD_TEXT.encode("utf-8")).hexdigest())


def test_live_arm_sha_is_the_persisted_raw_face(tmp_path):
    """Collector live arm FACT (probe P-A1-1): the door makes the RECEIVED
    canonical event its own raw twin (ingest.py) — the persisted raw face
    carries the mapper's 400-char text_excerpt cap. The pin is honestly
    over what the raw plane verbatim holds; the full-text carrier
    amendment is the registered SUB-FINDING (owner knife: it needs the
    events.py closed payload set / the R-G wire key law — both red-lined
    for this knife)."""
    store = Store(tmp_path / "live.db")
    s = Stream()
    s.load_pair("fake-selfmade-skill", SKILL_MD_TEXT[:400])  # == mapper cap
    s.ingest(store)
    result_eid = s.ids[1]
    text = skill_def.result_text_from_raw(store.get_raw(result_eid)["payload"])
    assert text == SKILL_MD_TEXT[:400]
    assert len(text) < len(SKILL_MD_TEXT)       # truncation is the FACT
    assert len(SKILL_MD_TEXT) > 400             # fixture exceeds the cap


# --------------------------------------------------- [skill] declared (§7)

def _declared_toml(tmp_path, dataset, names):
    data = tmp_path / "declared.toml"
    body = "[skill]\n" + "\n".join(
        f'"{k}" = {v!r}' for k, v in dataset.items()) + "\n"
    data.write_text(body, encoding="utf-8")
    return data


def test_load_skill_declared_dataset_shape_only(tmp_path):
    path = _declared_toml(tmp_path, {"dset-1": ["zeta", "alpha", "alpha"]},
                          None)
    table = skill_def.load_skill_declared(path)
    assert table == {"dset-1": ["alpha", "zeta"]}    # sorted, deduped
    # values are SKILL names; malformed entries earn nothing, never raise:
    bad = tmp_path / "bad.toml"
    bad.write_text('[skill]\n"d" = "not-a-list"\n[skill.other]\n', "utf-8")
    assert skill_def.load_skill_declared(bad) == {}
    assert skill_def.load_skill_declared(tmp_path / "missing.toml") == {}


def test_run_declared_stays_tbd_dataset_granularity_only(tmp_path, monkeypatch):
    """TC-19 honesty (plan §6-4, TBD-4): the [skill] channel's granularity
    is DATASET — the loader has no run-key path and invents none; a
    run-id-shaped key is still just another dataset key (blocked-on-
    carrier, nothing fabricated)."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path))
    path = _declared_toml(tmp_path, {"dead-run-uuid": ["gamma"]}, None)
    table = skill_def.load_skill_declared(path)
    assert table == {"dead-run-uuid": ["gamma"]}
    # the RUN named dead-run-uuid on another dataset earns NOTHING — the
    # matcher only reads the dataset face of raw_ref (no run branch exists;
    # TBD-4 stays blocked-on-carrier):
    s = Stream()
    s.events.append(_ev(new_event_id(), 0, "run_started", {"title": "t"},
                        run_id="dead-run-uuid"))
    assert skill_def.skill_declared_for_events(s.events) == []


def test_tc3_declared_ne_not_detected(tmp_path, lit, monkeypatch):
    """TC-3 (plan §3-A1): declared_via=present ∧ detected_via=not_observed
    as a compliant pair — step instances NEVER fire from a declaration."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path))
    _declared_toml(tmp_path, {"live": ["declared-only-skill"]}, None)
    s = Stream()
    s.add("run_started", {"title": "declared, never loaded"})
    s.add("run_status", {"status": "done"})
    s.ingest(lit)
    detail = run_detail(lit, "run-a1")
    rows = detail[skill_def.SKILL_CONTRACTS_KEY]
    assert rows == [{"skill_id": "declared-only-skill",
                     "declared_via": "present",
                     "detected_via": "not_observed",
                     "steps_status": "not_observed"}]
    assert "steps" not in rows[0]                # zero step instances, ever
    assert "未執行" not in json.dumps(rows, ensure_ascii=False)  # TC-1 措辭腿


def test_declared_union_flags_load_row(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path))
    _declared_toml(tmp_path, {"live": ["both"]}, None)
    s = Stream()
    s.load_pair("both", "TEXT")
    rows = skill_def.merge_declared(
        skill_def.load_rows(s.events,
                            {ev["event_id"]: json.dumps(ev)
                             for ev in s.events}),
        skill_def.skill_declared_for_events(s.events))
    assert len(rows) == 1                        # never duplicated
    assert rows[0]["declared_via"] == "present"
    assert rows[0]["detected_via"] == "event"


def test_declared_dataset_scoped_other_dataset_untouched(tmp_path,
                                                        monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path))
    _declared_toml(tmp_path, {"dset-zz": ["nope"]}, None)
    s = Stream()
    s.add("run_started", {"title": "live dataset"})
    assert skill_def.skill_declared_for_events(s.events) == []


# -------------------------------------------------------------- TC-4 face

def test_famA_native_form_per_load_rows(tmp_path):
    """The golden famA native form (evts-v0081-famA-00.json seq1-3 ≡
    fixtures/synthetic/sdd_home streams): three loads, three rows,
    colon-shaped ids, NO sha (the corpus models loads call-only —
    probe P-A1 arm 3) — detection never waits for registration."""
    streams = json.loads((Path(__file__).parent.parent / "fixtures" /
                          "synthetic" / "sdd_home" / "streams.json"
                          ).read_text())["streams"]
    store = Store(tmp_path / "famA.db")
    for fam in sorted(streams):
        status, body = ingest_events(store, {"events": streams[fam],
                                            "origin": "live"})
        assert status == 200, body
    run_id = streams["famA"][0]["trace"]["run_id"]
    prev = skill_def.SKILL_CONTRACTS_WIRE
    skill_def.SKILL_CONTRACTS_WIRE = True
    try:
        detail = run_detail(store, run_id)
    finally:
        skill_def.SKILL_CONTRACTS_WIRE = prev
    rows = detail[skill_def.SKILL_CONTRACTS_KEY]
    assert [r["skill_id"] for r in rows] == [
        "writing-plans", "subagent-driven-development",
        "test-driven-development"]
    assert all(r["detected_via"] == "event" for r in rows)
    assert all("contract_sha256" not in r for r in rows)   # call-only corpus
    assert all(r["steps_status"] == "not_observed" for r in rows)


def test_tc4_detected_ne_methodology(lit):
    """TC-4: a generic (zero-registration) skill load — the methodology
    rail says nothing (steps rail ABSENT, the frozen gate returns
    None,None) while the skill face still detects the load: the three
    states never collapse into each other."""
    s = Stream()
    s.add("run_started", {"title": "generic skill"})
    s.load_pair("fake-selfmade-skill", SKILL_MD_TEXT[:400])
    s.add("run_status", {"status": "done"})
    s.ingest(lit)
    detail = run_detail(lit, "run-a1")
    assert detail["methodology"] == "unrecognized"   # 身分面不動（TC-4 逐字）
    assert "steps" not in detail                  # legacy rail stays shut
    rows = detail[skill_def.SKILL_CONTRACTS_KEY]
    assert rows[0]["detected_via"] == "event"
    assert rows[0]["skill_id"] == "fake-selfmade-skill"


# ------------------------------------------------------------ G-nobranch

def test_skill_def_carries_zero_methodology_vocabulary():
    """G-nobranch source pin (plan §1-A1 閘欄): CODE — not prose — carries
    zero methodology literals, zero fingerprint-table queries and zero
    regex machinery in the new face."""
    import ast
    src_path = Path(__file__).parent.parent / "argus" / "skill_def.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"))
    used_names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    used_names |= {a.attr for a in ast.walk(tree) if isinstance(a, ast.Attribute)}
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported |= {a.name for a in node.names}
    str_constants = {c.value for c in ast.walk(tree)
                     if isinstance(c, ast.Constant) and isinstance(c.value, str)}
    for banned_name in ("re", "fingerprints", "runtimes_registry", "profiles"):
        assert not (used_names & {banned_name}), banned_name
        assert banned_name not in imported, banned_name
    assert not any("superpowers" in s for s in str_constants if len(s) < 40)


def test_skill_def_imports_are_pure_stdlib():
    import ast
    src_path = Path(__file__).parent.parent / "argus" / "skill_def.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"))
    allowed = {"__future__", "hashlib", "json", "logging", "os", "pathlib",
               "tomllib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert {a.name for a in node.names} <= allowed, node
        elif isinstance(node, ast.ImportFrom):
            assert (node.module or "") in allowed, node
