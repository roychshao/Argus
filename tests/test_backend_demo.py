"""v0.0.11 — demo generator: PURE profile-driven corpus pins (12/12 full-cut
architecture).

The old-direction demo (home synthesis + import_home + methodology
templates) left with the cut; this file re-pins the generator on the NEW
architecture:

- the seed command ingests through the ONE door (``ingest_events`` + the
  private ``_raw_twins`` key — the historical importer is GONE): zero
  rejections, every canonical event's ``source.raw_ref`` names a raw row
  that exists, carries a demo-prefixed dataset and a non-empty verbatim
  payload; the generated corpus file on disk re-opens and its rows are
  byte-verbatim (the provenance unfolds — Review Focus 5 carry);
- seed ALSO installs the declared profile through the E1 carrier door
  (``import_profile_file``): EVERY run's wire detail carries the declared
  faces (profile_meta + steps.graph + steps.reserved_groups) — "render
  the workflow per the profile definition"; the profile TOML itself passes the
  validate() door (v2 meta+workflow, graph + view_hints);
- the FOUR statuses (done/failed/running/unknown) are presented via
  OBSERVATION CONDITIONS — run_status facts and their honest absence
  (unknown is never defaulted) — NOT methodology buckets: by_status sum
  == runs, and the duration denominator excludes the running (non-
  terminal) and unknown (no status fact) runs, never estimated;
- seed CONSISTENCY: two stores seeded with the same (seed, count)
  produce equal /stats values (rng-driven deterministic 30-day spread +
  deterministically minted UUIDv7 event ids);
- re-import under the SAME dataset ids lands all-duplicate with the
  stats unchanged (the R1 replay path — no importer manifest needed);
- the CUT shapes leave ZERO trace: no SDD_STAGES /
  DEMO_DECLARED_METHODOLOGY / fingerprint shapes; demo.py imports NO cut
  module (ast scan); the stats carry NO cut faces;
- F2 GRAMMAR PIN (carry, binding): the synthetic probe is ^demo: anchored,
  never a substring — TRAP corpus 'my-demo-2026' and 'xdemo:2' stay
  UNLISTED, 'demo:seed1' is listed; the prefix constant itself is pinned;
- NO AUTO-SEED (AMENDMENT 12/02): argus/backend/app.py never imports the
  demo module (boot is seed-free; seeding is a manual operator command).
"""
import ast
import json
import tomllib
from pathlib import Path

import pytest

from argus import demo
from argus.backend.ingest import ingest_events
from argus.backend.profile_files import (load_profile_file, profile_from_data,
                                         profiles_dir)
from argus.backend.query import (SYNTHETIC_DATASET_PREFIX, list_runs_page,
                                 run_detail, stats_view)
from argus.backend.storage import Store
from argus.events import new_event_id
from argus.profiles import validate

ROOT = Path(__file__).resolve().parents[1]

#: the CUT faces — they must never come back on the wire (absence law).
CUT_STATS_FACES = ("by_methodology", "verification",
                    "runs_with_verification", "rework_count",
                    "avg_step_duration_ms", "failure_facets", "bottleneck")

