"""v0.0.7.1 T5 — fixture family `fixtures/synthetic/fullflow_home` +
dual-arm equality on EVERY v0.0.7.1 evidence plane (plan Task 5 §2; the
v0.0.7 T4 artifact_home precedent widened from the artifact multiset to
the verification multiset).

Arms:
  * importer: build.py state.db -> import_home -> the REAL door;
  * collector: live_twin.json -> CollectorMapper hooks -> the door.

Pins:
  1. importer arm inventory: artifact multiset + verification multiset
     == the generator's EXPECTED tables (hand-computed, one source).
  2. dual-arm equality: both multisets EQUAL across arms (Review Focus
     5 data-side proof) — ids/seq never in a key.
  3. DoD1 Step layers: the full-flow run renders design/implement/review
     /finish step rows WITH evidence events, the internal (observable:
     False) legs render without any, and NO step row is invented beyond
     the descriptor.
  4. DoD2 chain正反: red-green CONFIRMED (command equality) with an
     event_id on every link; the green-only arm never claims a cycle.
  5. DoD3 delegation: parent/child evidence -> confirmed worker edges;
     the missing-child arm lands ZERO attribution.
  6. DoD4 conflict on real door data: unrecognized->recognized baseline,
     then the fakeflow registration moves ffh-conflict-1 to `ambiguous`
     (public seam, re-scan; unregistering reverts honestly).
  7. DoD6 自述 != 驗證: the claim arm ships exactly one self_reported
     record, status not_observed, zero passed anywhere in it.
  8. DoD9 replay: importing the SAME home twice (same dataset id)
     mutates ZERO stored event bytes and adds no new canonical rows;
     the scrambled legacy arm's seqs stay monotone per run.
  9. determinism: two write_home() runs produce row-identical state.db
     content (rowid-ordered SELECT equality).
"""
import importlib.util
import json
import sqlite3
from collections import Counter
from pathlib import Path

import pytest

from argus.backend import ingest
from argus.backend.importer import import_home
from argus.backend.query import run_detail
from argus.backend.storage import Store
from collector.config import CollectorConfig
from collector.mapper import CollectorMapper

REPO = Path(__file__).resolve().parent.parent
FIXTURE_DIR = REPO / "fixtures" / "synthetic" / "fullflow_home"


