"""v0.0.4 T4 — demo generator + `demo:` prefix grammar pin.

Locks (brief Task 4 Step 1/2 + review carries):
- the seed CLI/library imports through the REAL DOOR (import_home ->
  ingest_events): zero rejections, every canonical event's source.raw_ref
  names a raw row that exists, carries a demo-prefixed dataset and a
  non-empty verbatim payload -> provenance unfolds to the generated files
  (Review Focus 5; the mutation knife (i) 'demo writes store._con
  directly' goes RED on the raw_ref-universe assertion AND on the
  disposition counters);
- seed CONSISTENCY: two stores seeded with the same (seed, count) produce
  equal /stats values (rng-driven deterministic 30-day spread);
- the corpus covers all four by_status buckets (R-T3-1 footnote; the
  honesty law sum(by_status)==runs is asserted) and all three methodology
  buckets (superpowers / declared:<name> / unrecognized), plus the
  duration denominator honesty: count < runs because the running and the
  transcript-pruned runs have no terminal end (never estimated);
- re-import under the SAME dataset ids lands all-duplicate with the stats
  unchanged (ruling R1 replay path through the demo generator);
- F2 GRAMMAR PIN (carry, binding): the synthetic probe is ^demo: anchored,
  never a substring — TRAP corpus 'my-demo-2026' and 'xdemo:2' stay
  UNLISTED, 'demo:seed1' is listed; the prefix constant itself is pinned.
- NO AUTO-SEED (AMENDMENT 12/02): argus/backend/app.py never imports the
  demo module (boot is seed-free; seeding is a manual operator command).
"""
import sqlite3
from pathlib import Path

import pytest

from argus import demo
from argus.backend import app as app_module
from argus.backend.ingest import ingest_events
from argus.backend.query import SYNTHETIC_DATASET_PREFIX, stats_view
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data-env"))


def seed_stats(path):
    s = Store(path)
    try:
        return stats_view(s)
    finally:
        s.close()


# ------------------------------------------------------- the real-door chain

def test_seed_imports_through_the_real_door_with_provenance(tmp_path):
    """Every canonical event must unfold to a raw row (raw_ref universe)
    under a demo: dataset, with a non-empty verbatim payload — the
    provenance-honesty chain. A store._con bypass cannot survive this."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=7)
    for plane in out["datasets"].values():
        assert plane["accepted"] > 0, "door reported zero accepted"
        assert plane["rejected"] == 0, f"honest refusals: {plane}"
        assert plane["duplicate"] == 0
    s = Store(out["store"])
    try:
        raw_ids = {raw["raw_id"]: raw for raw in s.iter_raw()}
        walked = 0
        for run_id in s.run_ids():
            after = None
            while True:
                page = s.canonical_by_run(run_id, after_seq=after, limit=500)
                if not page:
                    break
                for ev in page:
                    ref = ev["source"]["raw_ref"]
                    assert ref.startswith("raw://"), ref
                    raw = raw_ids.get(ref)
                    assert raw is not None, (run_id, ev["seq"], ref)
                    assert str(raw["dataset_id"]).startswith(
                        SYNTHETIC_DATASET_PREFIX)
                    assert raw["payload"], f"empty raw twin {ref}"
                    walked += 1
                after = page[-1]["seq"]
        assert walked > 80, f"corpus suspiciously small: {walked} events"
        # the generated homes are on disk and honest: the state.db the
        # raw payloads came from can be re-opened and re-read.
        for key in ("main", "declared"):
            home = Path(out["homes"][key])
            con = sqlite3.connect(home / "state.db")
            n = con.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            con.close()
            assert n >= 1, home
    finally:
        s.close()


def test_seed_consistency_same_seed_same_stats(tmp_path):
    """Determinism: (seed, count) is the whole input — two fresh stores
    land identical /stats values (timestamps ride random.Random(seed))."""
    a = demo.seed(tmp_path / "a", seed_value=7, count=9)
    b = demo.seed(tmp_path / "b", seed_value=7, count=9)
    sa, sb = seed_stats(a["store"]), seed_stats(b["store"])
    assert sa == sb
    # a different spread seed is allowed to differ (it is an input).
    c = demo.seed(tmp_path / "c", seed_value=8, count=9)
    assert seed_stats(c["store"])["window"] != sa["window"]


def test_reimport_same_datasets_all_duplicate_zero_change(tmp_path):
    """R1 replay path through the demo generator: same store, same
    dataset ids -> second seed lands all-duplicate, stats identical."""
    first = demo.seed(tmp_path / "data", seed_value=42, count=7)
    stats1 = seed_stats(first["store"])
    second = demo.seed(tmp_path / "data", seed_value=42, count=7)
    for plane in second["datasets"].values():
        assert plane["accepted"] == 0 and plane["rejected"] == 0
        assert plane["duplicate"] > 0
    assert seed_stats(second["store"]) == stats1


# ------------------------------------------------------------ corpus shape

def test_corpus_covers_all_buckets_and_honest_denominator(tmp_path):
    """count=7 hits every main template exactly once + the declared run."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=7)
    s = seed_stats(out["store"])
    runs = s["totals"]["runs"]
    by = s["totals"]["by_status"]
    assert runs == 8                                    # 7 main + 1 declared
    # hand-computed from the templates: done = sdd-full, sdd-quick,
    # plain-dev, non-dev, declared (5); failed = broken (1);
    # running = wip (1); unknown = pruned 'missing end' (1).
    assert by == {"done": 5, "failed": 1, "running": 1, "unknown": 1}
    assert sum(by.values()) == runs                     # R-T3-1 honesty law
    # methodology: superpowers x2 (sdd-full fingerprints + skill_view),
    # declared:kanban x1 (the declared-channel run), unrecognized x5.
    assert s["by_methodology"] == {"superpowers": 2,
                                   "declared:kanban": 1,
                                   "unrecognized": 5}
    # duration denominator: wip (never ended) and pruned (no terminal
    # status event) are EXCLUDED, never estimated -> count < runs.
    assert s["duration"]["count"] == 6 and s["duration"]["count"] < runs
    assert s["duration"]["avg_ms"] is not None
    # window: a 30-day spread (design §4), inside the fixed demo epoch.
    since, until = s["window"]["since"], s["window"]["until"]
    assert since.startswith("2026-11-") and until.startswith("2026-11-")
    assert sorted(s["synthetic_datasets"]) == ["demo:42", "demo:42:declared"]