#: cut modules (12/12 full-cut) — demo.py must import NONE of them.
CUT_IMPORTS = frozenset({
    "argus.backend.importer", "argus.sources", "argus.interfaces",
    "argus.runtimes", "argus.adapters", "argus.backend.normalizers",
    "argus.backend.interpretation", "argus.backend.runtimes_registry",
    "argus.evidence_grammar", "argus.profiles.superpowers",
    "argus.profiles.hermes_kanban", "argus.steps", "argus.rework",
    "argus.trace", "argus.artifacts_grammar", "argus.check_grammars",
    "collector", "dashboard",
})


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    """The declared-profile lookup never escapes into the real home."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data-env"))


def seed_stats(path):
    s = Store(path)
    try:
        return stats_view(s)
    finally:
        s.close()


def _imported_names(source: str) -> set:
    """Every dotted name demo.py's imports can reach (relative forms
    resolved against the argus package — the demo leaf sits at argus/demo.py)."""
    names: set = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = "argus" + (f".{node.module}" if node.module else "")
                names.add(base)
                names.update(f"{base}.{a.name}" for a in node.names)
            elif node.module:
                names.add(node.module)
    return names


# ------------------------------------------------------- the ONE door chain

def test_seed_imports_through_the_one_door_with_provenance(tmp_path):
    """Every canonical event must unfold to a raw row (raw_ref universe)
    under a demo: dataset, with a non-empty verbatim payload — and the
    generated corpus file on disk re-opens to the SAME rows (the
    provenance-honesty chain on the cut architecture). A store._con
    bypass cannot survive this."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    tally = out["ingest"]
    assert tally["accepted"] > 0, "door reported zero accepted"
    assert tally["rejected"] == 0, f"honest refusals: {tally}"
    assert tally["duplicate"] == 0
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
        # hand-count: count=10 over SIX templates = the first cycle
        # (13+6+11+7+3+17) + the second pass of the first four
        # (13+6+11+7) = 94 — every template's events PLUS the ONE
        # profile_bound declaration per run (Task 6, demo fix: the
        # binding is stated by the source). The template shapes keep
        # their v0.0.11 law (T1 walks design/implement/verify as
        # stage_marker plan_tasks, T3 states design/implement + a child
        # worker observes verify as failed, T4 states design, T6 states
        # the rework loop — verify x3 — the declared phases are
        # OBSERVED facts, not interpretation records).
        assert walked == 94, f"corpus event count drifted: {walked}"
        # the generated corpus file is the provenance source: every raw
        # row's payload re-reads VERBATIM from it (never rewritten).
        corpus = json.loads(Path(out["corpus"]).read_text(encoding="utf-8"))
        assert corpus["dataset_id"] == "demo:42"
        assert len(corpus["events"]) == len(corpus["raw_rows"]) == walked
        by_ref = {row["ref"]: row["raw"] for row in corpus["raw_rows"]}
        for raw_id, raw in raw_ids.items():
            row = by_ref[raw_id]
            assert row["payload"] == raw["payload"], raw_id
            assert row["dataset_id"] == raw["dataset_id"]
    finally:
        s.close()


def test_seed_consistency_same_seed_same_stats(tmp_path):
    """Determinism: (seed, count) is the whole input — two fresh stores
    land identical /stats values (timestamps AND event ids ride
    random.Random(seed); the minted UUIDv7s are deterministic)."""
    a = demo.seed(tmp_path / "a", seed_value=7, count=9)
    b = demo.seed(tmp_path / "b", seed_value=7, count=9)
    sa, sb = seed_stats(a["store"]), seed_stats(b["store"])
    assert sa == sb
    # a different spread seed is allowed to differ (it is an input).
    c = demo.seed(tmp_path / "c", seed_value=8, count=9)
    assert seed_stats(c["store"])["window"] != sa["window"]


def test_reimport_same_dataset_all_duplicate_zero_change(tmp_path):
    """R1 replay path through the demo generator: same store, same
    dataset ids -> second seed lands all-duplicate, stats identical
    (deterministic event ids — no importer manifest machinery)."""
    first = demo.seed(tmp_path / "data", seed_value=42, count=10)
    stats1 = seed_stats(first["store"])
    second = demo.seed(tmp_path / "data", seed_value=42, count=10)
    assert second["ingest"]["accepted"] == 0
    assert second["ingest"]["rejected"] == 0
    # 94 = 84 corpus events + the 10 per-run profile_bound declarations
    # (Task 6) — deterministic ids land all-duplicate on replay.
    assert second["ingest"]["duplicate"] == 94
    assert seed_stats(second["store"]) == stats1


# ------------------------------------------------------------ corpus shape