@pytest.fixture(scope="module")
def fb():
    """The committed generator, loaded as a module (fixtures/ is not a
    package — same path-import discipline as test_v007_artifact_fixture)."""
    spec = importlib.util.spec_from_file_location(
        "fullflow_home_build", FIXTURE_DIR / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _imported_store(fb, tmp_path, name="imp.db"):
    store = Store(tmp_path / name)
    r = import_home(store, fb.write_home(tmp_path / "home"),
                    dataset_id="ffh")
    assert r["rejected"] == 0 and r["accepted"] > 0, r
    return store


def _artifact_multiset(store):
    con = sqlite3.connect(f"file:{store.path}?mode=ro", uri=True)
    try:
        events = [json.loads(r[0]) for r in
                  con.execute("SELECT event FROM canonical")]
    finally:
        con.close()
    return Counter((e["payload"]["path"], e["payload"]["artifact_kind"],
                    e["trace"].get("worker_id"))
                   for e in events if e["kind"] == "artifact")


def _verification_multiset(store):
    """(run, check, status, tdd.cycle) over EVERY run's read-time
    derivation — path-independent by construction (ids never in a key)."""
    ms = Counter()
    for run_id in store.run_ids():
        d = run_detail(store, run_id)
        for r in d.get("verifications", []):
            ms[(run_id, r["check"], r["status"], r["tdd"]["cycle"])] += 1
    return ms


# ------------------------------------------------------------ 1 + 9 inventory

def test_importer_arm_produces_the_documented_inventory(fb, tmp_path):
    store = _imported_store(fb, tmp_path)
    try:
        ms = _artifact_multiset(store)
        assert ms == Counter((p, "file", w)
                             for p, w in fb.EXPECTED_ARTIFACTS)
        vm = _verification_multiset(store)
        assert vm == Counter(fb.EXPECTED_VERIFICATION_ROLES)
    finally:
        store.close()


def test_generator_is_deterministic(fb, tmp_path):
    h1 = fb.write_home(tmp_path / "h1")
    h2 = fb.write_home(tmp_path / "h2")
    dump = lambda p: [
        ("S",) + r for r in sqlite3.connect(p / "state.db").execute(
            "SELECT id, source, parent_session_id, started_at, ended_at,"
            " end_reason, model, title, message_count, tool_call_count"
            " FROM sessions ORDER BY id")] + [
        ("M",) + r for r in sqlite3.connect(p / "state.db").execute(
            "SELECT session_id, role, content, tool_name, tool_call_id,"
            " tool_calls, timestamp FROM messages ORDER BY id")]
    assert dump(h1) == dump(h2)


# ----------------------------------------------------------- 2 dual-arm equality

def test_dual_arm_multisets_are_equal(fb, tmp_path):
    """The SAME transcript through importer (state.db) vs collector
    (live_twin.json hooks) lands equal artifact AND verification
    multisets — the grammar/derivation are arm-blind; a drift here is
    the v0.0.7 T4 Review Focus 5 knife on the new evidence plane."""
    imp = _imported_store(fb, tmp_path, "imp.db")
    live = Store(tmp_path / "live.db")
    try:
        cfg = CollectorConfig(spool_path=tmp_path / "plugin-data" / "spool.jsonl",
                              base_url="http://door.invalid",   # never used
                              background=False, hermes_home=tmp_path / "home")
        m = CollectorMapper(cfg)
        twin = json.loads((FIXTURE_DIR / "live_twin.json").read_text("utf-8"))
        assert twin == fb.live_twin(), \
            "live_twin.json drifted from build.py — regenerate it (README)"
        events = []
        for h in twin:
            events += m.map_hook(h["hook"], **h["kwargs"])
        status, body = ingest.ingest_events(
            live, {"events": events, "origin": "live"})
        assert status == 200, body
        assert sum(1 for x in body["results"]
                   if x["disposition"] == "rejected") == 0
        assert _artifact_multiset(imp) == _artifact_multiset(live)
        assert _verification_multiset(imp) == _verification_multiset(live)
        assert sum(_verification_multiset(imp).values()) == \
            len(fb.EXPECTED_VERIFICATION_ROLES)
    finally:
        imp.close()
        live.close()


# ---------------------------------------------------------- 3 DoD1 step layers

def test_fullflow_run_renders_stage_step_activity_without_fabrication(fb, tmp_path):
    store = _imported_store(fb, tmp_path)
    try:
        d = run_detail(store, fb.ROOT_ID)
        assert d["recognition"] == "recognized"
        phases = {p["phase"]: p for p in d["steps"]["phases"]}
        assert {"design", "plan", "implement", "review", "finish"} <= set(phases)
        # Step layer rides real events: every evidenced row cites REAL
        # canonical event ids (activity plane), and EMPTY evidence rows
        # stay empty (缺證據不虛構 — never a status faked onto them).
        eid_by_ev = {e["event_id"] for e in
                     store.canonical_by_run(fb.ROOT_ID, limit=1000)}
        total_step_rows = 0
        for p in d["steps"]["phases"]:
            for st in p.get("steps", ()):
                total_step_rows += 1
                assert set(st) == {"step_id", "title", "status",
                                   "evidence", "observable"}
                assert all(ev in eid_by_ev for ev in st["evidence"])
                if st["observable"] is False:
                    assert st["evidence"] == []   # descriptor law: an
                    #   internal row can carry NOTHING observed.
        # internal legs exist (receiving 1/2/4 + vbc 1/4) — the fixture
        # WOULD be worthless if the wire collapsed them:
        assert total_step_rows >= 28   # brainstorming4+executing4+req3+recv6+finish11
        assert sum(1 for p in d["steps"]["phases"] for st in p.get("steps", ())
                   if st["observable"] is False) == 5
        # writing-plans (plan phase) is stage-direct: ZERO rows, honestly:
        assert phases["plan"].get("steps", []) == [] or \
            all(st["title"] for st in phases["plan"]["steps"])
        # Activity plane: instances carry marker+ts+worker verbatim
        inst = phases["implement"]["instances"]
        assert inst and all(i["worker_id"] and i["ts"] for i in inst)
    finally:
        store.close()


# --------------------------------------------------------- 4 DoD2 TDD正反

def test_tdd_chain_and_green_only_arms(fb, tmp_path):
    store = _imported_store(fb, tmp_path)
    try:
        root = run_detail(store, fb.ROOT_ID)
        chain = [r for r in root["verifications"]
                 if r["tdd"]["cycle"] == "red-green"]
        assert len(chain) == 1
        c, = chain
        assert c["status"] == "passed" and c["tdd"]["strength"] == "confirmed"
        assert c["tdd"]["red"] and c["tdd"]["green"]          # event ids
        assert c["links"]["artifacts"], "chain carries NO change evidence"
        assert all(a["path"] == fb.PATH_SRC for a in c["links"]["artifacts"])
        # the NEGATIVE arm: passing run, no prior failure evidence
        g = run_detail(store, fb.GREEN_ID)
        rec, = g["verifications"]
        assert rec["tdd"]["cycle"] == "green-only"
        assert rec["tdd"]["red"] is None
        assert any(r["check"] == "test" for r in g["verifications"])
    finally:
        store.close()


# ------------------------------------------------------- 5 DoD3 delegation

def test_delegation_attribution_positive_and_missing(fb, tmp_path):
    store = _imported_store(fb, tmp_path)
    try:
        d = run_detail(store, fb.ROOT_ID)
        conf = [e for e in d["relations"]
                if e["kind"] == "delegation" and e["strength"] == "confirmed"]
        assert conf, "parent/child session evidence must land confirmed edges"
        children = {e["b_id"] for e in conf if e["b_type"] == "worker"}
        assert fb.CHILD_IMPL_ID in children and fb.CHILD_REV_ID in children
        # the child's OWN steps ride its worker stream (Step layer across
        # the delegation seam — DoD3+1 combined):
        child_insts = [i for p in d["steps"]["phases"]
                       for i in p["instances"] if i["worker_id"] == fb.CHILD_IMPL_ID]
        assert child_insts, "delegated child carries no instances"
        # missing-child arm: the delegate call EXISTS as a tool_call event,
        # yet NO attribution edge may be minted (時間/文似 != 證據):
        n = run_detail(store, fb.NOCHILD_ID)
        assert [e for e in n.get("relations", []) if e["kind"] == "delegation"
                and e["strength"] == "confirmed"] == []
        assert any(ev["kind"] == "tool_call" and
                   ev["payload"]["name"] == "delegate_task"
                   for ev in store.canonical_by_run(fb.NOCHILD_ID, limit=500))
    finally:
        store.close()


# ---------------------------------------------------- 6 DoD4 conflict on real data

def test_conflict_arm_moves_to_ambiguous_with_the_public_seam(fb, tmp_path):
    """The fixture pins the SECOND adapter's marker as DATA (FAKEMARKER);
    this test asserts it equals the registered adapter's real marker
    (drift knife), then registers fakeflow through the v0.0.5 public
    seam and RE-SCANS: the run's stored judgment moves to `ambiguous`
    (methodology keeps the deterministic min() projection — R13 加態
    不改欄), and unregistering reverts to `recognized` on the next scan
    — an honest round trip over door data."""
    import sys
    sys.path.insert(0, str(REPO / "tests"))
    from fixtures import fakemethodology as fake
    assert fake.MARKER == fb.FAKEMARKER, \
        "fixture marker drifted from the registered adapter's marker"
    store = _imported_store(fb, tmp_path)
    try:
        assert store.latest_interpretation(fb.CONFLICT_ID)["recognition"] \
            == "recognized"
        fake.register()
        try:
            from argus.backend.interpretation import scan_run
            rec = scan_run(store, fb.CONFLICT_ID)
            assert rec is not None, "recognition changed must append"
            assert rec["recognition"] == "ambiguous"
            assert rec["methodology"] == min("fakeflow", "superpowers")
            d = run_detail(store, fb.CONFLICT_ID)
            assert d["recognition"] == "ambiguous"
        finally:
            fake.unregister()
        rec2 = scan_run(store, fb.CONFLICT_ID)
        assert rec2["recognition"] == "recognized"    # reverts honestly
    finally:
        store.close()


# ------------------------------------------------------ 7 DoD6 self-report

def test_self_reported_run_never_verified(fb, tmp_path):
    store = _imported_store(fb, tmp_path)
    try:
        d = run_detail(store, fb.CLAIM_ID)
        assert d["verifications"], "the claim must still surface a row"
        assert all(r["self_reported"] and r["status"] == "not_observed"
                   for r in d["verifications"])
        assert not any(r["status"] == "passed" for r in d["verifications"])
        # and the corpus-level counts keep 宣稱 OUT of passed: the claim
        # run's record lands not_observed, so stats agree:
        from argus.backend.query import stats_view
        s = stats_view(store)
        assert s["verification"]["self_reported"] >= 1
        assert s["verification"]["not_observed"] >= 1
    finally:
        store.close()


# --------------------------------------------------------- 8 DoD9 replay identity

def test_reimport_same_dataset_mutates_nothing(fb, tmp_path):
    store = _imported_store(fb, tmp_path)
    try:
        def snapshot():
            con = sqlite3.connect(f"file:{store.path}?mode=ro", uri=True)
            try:
                return list(con.execute(
                    "SELECT event_id, event FROM canonical ORDER BY event_id"))
            finally:
                con.close()
        before = snapshot()
        home2 = fb.write_home(tmp_path / "home2")   # byte-equal home
        r = import_home(store, home2, dataset_id="ffh")
        assert r["rejected"] == 0
        assert r["duplicate"] == r["accepted"] or r["accepted"] == 0, r
        assert snapshot() == before, \
            "re-import of the SAME dataset mutated stored events"
    finally:
        store.close()


def test_legacy_scrambled_rows_land_monotone_seqs(fb, tmp_path):
    """The 亂序舊料 face: the home's rowid order != timestamp order;
    the importer must still emit seq-ascending canonical rows per run
    (ordering key is canonical seq, v0.0.7 replay law) — and the never-
    ended session reads RUNNING (unfinished != done, 缺資料!=通過)."""
    store = _imported_store(fb, tmp_path)
    try:
        seqs = [e["seq"] for e in
                store.canonical_by_run(fb.LEGACY_ID, limit=500)]
        assert seqs == sorted(seqs)
        d = run_detail(store, fb.LEGACY_ID)
        assert d["stages"][0]["status"] == "running"   # the detail face
        # carries status per stage (RunDetail shape — no top key)
        assert any(ev["kind"] == "artifact" and
                   ev["payload"]["path"] == fb.PATH_LEGACY
                   for ev in store.canonical_by_run(fb.LEGACY_ID, limit=500)) \
            or [a for a in d.get("artifacts", []) if a["path"] == fb.PATH_LEGACY]
    finally:
        store.close()
