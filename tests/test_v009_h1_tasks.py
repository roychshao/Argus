"""v0.0.9 H1 — the read-time TASK HIERARCHY projection + RunDetail wire.

THE LAW (instruction 2026-12-06 §2, design 2026-12-06-argus-v009 §0):
task identity is ONLY what the source explicitly stated (`worker_spawned`,
`stage_marker stage_kind=plan_task`); a containment edge exists ONLY where
the source recorded it — the session-FK carrier `trace.parent_worker_id`.
Dependency edges have NO carrier in the event model and are NEVER emitted.
Malformed relationships are surfaced, never repaired; missing targets are
shown, never hidden; absence and emptyness are different sentences.

MUTATION KNIVES this file must catch:
  (a) an edge built from temporal proximity, spawn order, similar task
      names, or a shared run id -> the anti-inference tests go RED
      (adjacent + identical-name corpora provably ship zero edges);
  (b) any dependency relationship ever emitted -> test_dependency_never_
      ships RED (the wire carries no dependency field at all);
  (c) a cycle crashes the derivation or is silently repaired into a tree
      -> the cycle tests RED (facts stay listed + anomaly surfaces);
  (d) a duplicate identifier merged or hidden -> test_duplicate_* RED
      (one node, BOTH facts listed, anomaly present);
  (e) a missing FK target dropped -> test_missing_target RED (edge rides
      parent_target_kind == unresolved with provenance);
  (f) `interrupted` folded into `done`/completed, or status defaulted to
      done, or a run_status used as a task status -> the status-matrix
      tests RED;
  (g) the outer `tasks` key shipping an empty array / null instead of
      ABSENCE -> the wire absence tests RED (iron law 2);
  (h) the run root invented as a task node -> test_root_never_a_task RED;
  (i) title/goal text taking part in identity or edge decisions ->
      test_title_never_takes_part RED (two different goals, one identity;
      equal goals, no FK -> zero edges);
  (j) derivation made order-sensitive -> test_shuffle_stability RED;
  (k) an empty inner containment_edges confused with the outer absence
      state -> the §2.2 distinction tests pin BOTH states wire-side;
  (l) a marker task given a task-level parent edge -> test_marker_task_
      never_gets_an_edge RED (task-level parent = Not observed, design §0);
  (m) this blade touching events.py/collector/storage/ingest/normalizers
      -> test_redline_files_zero_diff_vs_base RED (pure read plane).
"""
import ast
import json
import subprocess
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from argus import tasks as T
from argus import events as canonical
from argus.backend import ingest
from argus.backend.app import create_app
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())
SCHEMAS = DOC["components"]["schemas"]

#: the blade's BASE (branch point, commit 7952129 — v0.0.9 docs tip).
BASE_REF = "7952129"

RUN = "run-1"
TS = "2026-12-06T00:00:%02d+00:00"


def validate(name, payload):
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


# ---------------------------------------------------- pure scene builder
# Same input contract the query wire hands derive_tasks: a plain list of
# canonical event dicts, seq-ordered by the store. Titles/timestamps are
# deliberately varied per test — the derivation must never read them for
# structure.

_SEQ_TS = [0]