def test_corpus_covers_all_four_statuses_via_observation(tmp_path):
    """count=10 over SIX templates: the first four hit twice, unknown +
    rework once each. The four by_status buckets are reachable through
    OBSERVATION conditions only:
      done    — run_status status=done (T1 x2, T2 x2, T6 x1 — the
                rework loop CLOSES done: the last verify passes)
      failed  — run_status status=failed (T3 x2)
      running — run_status status=running, NON-terminal (T4 x2)
      unknown — NO run_status fact at all, never defaulted (T5 x1)."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    s = seed_stats(out["store"])
    runs = s["totals"]["runs"]
    by = s["totals"]["by_status"]
    assert runs == 10
    assert by == {"done": 5, "failed": 2, "running": 2, "unknown": 1}
    assert sum(by.values()) == runs                     # honesty law
    # duration denominator: running (non-terminal) + unknown (no status
    # fact) are EXCLUDED, never estimated -> count 7 < runs.
    assert s["duration"]["count"] == 7 and s["duration"]["count"] < runs
    assert s["duration"]["avg_ms"] is not None
    # window: a 30-day spread from the fixed demo epoch (design §4 carry).
    since, until = s["window"]["since"], s["window"]["until"]
    assert since.startswith("2026-11-")
    assert until[:7] in ("2026-11", "2026-12")
    assert sorted(s["synthetic_datasets"]) == ["demo:42"]
    # trends identities over the whole corpus (I-3 ledger discipline:
    # every run has a parseable start -> no unbucketed key at all).
    assert s["trends"]["granularity"] == "day"
    buckets = s["trends"]["buckets"]
    assert sum(b["runs_n"] for b in buckets) == runs
    assert sum(b["failed_n"] for b in buckets) == by["failed"]
    assert "unbucketed_runs" not in s["trends"]
    # tool pairing facts (hand-computed from the template table — the
    # rework template adds 2 patch calls, both ok).
    assert s["tool_calls_total"] == 12
    assert {r["name"]: (r["calls"], r["ok_n"], r["fail_n"])
            for r in s["by_tool"]} == {
        "patch": (4, 4, 0), "read_file": (2, 2, 0),
        "terminal": (4, 2, 2), "write_file": (2, 2, 0)}
    # worker_perf: the two done-full child groups (fixed 290s span) +
    # the rework-template child (the verify loop: 290s span, ends done)
    # + the two failed-template child groups (verify gate re-walk: 15s
    # span, worker_status failed — the rework edge's active source).
    assert s["worker_perf"] == [
        {"status_fold": "done", "runs_n": 3,
         "p50_ms": 290000, "avg_ms": 290000.0},
        {"status_fold": "failed", "runs_n": 2,
         "p50_ms": 15000, "avg_ms": 15000.0}]
    # tokens twin law: only the done-full runs carry a usage fact
    # (fixed values: 1500/420/0.25 each -> x2).
    assert s["tokens"]["n_runs_with_usage"] == 2
    assert s["tokens"]["input"] == 3000
    assert s["tokens"]["output"] == 840
    assert s["tokens"]["cost_estimated"] == 0.5


def test_stats_carries_no_cut_faces(tmp_path):
    """The identification buckets are CUT — stats is pure event
    derivation; no cut face may reappear (absence law)."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    s = seed_stats(out["store"])
    for face in CUT_STATS_FACES:
        assert face not in s, f"cut face {face!r} crept back into stats"


# ------------------------------------------------- the declared profile bind

def test_every_run_binds_the_declared_profile(tmp_path):
    """Render the workflow per the profile definition, under the v0.0.12 Task 4
    per-run law: a run's wire detail carries the declared faces of the
    profile IT bound — profile_meta + steps.graph +
    steps.reserved_groups + the additive profile_id — projected verbatim
    from the TOML. This read-plane test binds each demo run through the
    store's public write face (the door path is pinned by Task 3's
    tests; the GENERATOR's binding is Task 6) so the projection law
    stays observable."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    s = Store(out["store"])
    try:
        run_ids = s.run_ids()
        assert run_ids, "seed produced no runs"
        for run_id in run_ids:
            s.record_profile_binding(run_id, demo.DEMO_PROFILE_ID)
        for run_id in run_ids:
            d = run_detail(s, run_id)
            assert d["profile_id"] == demo.DEMO_PROFILE_ID
            pm = d["profile_meta"]
            assert pm["id"] == demo.DEMO_PROFILE_ID
            assert pm.get("display_name"), "display_name must ride"
            assert pm.get("description"), "description must ride"
            steps = d["steps"]
            graph = steps["graph"]
            node_ids = {n["id"] for n in graph["nodes"]}
            # the rework structure: verify is a gate (check_ref resolves
            # to the checks row) and `complete` is the terminal node.
            assert node_ids == {"design", "implement", "verify", "complete"}
            gates = {n["id"] for n in graph["nodes"]
                     if n.get("kind") == "gate"}
            assert gates == {"verify"}
            # L1 carried on the wire: every edge endpoint is a declared node
            for e in graph["edges"]:
                assert e["from"] in node_ids and e["to"] in node_ids
            # the rework edge rides the wire verbatim (kind + on)
            rollback = [e for e in graph["edges"]
                        if e["kind"] == "rollback"]
            assert len(rollback) == 1
            assert rollback[0]["from"] == "verify"
            assert rollback[0]["to"] == "implement"
            assert rollback[0]["on"] == "fail"
            assert steps["reserved_groups"] == ["bootstrap", "meta"]
        # the stored declaration is the carrier's verbatim copy and
        # re-passes the validate() door; the graph rows are verbatim.
        stored = profiles_dir() / f"{demo.DEMO_PROFILE_ID}.toml"
        assert stored.is_file()
        prof = load_profile_file(stored)
        assert prof.meta.id == demo.DEMO_PROFILE_ID
        assert prof.meta.view_hints, "view_hints must be declared"
        d1 = run_detail(s, run_ids[0])
        assert d1["steps"]["graph"]["nodes"] == \
            [dict(r) for r in prof.workflow.nodes]
    finally:
        s.close()


def test_demo_seed_binds_every_run_so_the_list_is_not_dark(tmp_path):
    """Task 6 (demo fix, Roy 12/13): the demo corpus is a LEGITIMATE
    showcase — the generator DECLARES the binding (every run renders
    from the installed declaration), so the seeded runs are BOUND and
    the full-mask read plane lists them all, each carrying its own
    profile_id. The iron law points the OTHER way: a profile-less run
    never gets a bind — the demo's runs all HAVE the declaration (its
    meta.id), so stating the bind is honest, never fabrication. The
    binding must ride through the ONE door as a canonical
    profile_bound event (source-declared), never a store-level write."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    s = Store(out["store"])
    try:
        # the binding faces: EVERY demo run is bound to the declaration.
        bound = s.bound_run_ids()
        assert bound, "demo runs unbound — full-mask hides the showcase"
        assert set(bound) == set(s.run_ids()), \
            "every demo run carries the declared profile"
        for run_id in bound:
            assert s.profile_bound_for(run_id) == demo.DEMO_PROFILE_ID
        # the read plane (GET /api/v1/runs): the list is ALIVE — every
        # bound run comes back, each with its OWN profile_id.
        page = list_runs_page(s)
        items = page["items"]
        assert items, "run list is dark — the showcase is dead"
        assert {it["run_id"] for it in items} == set(bound)
        for it in items:
            assert it["profile_id"] == demo.DEMO_PROFILE_ID
        # source-declared, never store-fabricated: each run's canonical
        # stream (through the ONE door) carries EXACTLY ONE
        # profile_bound event naming the declaration's meta.id.
        for run_id in s.run_ids():
            binds = [e for e in s.canonical_by_run(run_id)
                     if e["kind"] == "profile_bound"]
            assert len(binds) == 1, run_id
            assert binds[0]["payload"]["profile_id"] == demo.DEMO_PROFILE_ID
            assert binds[0]["trace"]["run_id"] == run_id
    finally:
        s.close()


