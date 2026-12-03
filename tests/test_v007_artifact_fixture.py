"""v0.0.7 T4 — fixture family `fixtures/synthetic/artifact_home` +
dual-arm multiset equality on its data (plan Task 4 Step 1; Review
Focus 5's data-side proof; ledger F-T2-R1's fixture-level binding).

The fixture generator + its live-arm twin stream ARE the deliverable
(read fixtures/synthetic/artifact_home/README.md for the inventory);
this module is the proof:

  * importer arm: state.db -> import_home -> the REAL door;
  * collector arm: live_twin.json -> CollectorMapper hooks -> the door;
  * the artifact MULTISET (path x artifact_kind x worker_id) of the two
    stores is EQUAL (design §3.2 — ids/seq are path-dependent,
    deliberately not compared);
  * wire shape via run_detail: write ok/fail/no-result verdicts,
    patch rework series, the F-T2-R1 double-truncated row pairing by
    ordinal (differing ok values make a swap red), the delegated
    worker's file traced to ITS worker under the implement stage, and
    the two documented negatives (execute_code redirect, read_file)
    producing NOTHING.

Determinism guard: two builds of the same home are row-identical.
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
FIXTURE_DIR = REPO / "fixtures" / "synthetic" / "artifact_home"


@pytest.fixture(scope="module")
def fb():
    """The committed generator, loaded as a module (fixtures/ is not a
    package — path-import like tests load build.py shapes elsewhere)."""
    spec = importlib.util.spec_from_file_location(
        "artifact_home_build", FIXTURE_DIR / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _store_artifact_multiset(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        events = [json.loads(r[0]) for r in
                  con.execute("SELECT event FROM canonical")]
    finally:
        con.close()
    return Counter((e["payload"]["path"], e["payload"]["artifact_kind"],
                    e["trace"].get("worker_id"))
                   for e in events if e["kind"] == "artifact"), events


def test_importer_arm_produces_the_documented_inventory(fb, tmp_path, ):
    store = Store(tmp_path / "imp.db")
    try:
        r = import_home(store, fb.write_home(tmp_path / "home"),
                        dataset_id="dt4fix")
        assert r["rejected"] == 0 and r["accepted"] > 0
        ms, _ = _store_artifact_multiset(store.path)
        assert ms == Counter((p, "file", w) for p, w in fb.EXPECTED_ARTIFACTS)
        # the two documented negatives produced NOTHING (不抽不猜):
        assert not [k for k in ms if "redirect_bait" in k[0]]
    finally:
        store.close()


def test_dual_arm_multisets_are_equal_on_the_fixture(fb, tmp_path):
    """REVIEW FOCUS 5 data-side: the SAME transcript through
    importer (state.db) vs collector (live_twin.json hooks) lands equal
    artifact multisets — grammar shared, no path-dependent field inside
    the key."""
    imp_store = Store(tmp_path / "imp.db")
    live_store = Store(tmp_path / "live.db")
    try:
        r = import_home(imp_store, fb.write_home(tmp_path / "home"),
                        dataset_id="dt4imp")
        assert r["rejected"] == 0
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
            live_store, {"events": events, "origin": "live"})
        assert status == 200
        assert sum(1 for x in body["results"]
                   if x["disposition"] == "rejected") == 0
        imp_ms, _ = _store_artifact_multiset(imp_store.path)
        live_ms, _ = _store_artifact_multiset(live_store.path)
        assert imp_ms == live_ms
        assert sum(imp_ms.values()) == 8        # 6 paths, rework triple
    finally:
        imp_store.close()
        live_store.close()


def test_wire_shape_answers_the_acceptance_question(fb, tmp_path):
    """run_detail over the IMPORTED fixture (the e2e seed face): every
    grammar clause surfaces with its honest verdict + stage + worker."""
    store = Store(tmp_path / "wire.db")
    try:
        import_home(store, fb.write_home(tmp_path / "home"),
                    dataset_id="dt4wire")
        detail = run_detail(store, fb.ROOT_ID)
        assert detail["methodology"] == "superpowers"
        assert detail["recognition"] == "recognized"
        assert "steps" in detail                # stage source is live
        byp = {e["path"]: e for e in detail["artifacts"]}
        assert set(byp) == {p for p, _ in fb.EXPECTED_ARTIFACTS}
        # write success + patch rework on ONE path -> occurrence series
        alpha = byp[fb.PATH_ALPHA]["occurrences"]
        assert [o["ok"] for o in alpha] == [True, True, False]
        assert [o["call_name"] for o in alpha] == ["write_file", "patch",
                                                   "patch"]
        assert {o["stage"] for o in alpha} == {"plan"}
        # write failure surfaces as False, never hidden
        assert byp[fb.PATH_BETA]["occurrences"][0]["ok"] is False
        # no result row -> null == 未觀察到 (Review Focus 4)
        assert byp[fb.PATH_GAMMA]["occurrences"][0]["ok"] is None
        # F-T2-R1 BINDING (fixture level): ONE row, TWO >200-char calls,
        # paths only in the FULL args tail — the row-ordinal pairing must
        # land first->ok=True, second->ok=False (a swap turns red).
        assert byp[fb.PATH_FIRST_LONG]["occurrences"][0]["ok"] is True
        assert byp[fb.PATH_SECOND_LONG]["occurrences"][0]["ok"] is False
        assert byp[fb.PATH_FIRST_LONG]["occurrences"][0]["call_name"] == "write_file"
        # the delegated worker's file: worker == CHILD, stage attributed
        kid = byp[fb.PATH_CHILD]["occurrences"][0]
        assert kid["worker_id"] == fb.CHILD_ID and kid["ok"] is True
        assert kid["stage"] == "implement"
        # negatives never fan out into ARTIFACT entries (the redirect
        # command itself legitimately rides the tool_call args_excerpt —
        # the claim under test is that it produced no artifact)
        assert fb.PATH_REDIRECT_BAIT not in {e["path"] for e in detail["artifacts"]}
        assert all(fb.PATH_REDIRECT_BAIT not in o.get("path", "")
                   for e in detail["artifacts"] for o in e["occurrences"])
    finally:
        store.close()


def test_home_build_is_deterministic(fb, tmp_path):
    def dump(home):
        con = sqlite3.connect(home / "state.db")
        try:
            return (list(con.execute("SELECT id, source, parent_session_id,"
                                     " started_at, ended_at, end_reason,"
                                     " model, title FROM sessions")),
                    list(con.execute("SELECT session_id, role, content,"
                                     " tool_name, tool_call_id, tool_calls,"
                                     " timestamp FROM messages ORDER BY id")))
        finally:
            con.close()
    a = dump(fb.write_home(tmp_path / "h1"))
    b = dump(fb.write_home(tmp_path / "h2"))
    assert a == b


def test_truncated_pair_args_really_exceed_the_excerpt_cap(fb):
    """The F-T2-R1 shape only binds if the excerpt CAN'T see the path —
    pin the >200 property on the generator itself (both arms read the
    same dicts/rows)."""
    for path in (fb.PATH_FIRST_LONG, fb.PATH_SECOND_LONG):
        s = json.dumps(fb._truncated_args(path, True), ensure_ascii=False)
        assert len(s) > 200
        assert path not in s[:200]
        assert path in s[200:]