def ev(seq, kind, payload, *, worker=None, parent=None, ts=None):
    trace = {"run_id": RUN}
    if worker is not None:
        trace["worker_id"] = worker
    if parent is not None:
        trace["parent_worker_id"] = parent
    return {"event_id": new_event_id(),
            "occurred_at": ts if ts is not None else (TS % (seq % 60)),
            "source": {"runtime": "hermes", "native_id": f"n{seq}",
                       "native_type": "session", "raw_ref": f"raw://h/{seq}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def started(seq=0, title="h1 run"):
    return ev(seq, "run_started", {"title": title})


def spawn(seq, wid, goal=None, parent=None, ts=None):
    payload = {"goal_excerpt": goal} if goal is not None else {}
    return ev(seq, "worker_spawned", payload, worker=wid, parent=parent,
              ts=ts)


def wstat(seq, wid, status):
    return ev(seq, "worker_status", {"status": status}, worker=wid)


def marker(seq, name, kind="plan_task", worker=None, ts=None):
    return ev(seq, "stage_marker", {"stage_name": name, "stage_kind": kind},
              worker=worker, ts=ts)


def ids(view):
    return {node["task_id"] for node in view["items"]}


def edge_map(view):
    return {e["child_task_id"]: e for e in view["containment_edges"]}


def anomaly_types(view):
    return {a["type"] for a in view.get("anomalies", [])}


# =============================================================================
# 1. The §2.4 deterministic fixture matrix (pure derivation)
# =============================================================================


def test_parent_with_multiple_children():
    view = T.derive_tasks([
        started(),
        spawn(1, "m", "split the work", parent=RUN),
        spawn(2, "c1", "child one", parent="m"),
        spawn(3, "c2", "child two", parent="m"),
        spawn(4, "c3", "child three", parent="m"),
    ])
    assert ids(view) == {"worker:m", "worker:c1", "worker:c2", "worker:c3"}
    emap = edge_map(view)
    assert emap["worker:m"]["parent_target_kind"] == "run_root"
    for child in ("worker:c1", "worker:c2", "worker:c3"):
        assert emap[child]["parent_target_kind"] == "task"
        assert emap[child]["parent_task_id"] == "worker:m"
    assert "anomalies" not in view
    validate("RunDetail", {"run_id": RUN, "title": "h1 run", "started": None,
                           "methodology": "unrecognized", "stages": [],
                           "tasks": view})  # wire shape holds


def test_nested_hierarchy():
    view = T.derive_tasks([
        started(),
        spawn(1, "m", "mid", parent=RUN),
        spawn(2, "c", "child", parent="m"),
        spawn(3, "g", "grandchild", parent="c"),
    ])
    emap = edge_map(view)
    assert emap["worker:g"]["parent_task_id"] == "worker:c"
    assert emap["worker:c"]["parent_task_id"] == "worker:m"
    assert emap["worker:m"]["parent_target_kind"] == "run_root"
    assert "anomalies" not in view


def test_multiple_children_and_multiple_parents_supportable():
    # instruction §2.2: support multiple children and tasks WITHOUT a known
    # parent in the same projection, no repair, no crash.
    view = T.derive_tasks([
        started(),
        spawn(1, "m", "parent", parent=RUN),
        spawn(2, "c1", "a", parent="m"),
        spawn(3, "c2", "b", parent="m"),
        spawn(4, "solo", "no parent recorded"),
    ])
    assert ids(view) == {"worker:m", "worker:c1", "worker:c2", "worker:solo"}
    assert all(e["child_task_id"] != "worker:solo"
               for e in view["containment_edges"])


def test_standalone_tasks_no_edges():
    view = T.derive_tasks([
        started(),
        spawn(1, "w1", "one"),
        spawn(2, "w2", "two"),
    ])
    assert view["containment_edges"] == []
    assert "anomalies" not in view
    assert len(view["items"]) == 2


def test_missing_relationship_target_surfaced_not_hidden():
    view = T.derive_tasks([
        started(),
        spawn(1, "w", "orphan claim", parent="ghost-session"),
        ev(2, "message", {"role": "user", "text": "hi"}, worker="w",
           parent="ghost-session"),
    ])
    e = edge_map(view)["worker:w"]
    assert e["parent_target_kind"] == "unresolved"
    assert e["parent_ref"] == "ghost-session"        # verbatim, never renamed
    assert "parent_task_id" not in e                  # never invented
    assert e["evidence"]["seq"] == 1                  # FIRST carrier wins
    # the task fact survives the broken reference (no drop, no repair)
    assert "worker:w" in ids(view)


def test_duplicate_task_identifier_one_node_facts_preserved():
    view = T.derive_tasks([
        started(),
        spawn(1, "w", "first goal", parent=RUN),
        spawn(2, "w", "second mirror of the same worker"),
    ])
    assert ids(view) == {"worker:w"}                  # one identity
    node = view["items"][0]
    assert node["title"] == "first goal"              # first carrier's text
    assert len(node["evidence"]) == 2                 # BOTH facts listed
    assert T.ANOMALY_DUPLICATE_ID in anomaly_types(view)


def test_title_never_takes_part_in_identity_or_edges():
    # same title, different workers, no FK -> two standalone tasks, zero
    # edges (an identity keyed off the title would merge/edge these).
    view = T.derive_tasks([
        started(),
        spawn(1, "wa", "Fix the flaky test"),
        spawn(2, "wb", "Fix the flaky test"),
    ])
    assert ids(view) == {"worker:wa", "worker:wb"}
    assert view["containment_edges"] == []
    # different titles under one identity -> STILL one task (identity is
    # the worker id, never the display name).
    view2 = T.derive_tasks([started(), spawn(1, "w", "alpha"),
                            spawn(2, "w", "beta gamma delta")])
    assert len(view2["items"]) == 1


def test_cyclic_relationship_surfaced_facts_preserved():
    view = T.derive_tasks([
        started(),
        spawn(1, "a", "claims parent b", parent="b"),
        spawn(2, "b", "claims parent a", parent="a"),
    ])
    assert ids(view) == {"worker:a", "worker:b"}      # nothing dropped
    assert {e["child_task_id"] for e in view["containment_edges"]} == \
        {"worker:a", "worker:b"}                      # edges kept verbatim
    cyc = [a for a in view["anomalies"]
           if a["type"] == T.ANOMALY_CYCLE]
    assert cyc and cyc[0]["task_ids"] == ["worker:a", "worker:b"]
    assert "repair" in cyc[0]["detail"] or "preserved" in cyc[0]["detail"]


def test_self_parent_cycle_surfaced():
    view = T.derive_tasks([started(), spawn(1, "a", "my own parent?",
                                            parent="a")])
    assert T.ANOMALY_CYCLE in anomaly_types(view)
    assert view["containment_edges"][0]["parent_task_id"] == "worker:a"


def test_conflicting_parent_references_surfaced_both_edges_ship():
    # the same worker stream states TWO different parents — both are
    # recorded facts: surface both edges + the conflict anomaly, pick none.
    view = T.derive_tasks([
        started(),
        spawn(1, "w", "conflicted", parent="p1"),
        spawn(2, "p1", "parent one", parent=RUN),
        ev(3, "message", {"role": "user", "text": "x"}, worker="w",
           parent="p2"),
    ])
    emap = [e for e in view["containment_edges"] if e["child_task_id"] == "worker:w"]
    assert {e["parent_ref"] for e in emap} == {"p1", "p2"}
    assert T.ANOMALY_CONFLICTING_PARENT in anomaly_types(view)


def test_status_matrix_closed_vocabulary_verbatim():
    for status in ("done", "failed", "running", "interrupted", "timed_out"):
        view = T.derive_tasks([started(), spawn(1, "w", "g", parent=RUN),
                               wstat(2, "w", status)])
        assert view["items"][0]["status"] == status
    # unanswered: a stream that never said stays unknown — never done.
    view = T.derive_tasks([started(), spawn(1, "w", "g", parent=RUN)])
    assert view["items"][0]["status"] == "unknown"
    # last carrier wins (seq order), not the first:
    view = T.derive_tasks([started(), spawn(1, "w", "g"),
                           wstat(2, "w", "running"), wstat(3, "w", "failed")])
    assert view["items"][0]["status"] == "failed"


def test_interrupted_never_folded_and_run_status_never_a_task_status():
    # A completed RUN does not complete an unanswered task; an
    # interrupted worker is not completed and not silently failed.
    view = T.derive_tasks([
        started(),
        ev(1, "run_status", {"status": "done"}),
        spawn(2, "w", "interrupted work", parent=RUN),
        wstat(3, "w", "interrupted"),
        marker(4, "Plan task 5"),
    ])
    nodes = {n["task_id"]: n for n in view["items"]}
    assert nodes["worker:w"]["status"] == "interrupted"
    assert nodes["worker:w"]["status"] != "done"
    mark = [n for n in view["items"] if n["source_kind"] == "stage_marker"][0]
    assert mark["status"] == "unknown"    # a run_status is never a task status


def test_marker_tasks_are_plan_task_only():
    view = T.derive_tasks([
        started(),
        marker(1, "Plan task A", "plan_task"),
        marker(2, "Review B", "review"),
        marker(3, "Gate C", "gate"),
        marker(4, "Other D", "other"),
    ])
    assert len(view["items"]) == 1
    assert view["items"][0]["source_kind"] == "stage_marker"


def test_marker_task_never_gets_an_edge_task_level_parent_not_observed():
    # design §0: task-level (non-worker) parent = Not observed. A marker
    # sitting next to a worker stream (and a worker whose FK points at the
    # marker's worker) must NOT edge the marker anywhere.
    view = T.derive_tasks([
        started(),
        marker(1, "Plan task A"),
        ev(2, "message", {"role": "user", "text": "doing A now"},
           worker="w", parent=RUN),
        spawn(3, "w", "execute something else", parent=RUN),
    ])
    children = {e["child_task_id"] for e in view["containment_edges"]}
    assert all(not c.startswith("marker:") for c in children)
    assert view["containment_edges"], "worker edge still ships"


def test_root_never_a_task_node():
    view = T.derive_tasks([started(), spawn(1, "c", "child", parent=RUN)])
    assert f"worker:{RUN}" not in ids(view)
    assert view["containment_edges"][0]["parent_target_kind"] == "run_root"


def test_identity_is_composite_and_title_separate():
    view = T.derive_tasks([
        started(),
        spawn(1, "sess-9", "goal text", parent=RUN),
        marker(2, "stated plan task"),
    ])
    node = [n for n in view["items"] if n["source_kind"] == "worker_spawned"][0]
    assert node["task_id"] == "worker:sess-9" != node["title"]
    mark = [n for n in view["items"] if n["source_kind"] == "stage_marker"][0]
    assert mark["task_id"] == "marker:" + mark["evidence"][0]["event_id"]
    assert mark["title"] == "stated plan task"


def test_no_task_facts_returns_none_absence():
    assert T.derive_tasks([started(),
                           ev(1, "message", {"role": "user", "text": "hi"}),
                           ev(2, "run_status", {"status": "done"})]) is None
    assert T.derive_tasks([]) is None
    # non-plan_task markers alone are NOT task facts
    assert T.derive_tasks([started(), marker(1, "Gate", "gate")]) is None


def test_provenance_piece_set_carried_per_edge_and_node():
    e = spawn(1, "w", "goal", parent="p")
    view = T.derive_tasks([started(), e])
    node_ev = view["items"][0]["evidence"][0]
    for key in ("event_id", "run_id", "seq", "occurred_at", "worker_id",
                "raw_ref"):
        assert key in node_ev, key
    edge = view["containment_edges"][0]["evidence"]
    assert edge["event_id"] == e["event_id"]
    assert edge["worker_id"] == "w" and edge["run_id"] == RUN
    assert edge["raw_ref"].startswith("raw://")        # iron law 3 pointer


def test_determinism_shuffle_stability():
    corpus = [started(),
              spawn(1, "a", "alpha", parent=RUN),
              spawn(2, "b", "beta", parent="a"),
              spawn(3, "c", "gamma", parent="a"),
              wstat(4, "b", "interrupted"),
              marker(5, "Plan task D"),
              ev(6, "tool_call", {"name": "terminal"}, worker="c"),
              spawn(7, "e", "epsilon", parent="ghost")]
    import random
    baseline = json.dumps(T.derive_tasks(corpus), sort_keys=True)
    for seed in range(5):
        shuffled = list(corpus)
        random.Random(seed).shuffle(shuffled)
        assert json.dumps(T.derive_tasks(shuffled), sort_keys=True) \
            == baseline


# ---- anti-inference proofs (§2.1 forbidden list, one test per source) ----


def test_no_edge_from_temporal_proximity():
    # two tasks one second apart, nothing else linking them
    view = T.derive_tasks([
        started(),
        spawn(1, "w1", "prepare data", ts="2026-12-06T09:00:00+00:00"),
        spawn(2, "w2", "process data", ts="2026-12-06T09:00:01+00:00"),
    ])
    assert view["containment_edges"] == []


def test_no_edge_from_adjacent_seq_or_spawn_order():
    # spawns in immediate seq order AND a delegate-looking call right
    # before a spawn: adjacency is not a carrier (relations' name-FIFO
    # lane is a DIFFERENT face — this projection takes none of it).
    view = T.derive_tasks([
        started(),
        ev(1, "tool_call", {"name": "delegate_task",
                            "args_excerpt": '{"tasks": [{"goal": "x"}]}'}),
        spawn(2, "w1", "x"),
        spawn(3, "w2", "y"),
    ])
    assert view["containment_edges"] == []


def test_no_edge_from_similar_names():
    view = T.derive_tasks([
        started(),
        spawn(1, "w1", "fix-auth: part 1 of 3"),
        spawn(2, "w2", "fix-auth: part 2 of 3"),
        spawn(3, "w3", "fix-auth: part 3 of 3"),
    ])
    assert view["containment_edges"] == []


def test_no_edge_from_shared_run_id_alone():
    # all tasks share the run id — that is MEMBERSHIP, not hierarchy.
    view = T.derive_tasks([started(), spawn(1, "a", "one"),
                           spawn(2, "b", "two"), marker(3, "three")])
    assert {n["run_id"] for n in view["items"]} == {RUN}
    assert view["containment_edges"] == []


def test_no_edge_from_prose():
    view = T.derive_tasks([
        started(),
        ev(1, "message", {"role": "assistant",
                          "text": "I will split this into three tasks and "
                                  "make task-2 depend on task-1."}),
        spawn(2, "a", "task-1"),
        spawn(3, "b", "task-2"),
    ])
    assert view["containment_edges"] == []


def test_dependency_never_ships():
    # even a tool_call whose args LITERALLY record depends_on ships no
    # dependency edge: the vocabulary has no dependency carrier (design
    # §0 gap row) — a payload string is not the contract's structured
    # relationship and NEVER becomes one here.
    view = T.derive_tasks([
        started(),
        spawn(1, "a", "task a", parent=RUN),
        spawn(2, "b", "task b", parent=RUN),
        ev(3, "tool_call", {"name": "write_file",
                            "args_excerpt": '{"path": "p", "depends_on": '
                                            '["worker:a"]}'}, worker="b"),
    ])
    blob = json.dumps(view)
    assert "depend" not in blob.lower()
    assert not hasattr(view, "dependency_edges")
    assert set() == ({k for e in view["containment_edges"]
                      for k in e} -
                     {"child_task_id", "parent_ref", "parent_target_kind",
                      "parent_task_id", "basis", "evidence"})
    # edges only ever mean containment: the single basis constant states it
    assert all(e["basis"] == T.TASK_CONTAINMENT_BASIS
               for e in view["containment_edges"])


def test_cross_worker_execution_explicitly_linked():
    # worker B's stream carries the FK to worker A whose own spawn fact
    # exists: the edge proves which worker executed the child task, with
    # provenance on both lanes.
    e_fk = ev(3, "message", {"role": "assistant", "text": "done piece"},
              worker="b", parent="a")
    view = T.derive_tasks([
        started(),
        spawn(1, "a", "orchestrate", parent=RUN),
        spawn(2, "b", "execute a piece", parent="a"),
        e_fk,
    ])
    e = edge_map(view)["worker:b"]
    assert e["parent_task_id"] == "worker:a"
    assert e["evidence"]["seq"] == 2          # FIRST carrier = the spawn
    assert e["evidence"]["worker_id"] == "b"


# ---- structural pins (mutation-proof, source-level) ----


def _code_only(path):
    """Module source with docstrings stripped (AST round-trip) — so law
    prose quoted in comments/docstrings never trips the fabrication scans."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    ast.fix_missing_locations(tree)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
            body = list(node.body)
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                node.body = body[1:] or [ast.Pass()]
    return ast.unparse(tree)


def test_derivation_reads_only_the_fk_for_edges():
    """Edge construction touches NO timestamp parsing, NO text-similarity
    helper, NO datetime math: scan of derive_tasks' source (assembled
    tokens so the pin cannot self-match the scanner itself)."""
    src = (ROOT / "argus" / "tasks.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "derive_tasks")
    body = ast.get_source_segment(src, fn)
    for token in ("diff" + "lib", "Sequence" + "Matcher", "_parse_ts",
                  "timedelta", "similar" + "_name"):
        assert token not in body, token
    assert "parent_worker_id" in body          # positive control
    assert "goal_excerpt" in src               # …but ONLY for the title
    # the title read is display-side: assert it never appears in the edge
    # section — between the edge banner and the items banner.
    edge_section = src[src.index("containment edges: FK carrier"):
                       src.index("cyclic containment")]
    assert "goal_excerpt" not in edge_section


def test_tasks_module_is_pure_stdlib_zero_io():
    """The derivation imports NOTHING but typing and performs no I/O:
    AST scan (docstrings/comments never count — they quote the laws)."""
    src = (ROOT / "argus" / "tasks.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    ast.fix_missing_locations(tree)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
            body = list(node.body)
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                node.body = body[1:] or [ast.Pass()]
    code = ast.unparse(tree)
    imported = set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            base = (node.module or "").split(".")[0]
            if node.level == 0:
                imported.add(base)
    assert imported <= {"typing"}, imported
    for banned in ("open(", "sqlite", "requests", "socket", "subprocess",
                   "datetime"):
        assert banned not in code, banned


def test_status_vocabulary_mirror_is_exact():
    assert T.TASK_STATUSES == frozenset(canonical.STATUSES)


def test_anomaly_and_kind_vocabularies_are_closed():
    assert {T.ANOMALY_DUPLICATE_ID, T.ANOMALY_CYCLE,
            T.ANOMALY_CONFLICTING_PARENT} == \
        set(SCHEMAS["RunDetail"]["properties"]["tasks"]
            ["properties"]["anomalies"]["items"]["properties"]
            ["type"]["enum"])
    kinds = set(SCHEMAS["TaskNode"]["properties"]
                ["source_kind"]["enum"])
    assert kinds == {"worker_spawned", "stage_marker"}
    target_kinds = set(SCHEMAS["TaskContainmentEdge"]["properties"]
                       ["parent_target_kind"]["enum"])
    assert target_kinds == {"task", "run_root", "unresolved"}


# =============================================================================
# 2. the wire door — events go through /ingest (raw twins included)
# =============================================================================


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def client(store):
    with TestClient(create_app(store, None)) as c:
        yield c


def _mk(run, seq, kind, payload, *, worker=None, parent=None):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    if parent is not None:
        trace["parent_worker_id"] = parent
    return {"event_id": eid, "occurred_at": TS % (seq % 60),
            "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                       "native_type": "session", "raw_ref": f"raw://h/{eid}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def seed(client, store, events):
    twins = [{"ref": e["source"]["raw_ref"],
              "raw": {"raw_id": e["source"]["raw_ref"],
                      "received_at": TS % 0, "dataset_id": "h",
                      "runtime": "hermes",
                      "native_id": e["source"]["raw_ref"].rsplit("/", 1)[-1][:8],
                      "payload": e}} for e in events]
    status, body = ingest.ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, body
    return events


def detail_of(client, run_id):
    r = client.get(f"/api/v1/runs/{run_id}")
    assert r.status_code == 200, r.json()
    detail = r.json()
    validate("RunDetail", detail)
    return detail


def test_wire_parent_child_through_the_door(client, store):
    seed(client, store, [
        _mk("rj", 0, "run_started", {"title": "delegating run"}),
        _mk("rj", 1, "worker_spawned", {"goal_excerpt": "collect notes"},
            worker="kid", parent="rj"),
        _mk("rj", 2, "worker_status", {"status": "done"}, worker="kid"),
        _mk("rj", 3, "run_status", {"status": "done"}),
    ])
    detail = detail_of(client, "rj")
    view = detail["tasks"]
    node = view["items"][0]
    assert node["task_id"] == "worker:kid"
    assert node["status"] == "done"
    edge = view["containment_edges"][0]
    assert edge["parent_target_kind"] == "run_root"
    assert edge["parent_ref"] == "rj"
    assert edge["basis"] == T.TASK_CONTAINMENT_BASIS
    validate("TaskNode", node)
    validate("TaskContainmentEdge", edge)
    validate("TaskEvidenceOccurrence", edge["evidence"])


def test_wire_absent_for_runs_without_task_facts(client, store):
    seed(client, store, [
        _mk("pl", 0, "run_started", {"title": "plain"}),
        _mk("pl", 1, "message", {"role": "user", "text": "just work"}),
        _mk("pl", 2, "run_status", {"status": "done"}),
    ])
    detail = detail_of(client, "pl")
    assert "tasks" not in detail          # ABSENT == no task data observed


def test_wire_distinguishes_no_facts_from_no_hierarchy(client, store):
    # state A: no facts  -> key absent;  state B: tasks, no FK recorded
    # -> key PRESENT with containment_edges [] (the §2.2 two sentences).
    seed(client, store, [_mk("a", 0, "run_started", {"title": "A"}),
                         _mk("a", 1, "run_status", {"status": "done"})])
    seed(client, store, [_mk("b", 0, "run_started", {"title": "B"}),
                         _mk("b", 1, "worker_spawned",
                             {"goal_excerpt": "delegated, parent unstated"},
                             worker="bw")])
    assert "tasks" not in detail_of(client, "a")
    vb = detail_of(client, "b")["tasks"]
    assert vb["containment_edges"] == []
    assert len(vb["items"]) == 1


def test_wire_interrupted_survives_the_whole_path(client, store):
    seed(client, store, [
        _mk("ii", 0, "run_started", {"title": "interrupted child"}),
        _mk("ii", 1, "worker_spawned", {"goal_excerpt": "long job"},
            worker="iw", parent="ii"),
        _mk("ii", 2, "worker_status", {"status": "interrupted"}, worker="iw"),
    ])
    node = detail_of(client, "ii")["tasks"]["items"][0]
    assert node["status"] == "interrupted"
    assert node["status"] != "done"


def test_wire_marker_task_ships_without_edges(client, store):
    seed(client, store, [
        _mk("mm", 0, "run_started", {"title": "planned"}),
        _mk("mm", 1, "stage_marker", {"stage_name": "Plan task 2",
                                      "stage_kind": "plan_task"}),
    ])
    view = detail_of(client, "mm")["tasks"]
    assert view["containment_edges"] == []
    node = view["items"][0]
    assert node["source_kind"] == "stage_marker"
    assert node["title"] == "Plan task 2"
    assert node["status"] == "unknown"          # marker never borrows status


def test_wire_anomaly_matrix_over_the_door(client, store):
    # duplicate identity + missing target + cycle, ONE corpus, through the
    # door: nothing crashes, everything surfaces.
    seed(client, store, [
        _mk("cx", 0, "run_started", {"title": "malformed"}),
        _mk("cx", 1, "worker_spawned", {"goal_excerpt": "dup"}, worker="d1",
            parent="cx"),
        _mk("cx", 2, "worker_spawned", {"goal_excerpt": "dup again"},
            worker="d1"),
        _mk("cx", 3, "worker_spawned", {"goal_excerpt": "cyclic a"},
            worker="ca", parent="cb"),
        _mk("cx", 4, "worker_spawned", {"goal_excerpt": "cyclic b"},
            worker="cb", parent="ca"),
        _mk("cx", 5, "worker_spawned", {"goal_excerpt": "ghosted"},
            worker="gh", parent="nowhere"),
    ])
    view = detail_of(client, "cx")["tasks"]
    assert T.ANOMALY_DUPLICATE_ID in anomaly_types(view)
    assert T.ANOMALY_CYCLE in anomaly_types(view)
    unresolved = [e for e in view["containment_edges"]
                  if e["parent_target_kind"] == "unresolved"]
    assert len(unresolved) == 1
    assert len(view["items"]) == 4              # d1, ca, cb, gh — all listed
    for a in view["anomalies"]:
        assert a["detail"] and a["task_ids"]


def test_wire_stable_across_replay(client, store):
    events = [
        _mk("rp", 0, "run_started", {"title": "replay"}),
        _mk("rp", 1, "worker_spawned", {"goal_excerpt": "one"}, worker="w1",
            parent="rp"),
    ]
    seed(client, store, events)
    first = json.dumps(detail_of(client, "rp")["tasks"], sort_keys=True)
    again = json.dumps(detail_of(client, "rp")["tasks"], sort_keys=True)
    assert first == again


# =============================================================================
# 3. contract + register surface (additive-only law, this blade's proofs)
# =============================================================================


def test_run_detail_tasks_is_additive_optional():
    rd = SCHEMAS["RunDetail"]
    assert "tasks" in rd["properties"]
    assert "tasks" not in rd["required"]
    tv = rd["properties"]["tasks"]
    assert tv["type"] == "object"
    assert tv["additionalProperties"] is False
    assert set(tv["properties"]) == {"items", "containment_edges",
                                     "anomalies"}
    assert set(tv["required"]) == {"items", "containment_edges"}
    assert rd["required"] == ["run_id", "title", "started", "methodology",
                              "stages"]           # byte-frozen required
    for name in ("TaskNode", "TaskContainmentEdge", "TaskEvidenceOccurrence"):
        assert SCHEMAS[name]["additionalProperties"] is False


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_semantic_pipeline_16_is_additive_only():
    text = (ROOT / "contracts" / "semantic-pipeline.md").read_text()
    assert "## 16. §Task-Hierarchy" in text
    for word in ("trace.parent_worker_id", "Not observed", "unknown",
                 "cyclic_containment", "duplicate_task_identifier",
                 "containment_edges", "derive_tasks"):
        assert word in text, word
    head = text.split("## 16.")[0]
    base = subprocess.run(["git", "-C", str(ROOT), "show",
                           f"{BASE_REF}:contracts/semantic-pipeline.md"],
                          capture_output=True, text=True, check=True).stdout
    assert head.strip() in base        # §1–§15 byte-verbatim anchor


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_openapi_diff_vs_base_is_pure_additive():
    diff = subprocess.run(["git", "-C", str(ROOT), "diff", BASE_REF, "--",
                           "contracts/argus.openapi.yaml"],
                          capture_output=True, text=True, check=True).stdout
    minus = [ln for ln in diff.splitlines()
             if ln.startswith("-") and not ln.startswith("---")]
    assert not minus, minus


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_redline_files_zero_diff_vs_base():
    """instruction §2 / design §2: events, collector, storage, ingest,
    normalizers, sse carry ZERO diff — this blade is a PURE READ
    move over query.py + one new derivation module + the additive wire.

    DECLARED AMENDMENT v0.0.9 K1 (12/06, same-branch blade): K1 lifts
    one keyword-only, default-OFF attempt_trace parameter into
    argus/steps.py (the classify_recognition `conflicts` precedent —
    every existing call site byte-identical, pinned by
    tests/test_v009_k1_rework.py + the full v0.0.8.1 goldens). steps.py
    therefore moves from ZERO-diff to ADDITIVE-ONLY proof here (same
    discipline this file applies to the openapi): the ONLY pre-existing
    line K1 rewrites is the derive_verifications signature (the
    keyword-only parameter join — the removed form is allowed EXACTLY,
    anything else deleted still reddens)."""
    changed = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--name-only", BASE_REF, "--",
         "argus/events.py", "argus/backend/storage.py",
         "argus/backend/ingest.py", "argus/backend/sse.py",
         "argus/backend/normalizers", "collector/",
         # DECLARED AMENDMENT v0.0.11 K1 (12/07, same-branch blade, the
         # K1-amendment pattern above): maps/ is runtime DICTIONARY DATA
         # whose own contract (activity-taxonomy §Version) REQUIRES a
         # version bump when rows change — the C8/O3 kanban_* addition
         # (owner Q1 ruling: names are runtime vocabulary). Every .py
         # under normalizers/ still carries ZERO diff here.
         ":(exclude)argus/backend/normalizers/maps/",
         # DECLARED AMENDMENT v0.0.11 Z-CAR (12/09, owner-approved
         # option B1, plan 2026-12-09-argus-zcar-carrier.md §3): the
         # full-text-carrier knife moves EXACTLY the two skill_view
         # write points — collector/mapper.py _post_tool_call and
         # normalizers/hermes.py role_tool. The zero-DRIFT intent of
         # this red line is preserved and STRENGTHENED by the machine
         # proof tests/test_v011_zcar_differential.py (all non-skill_view
         # events byte-identical, raw twins included, both arms);
         # everything else under these two trees still carries ZERO diff.
         ":(exclude)collector/mapper.py",
         ":(exclude)argus/backend/normalizers/hermes.py"],
        capture_output=True, text=True, check=True).stdout.split()
    assert changed == [], changed
    diff = subprocess.run(
        ["git", "-C", str(ROOT), "diff", BASE_REF, "--", "argus/steps.py"],
        capture_output=True, text=True, check=True).stdout
    minus = [ln for ln in diff.splitlines()
             if ln.startswith("-") and not ln.startswith("---")]
    # DECLARED AMENDMENT v0.0.10 M2 (12/07, same-branch port knife —
    # the K1 precedent above applies again): the derivator
    # parameterization (migration §1.1 / contracts §20) rewrites the
    # 14 lines enumerated here — the derive_sdd_evidence signature +
    # its _ev-row reads (now view-routed at THE single adaptation
    # point) + the __all__ join + the gate comment. Every one keeps
    # its call/behavior byte-equivalent (proven: docs/evidence/v010-m2
    # golden == pre-port tip byte-equal, + test_v010_m2_port corpus
    # equivalence). ANY OTHER removed line still reddens.
    # DECLARED AMENDMENT v0.0.10 M7 (12/07, same-branch debt knife — the
    # K1/M2 precedent applies again): 8 EXTRA removed lines, every one a
    # BYTE-IDENTICAL RELOCATION out of steps.py, never a behavior edit
    # (DEBT.md pools 2+4): (a) the check_grammars import join gains the
    # TEST_OBSERVED_PATTERN reference (old tail line removed); (b) the
    # design §5.3 hints-plane runner literal MOVED VERBATIM to the one
    # global policy module (3 old comment lines + 1 code line + the
    # blank-line reflow they travel with, replaced by the reference-
    # compiling block); (c) the derive_step_layers guard widened dict ->
    # Mapping to receive the §20 frozen view from the now-derived
    # registry bridge (pool 2). ANY OTHER removed line reddens.
    # DECLARED AMENDMENT v0.0.10 M8 (12/07, same-branch runner-vocabulary
    # knife — the K1/M2/M7 precedent applies again): 4 EXTRA removed
    # lines, all in the tier-3 corpus plumbing, every one behavior-
    # neutral on ordinary commands (proven: the wire golden BEFORE@7f6e73e
    # x2 == AFTER x2 over the unchanged corpus, docs/evidence/v010-m8/
    # golden/): (a) the check_grammars import join gains the
    # CORPUS_SEAM reference (old wrapping line removed); (b) the
    # _grammar_promotes docstring tail line joins its M8 costume-gate
    # paragraph (pure comment); (c) the corpus one-liner splits so the
    # masked-command VIEW can be composed alongside the UNCHANGED raw
    # corpus the failure guard still scans; (d) the row search targets
    # the masked view (the raw corpus variable it replaces survives
    # for the guard — steps._grammar_promotes reads only registry
    # data, zero runner vocabulary enters these lines, pinned by
    # test_grammar_law_code_holds_no_tool_names' M8 name list). ANY
    # OTHER removed line reddens.
    # DECLARED AMENDMENT v0.0.11 A4 (12/08, same-branch sequences-engine
    # knife — the K1/M2/M7/M8 precedent applies again): the X1 RETIREMENT
    # deletes the imperative red->green chain law from this file (the
    # same_w/similar/cross ladder + the artifact between scan + the
    # green-only/no-pair arms, steps.py:1108-1170 as it stood at the
    # v0.0.11 A3 seam), the chain-only scan helper _code_artifacts and
    # its two call-site temporaries (artifacts, failed_pool). Every
    # removed line is retired-not-forked: the law now runs as the ONE
    # built-in declarative row in argus/sequences.py and the wire field
    # is a pure alias-map projection of the engine output (rev3 §2.4) —
    # byte-identical on both pin faces (golden 44/44 + the v0071
    # real-chain tables, proven in tests/test_v011_e1_sequences.py +
    # the G-golden dump diff). ANY OTHER removed line reddens.
    assert minus == [
        '-                             FAILURE_SUMMARY_RE, GIT_COMMIT_PROBE,',
        '-                             NOT_OBSERVED_BASIS)',
        '-           "SELF_REPORT_RE", "derive_sdd_evidence"]',
        '-',
        '-# design §5.3, verbatim — the verification-hint regexes (single source of',
        '-# truth; tests pin the pattern strings). Scanned against RAW FULL TEXT',
        "-# (never an excerpt — the caps are this pipeline's registered false-negative",
        '-    "test-observed": re.compile(r"pytest|npm (run )?test|cargo test|vitest|jest"),',
        '-    the knowledge lives in the table."""',
        '-              + "\\n" + "\\n".join(_twin_strings(twin)))',
        '-            hit = re.search(row["pattern"], corpus)',
        '-def _code_artifacts(evs, root):',
        '-    """Artifact events whose path looks like code — the chain\'s change',
        '-    evidence carrier. (path, seq, event_id, worker) tuples, seq order."""',
        '-    out = []',
        '-    for ev in _seq_sorted(evs):',
        '-        if ev["kind"] != "artifact":',
        '-            continue',
        '-        path = (ev.get("payload") or {}).get("path")',
        '-        if isinstance(path, str) and path and _CODE_EXT_RE.search(path):',
        '-            out.append({"path": path, "seq": ev["seq"],',
        '-                        "event_id": ev["event_id"],',
        '-                        "worker": str(ev["trace"].get("worker_id") or root)})',
        '-    return out',
        '-',
        '-',
        '-    if steps_view is None or not isinstance(skill_steps, dict):',
        '-def derive_verifications(events, raw_sweep, meta_sweep):',
        '-    artifacts = _code_artifacts(evs, root)',
        '-    failed_pool = [o for o in occurrences if o["verdict"] == "failed"]',
        '-        tdd = {"cycle": "none", "red": None, "green": None,',
        '-               "strength": "confirmed"}',
        '-        links_artifacts = []',
        '-        if status_occ is not None and status_occ["verdict"] == "passed":',
        '-            green = status_occ',
        '-            same_w = [o for o in occs if o["verdict"] == "failed"',
        '-                      and o["worker"] == green["worker"]',
        '-                      and o["seq"] < green["seq"]]',
        '-            similar = []',
        '-            if not same_w:',
        '-                g_tokens = _target_tokens(cmd)',
        '-                similar = [o for o in failed_pool',
        '-                           if o["worker"] == green["worker"]',
        '-                           and o["seq"] < green["seq"]',
        '-                           and not any(o is x for x in occs)',
        '-                           and g_tokens',
        '-                           and g_tokens & _target_tokens(o["command"])]',
        '-            cross = [] if (same_w or similar) else [',
        '-                o for o in failed_pool',
        '-                if o["seq"] < green["seq"]',
        '-                and (o["command"] == cmd',
        '-                     or (_target_tokens(cmd)',
        '-                         & _target_tokens(o["command"])))]',
        '-            red = max(same_w or similar or cross, key=lambda o: o["seq"]) \\',
        '-                if (same_w or similar or cross) else None',
        '-            if red is None:',
        '-                tdd = {"cycle": "green-only", "red": None,',
        '-                       "green": green["verdict_event"],',
        '-                       "strength": "confirmed"}',
        '-            else:',
        '-                between = [a for a in artifacts',
        '-                           if red["seq"] < a["seq"] < green["seq"]]',
        '-                same_stream = red["worker"] == green["worker"]',
        '-                if between and same_stream:',
        '-                    # chain complete; equality confirmed, similarity inferred',
        '-                    cycle = "red-green"',
        '-                    strength = "confirmed" if red in same_w else "inferred"',
        '-                else:',
        '-                    # chain broken (no change evidence, or a foreign worker):',
        '-                    # never a red-green claim — incomplete + inferred',
        '-                    cycle = "red-green-incomplete"',
        '-                    strength = "inferred"',
        '-                if between:',
        '-                    links_artifacts = [',
        '-                        {"event_id": a["event_id"], "path": a["path"],',
        '-                         "strength": "inferred"} for a in between]',
        '-                tdd = {"cycle": cycle, "red": red["verdict_event"],',
        '-                       "green": green["verdict_event"],',
        '-                       "strength": strength}',
        '-                if cycle != "red-green" and mixed:',
        '-                    status = "partial"',
        '-        elif status_occ is not None and status_occ["verdict"] == "failed":',
        '-            tdd["red"] = status_occ["verdict_event"]',
        '-def derive_sdd_evidence(events, raw_sweep, meta_sweep):',
        '-                script = _ev.script_of_command(cmd)',
        '-                        "task_n": _ev.script_task_n(cmd, script),',
        '-                ap = _ev.classify_append(cmd)',
        '-                    for hit in _ev.matched_ledger_lines(cmd):',
        '-            row = next((r for r in _ev.WRITE_CHANNELS if r["tool"] == name),',
        '-                       None)',
        '-                    and _ev.SDD_CONTRACT_PATH_RE.search(path)):',
        '-            for hit in _ev.matched_ledger_lines(content):',
        '-        for hit in _ev.matched_claims(_message_text(ev, twin_of(ev))):',
        '-    # (EVIDENCE_METHODOLOGIES, applied by the caller) is what keeps a',
        '-    # run outside the evidence-grammar roster from ever paying this',
        '-    # face — inside a recognized run, prose-only claims DO render,'
    ], minus


def test_register_documents_the_dependency_instrumentation_gap():
    """§2.1: the dependency gap + its smallest additive proposal must be
    DOCUMENTED (semantic-pipeline §16), never fabricated in code."""
    text = (ROOT / "contracts" / "semantic-pipeline.md").read_text()
    sec16 = text.split("## 16.")[-1]
    assert "depends_on" in sec16 and "v-next" in sec16
    # and the derivation really fabricates nothing: the field name appears
    # NOWHERE in the shipped executable code (docstrings quote the law).
    assert "depends_on" not in _code_only(ROOT / "argus" / "tasks.py")
    assert "depends_on" not in _code_only(ROOT / "argus" / "backend" /
                                          "query.py")