def test_declared_profile_toml_passes_the_validate_door():
    """The demo declaration is a legal v2 profile (meta + workflow ONLY):
    the graph laws L1-L10 + the v2 slot table run clean at the door."""
    data = tomllib.loads(demo.DEMO_PROFILE_TOML)
    prof = profile_from_data(data)
    validate(prof)                                    # raises on defect
    assert prof.meta.version == 2
    assert prof.workflow.version == 2
    assert prof.meta.id == demo.DEMO_PROFILE_ID
    assert prof.workflow.nodes and prof.workflow.edges
    assert prof.meta.view_hints                      # closed-key rows
    # the view_hints emphasize pointers name declared nodes (L1 law)
    node_ids = {n["id"] for n in prof.workflow.nodes}
    for row in prof.meta.view_hints:
        for name in row.get("emphasize") or ():
            assert name in node_ids


def test_worker_and_task_faces_are_pure_facts(tmp_path):
    """The done-full template carries a delegated worker child: the
    tasks projection + the worker_perf face are PURE fact derivations
    (spawn fact + session-FK carrier) — and runs WITHOUT task facts
    keep the tasks key ABSENT (dark law, never an empty face)."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    s = Store(out["store"])
    try:
        d1 = run_detail(s, "demo-42-r01")             # template 1 (T1)
        tasks = d1["tasks"]
        task_ids = {t["task_id"] for t in tasks["items"]}
        assert "worker:demo-42-r01-c1" in task_ids
        item = next(t for t in tasks["items"]
                    if t["task_id"] == "worker:demo-42-r01-c1")
        assert item["status"] == "done"               # the worker_status fact
        assert any(e["parent_target_kind"] == "run_root"
                   for e in tasks["containment_edges"])
        # stages: main + the child worker group (2 groups, both done)
        assert len(d1["stages"]) == 2
        assert [s["status"] for s in d1["stages"]] == ["done", "done"]
        # a run with no worker_spawned / plan_task marker: NO tasks key
        d2 = run_detail(s, "demo-42-r02")             # template 2 (T2)
        assert "tasks" not in d2
    finally:
        s.close()


def test_phase_markers_make_the_observation_face_real(tmp_path):
    """The corpus STATES the declared phases: stage_marker plan_task
    events ride the streams and the tasks projection surfaces them as
    marker tasks (title == the stated stage name) — the workflow zone's
    observation join has real data to bind. Status law rides the stream
    itself: a marker on a worker stream takes that stream's
    worker_status; a main-stream marker stays unknown (run_status is a
    RUN fact, never a task status). T2/T5 keep the tasks key ABSENT
    (dark law: the source never said -> no face)."""
    out = demo.seed(tmp_path / "data", seed_value=42, count=10)
    s = Store(out["store"])
    try:
        # T1 (done-full): the child walks design -> implement -> verify
        d1 = run_detail(s, "demo-42-r01")
        t1 = {t["title"]: t for t in d1["tasks"]["items"]
              if t["source_kind"] == "stage_marker"}
        assert set(t1) == {"design", "implement", "verify"}
        # the child stream's worker_status done rides every marker task
        assert all(t["status"] == "done" for t in t1.values())
        assert all(t["worker_id"] == "demo-42-r01-c1"
                   for t in t1.values())
        # T3 (failed): main-stream markers — the stream never said a
        # status, so unknown (never folded from the failed run_status);
        # the child stream STATES verify and its worker_status failed
        # rides it (the rework edge's ACTIVE source, end-to-end).
        d3 = run_detail(s, "demo-42-r03")
        t3 = {t["title"]: t for t in d3["tasks"]["items"]
              if t["source_kind"] == "stage_marker"}
        assert set(t3) == {"design", "implement", "verify"}
        assert t3["design"]["status"] == "unknown"
        assert t3["implement"]["status"] == "unknown"
        assert t3["verify"]["status"] == "failed"
        assert t3["verify"]["worker_id"] == "demo-42-r03-c1"
        # T4 (running): one stated phase; the rest stay NOT observed
        d4 = run_detail(s, "demo-42-r04")
        t4 = {t["title"]: t for t in d4["tasks"]["items"]
              if t["source_kind"] == "stage_marker"}
        assert set(t4) == {"design"}
        assert t4["design"]["status"] == "unknown"
        # T2/T5: no task facts -> the tasks key stays ABSENT
        for rid in ("demo-42-r02", "demo-42-r05"):
            assert "tasks" not in run_detail(s, rid)
    finally:
        s.close()


# ------------------------------------------------- cut shapes leave zero trace

def test_cut_shapes_and_imports_are_gone():
    """SDD_STAGES / DEMO_DECLARED_METHODOLOGY / the fingerprint shapes
    are DELETED (12/12 full-cut): no such names, no cut-module import."""
    src = (ROOT / "argus" / "demo.py").read_text(encoding="utf-8")
    assert not hasattr(demo, "SDD_STAGES")
    assert not hasattr(demo, "DEMO_DECLARED_METHODOLOGY")
    for word in ("SDD_STAGES", "DEMO_DECLARED_METHODOLOGY", "fingerprint",
                 "superpowers", "hermes_kanban", "by_methodology"):
        assert word not in src, f"cut shape {word!r} crept back into demo.py"
    names = _imported_names(src)
    offenders = {n for n in names for c in CUT_IMPORTS
                 if n == c or n.startswith(c + ".")}
    assert not offenders, f"demo.py imports cut module(s): {offenders}"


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


def test_verify_prints_a_table_from_a_fresh_seed(tmp_path, capsys):
    stats = demo.verify(tmp_path / "v" / "argus-data", seed_value=42,
                        count=10)
    printed = capsys.readouterr().out
    assert "by_status" in printed and "synthetic_datasets" in printed
    assert "demo:42" in printed
    assert stats["totals"]["by_status"]["unknown"] == 1


def test_verify_temp_run_never_touches_the_real_data_home(tmp_path,
                                                          monkeypatch):
    """A throwaway verify (no --store) keeps the declaration inside the
    temp root — the real $ARGUS_DATA home stays untouched (an explicit
    --store keeps the operator's resolved data dir instead)."""
    real_home = tmp_path / "real-home"
    real_home.mkdir()
    monkeypatch.setenv("ARGUS_DATA", str(real_home))
    stats = demo.verify(seed_value=42, count=10)
    assert stats["totals"]["runs"] == 10
    assert not (real_home / "profiles"
                / f"{demo.DEMO_PROFILE_ID}.toml").exists(), \
        "a throwaway verify wrote into the real data home"


# ------------------------------------------------------------- no auto-seed

def test_app_boots_without_the_demo_module():
    """AMENDMENT 12/02 (binding): the product NEVER seeds itself — the
    boot module must not reference argus.demo at all."""
    src = (ROOT / "argus" / "backend" / "app.py").read_text(encoding="utf-8")
    assert "argus.demo" not in src and "from .. import demo" not in src \
        and "demo.seed" not in src, \
        "app.py mentions the demo generator — auto-seeding crept back in"