def test_sdd_full_run_carries_the_five_stage_shape(tmp_path):
    """The brainstorm->plan->implement->verify->review run: one main
    worker group + five child worker groups, all fingerprint markers
    reach the interpretation evidence through the raw hop."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=7)
    s = Store(out["store"])
    try:
        run_id = f"demo-{42}-r01"
        rec = s.latest_interpretation(run_id)
        assert rec is not None and rec["methodology"] == "superpowers"
        markers = {ev["value"] for ev in rec["evidence"]
                   if ev["type"] == "fingerprint"}
        assert {m.split(":")[1] for m in markers} == {
            "brainstorming", "writing-plans", "executing-plans",
            "verification-before-completion", "requesting-code-review"}
        assert rec["dev_activity"] is True
        # workers ride the same run (FK-rooted trace): main + 5 children
        workers = {ev["trace"].get("worker_id")
                   for ev in (s.canonical_by_run(run_id, limit=500)
                              + s.canonical_by_run(run_id, after_seq=499,
                                                   limit=500))}
        assert len({w for w in workers if w}) == 6
    finally:
        s.close()


def test_declared_channel_proves_dataset_granularity(tmp_path):
    """§Declared is dataset-keyed: only the declared dataset's run carries
    the declared evidence item; the unrecognized runs of the MAIN dataset
    stay declaration-free (honest, no leaked config)."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=7)
    s = Store(out["store"])
    try:
        plain = s.latest_interpretation("demo-42-r03")     # plain-dev run
        decl = s.latest_interpretation("demo-42-declared")
        assert all(ev["type"] != "declared" for ev in plain["evidence"])
        assert {"type": "declared", "ref": "config://declared",
                "value": "kanban"} in decl["evidence"]
        assert decl["methodology"] is None    # unregistered declaration
    finally:
        s.close()


def test_verify_prints_a_table_from_a_fresh_seed(tmp_path, capsys):
    stats = demo.verify(tmp_path / "v" / "argus-data", seed_value=42,
                        count=7)
    printed = capsys.readouterr().out
    assert "by_status" in printed and "synthetic_datasets" in printed
    assert "demo:42" in printed
    assert stats["totals"]["by_status"]["unknown"] == 1


# ------------------------------------------------- F2: anchored prefix grammar

def test_synthetic_prefix_constant_pinned():
    assert SYNTHETIC_DATASET_PREFIX == "demo:"


def test_prefix_grammar_trap_corpus(store):
    """TRAP corpus (binding F2 carry): ids that merely CONTAIN 'demo:' or
    start near it are NOT synthetic; only ^demo: is. Substring or
    colon-drop mutations go RED here."""
    def one_raw_row(dataset_id):
        eid = new_event_id()
        ev = {"event_id": eid,
              "occurred_at": "2026-10-01T00:00:00+00:00",
              "source": {"runtime": "hermes", "native_id": eid[:8],
                         "native_type": "message",
                         "raw_ref": f"raw://{dataset_id}/{eid}"},
              "trace": {"run_id": f"run-{dataset_id}"}, "seq": 0,
              "kind": "message",
              "payload": {"role": "user", "text": "trap corpus row"}}
        status, body = ingest_events(store, {"events": [ev],
                                             "origin": "historical_import"})
        assert status == 200, body
    for ds in ("my-demo-2026", "xdemo:2"):
        one_raw_row(ds)
    one_raw_row("demo:seed1")
    one_raw_row("live")
    assert stats_view(store)["synthetic_datasets"] == ["demo:seed1"]


# ------------------------------------------------------------- no auto-seed

def test_app_boots_without_the_demo_module():
    """AMENDMENT 12/02 (binding): the product NEVER seeds itself — the
    boot module must not reference argus.demo at all."""
    src = (ROOT / "argus" / "backend" / "app.py").read_text(encoding="utf-8")
    assert "argus.demo" not in src and "from .. import demo" not in src \
        and "demo.seed" not in src, \
        "app.py mentions the demo generator — auto-seeding crept back in"
