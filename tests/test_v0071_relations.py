"""v0.0.7.1 Task 3 — graded relations + step-level projection + links.step
landing (design C3/R11 + C9, rulings R14'/R15; owner brief §1/§4, Review
Focus 4 反時間猜測).

Every relation edge is graded BY ITS CARRIER:
  confirmed == 明確 ID / parent-child session / source event / verifiable
  reference (raw_ref, path-occurrence, tool_call_id);
  inferred  == same path, temporal proximity, name similarity — the
  `basis` string states the heuristic verbatim, and every grade table
  below has a mutation-killable pairing (same fixture, carrier removed ->
  the strength flips or the edge disappears).

The step layer rides the SKILL_STEPS descriptor through the registry
crossing; statuses are EVENT-derived ONLY — `done` additionally requires
>=1 observed evidence event for EVERY cited class of the row (marker
數量 != 完成數); non-observable rows are unobserved, never invented.

SYNTHETIC fixtures only (door-shaped ingest; no real data)."""
import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from argus import steps
from argus.backend.app import create_app
from argus.events import new_event_id
from argus.backend.ingest import ingest_events
from argus.backend.query import (_land_verification_steps,
                                 _verification_step_spans)
from argus.backend.storage import Store

REPO = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((REPO / "contracts" / "argus.openapi.yaml").read_text())
TS = "2026-05-01T00:00:%02d+00:00"

EDGE_FIELDS = {"kind", "a_type", "a_id", "b_type", "b_id", "strength",
               "basis"}
KINDS = {"delegation", "produced", "verified-by", "candidate"}


def validate(name, payload):
    import jsonschema
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def client(store):
    with TestClient(create_app(store, None)) as c:
        yield c


def _ev(run, seq, kind, payload, *, worker=None, parent=None, ts=None,
        metadata=None, live=False):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    if parent is not None:
        trace["parent_worker_id"] = parent
    ev = {"event_id": eid, "occurred_at": ts or (TS % seq),
          "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                     "native_type": "message",
                     "raw_ref": (f"raw://live/{eid}" if live
                                 else f"raw://h/{eid}")},
          "trace": trace, "seq": seq, "kind": kind, "payload": payload}
    if metadata is not None:
        ev["metadata"] = metadata
    return ev


def _ingest(client, store, run, events, twins=None):
    body = {"events": events, "origin": "historical_import"}
    if twins:
        body["_raw_twins"] = twins
    status, out = ingest_events(store, body)
    assert status == 200, out
    return client.get(f"/api/v1/runs/{run}").json()


def _edges(detail, kind=None):
    rels = detail.get("relations", [])
    return [e for e in rels if kind is None or e["kind"] == kind]


def _shape_pins(detail):
    """Universal grading-table discipline every edge obeys."""
    for e in _edges(detail):
        assert set(e) == EDGE_FIELDS
        assert e["kind"] in KINDS
        assert e["a_type"] in ("run", "worker", "tool_call", "activity",
                               "artifact", "verification")
        assert e["b_type"] in ("run", "worker", "tool_call", "activity",
                               "artifact", "verification")
        assert e["strength"] in ("confirmed", "inferred")
        assert isinstance(e["basis"], str) and e["basis"]
    for r in detail.get("verifications", []):
        for link in r["links"]["artifacts"]:
            kinds = _edges(detail, "verified-by")
            assert any(x["a_id"] == r["id"] and x["b_id"] == link["event_id"]
                       and x["strength"] == link["strength"] for x in kinds)


# ==================================================== pure step-layer pins

def _pure_marker_stream(tmp_run):
    """Markers-only rail: skill_view calls carrying the fingerprint
    markers, run finished — the 數量!=完成數 proving ground."""
    def call(seq, skill):
        return _ev(tmp_run, seq, "tool_call", {
            "name": "skill_view",
            "args_excerpt": json.dumps({"skill": f"superpowers:{skill}"})})
    evs = [call(0, "brainstorming"), call(1, "receiving-code-review")]
    evs.append(_ev(tmp_run, 2, "run_status", {"status": "done"}))
    return evs


def _markers(evs):
    # markers by the real fingerprint channel over the default twins
    import re
    pat = re.compile(r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*")
    return {ev["event_id"]: pat.findall(
        json.dumps(ev.get("payload", {}))) for ev in evs}


def _workflow():
    from argus.adapters.superpowers import WORKFLOW
    return WORKFLOW


def test_markers_only_rail_never_marks_steps_done():
    """The core anti-fabrication pin: a run whose ONLY superpowers
    evidence is two invocation markers derives NO step with status done
    — unobserved or unknown, every one. marker/fingerprint 數量 !=
    完成數 (brief §1, 措辭法)."""
    from argus.adapters import superpowers as sp
    evs = _pure_marker_stream("pm")
    mk = _markers(evs)
    view = steps.derive_steps(evs, mk, _workflow())
    ext = steps.derive_step_layers(evs, view, sp.SKILL_STEPS, mk)
    rows = [s for ph in ext["phases"] for s in ph["steps"]]
    assert rows, "descriptor rows render even on a markers-only rail"
    assert all(r["status"] != "done" for r in rows), \
        [r for r in rows if r["status"] == "done"]
    # the non-observable descriptor rows (observable: False) are the
    # UNOBSERVED display state — never invented, never unknown:
    nonobs = {st["step_id"] for rows_ in sp.SKILL_STEPS.values()
              for st in rows_ if not st["observable"]}
    for r in rows:
        if r["step_id"] in nonobs:
            assert r["status"] == "unobserved" and r["evidence"] == []


def test_step_done_requires_class_evidence():
    """done == run ended + owners done + >=1 evidence event for EVERY
    cited class. brainstorming:2 cites the artifact class — with an
    artifact event inside the window it lands `done`; strip the artifact
    (mutation pairing) and it drops back to unobserved/unknown — the
    owner-status alone NEVER carries a step."""
    from argus.adapters import superpowers as sp

    def build(with_artifact):
        evs = [_ev("sd", 0, "run_started", {"title": "t"})]
        evs.append(_ev("sd", 1, "tool_call", {
            "name": "skill_view",
            "args_excerpt": json.dumps(
                {"skill": "superpowers:brainstorming"})}))
        if with_artifact:
            evs.append(_ev("sd", 2, "artifact",
                           {"path": "/design.md", "artifact_kind": "file"}))
        evs.append(_ev("sd", 3, "run_status", {"status": "done"}))
        return evs

    evs = build(True)
    mk = _markers(evs)
    view = steps.derive_steps(evs, mk, _workflow())
    rows = {r["step_id"]: r for ph in steps.derive_step_layers(
        evs, view, sp.SKILL_STEPS, mk)["phases"] for r in ph["steps"]}
    assert rows["brainstorming:2"]["status"] == "done"
    assert rows["brainstorming:2"]["evidence"], "cites the artifact event"

    evs2 = build(False)
    mk2 = _markers(evs2)
    view2 = steps.derive_steps(evs2, mk2, _workflow())
    rows2 = {r["step_id"]: r for ph in steps.derive_step_layers(
        evs2, view2, sp.SKILL_STEPS, mk2)["phases"] for r in ph["steps"]}
    assert rows2["brainstorming:2"]["status"] != "done"
    assert rows2["brainstorming:2"]["status"] == "unobserved"


def test_step_status_law_owners():
    """running/failed ride the owner fold (§5.2 law mirrored): an
    UNANSWERED in-flight window with the worker running reads running,
    NOT done, even with class evidence present."""
    from argus.adapters import superpowers as sp
    evs = [
        _ev("ss", 0, "run_started", {"title": "t"}),
        _ev("ss", 1, "tool_call", {"name": "skill_view",
                                   "args_excerpt": json.dumps(
                                       {"skill": "superpowers:"
                                                "receiving-code-review"})},
            worker="ssw"),
        _ev("ss", 2, "message", {"role": "user", "text": "feedback"},
            worker="ssw"),
        _ev("ss", 3, "worker_status", {"status": "running"}, worker="ssw"),
    ]
    mk = _markers(evs)
    view = steps.derive_steps(evs, mk, _workflow())
    rows = {r["step_id"]: r for ph in steps.derive_step_layers(
        evs, view, sp.SKILL_STEPS, mk)["phases"] for r in ph["steps"]}
    assert rows["receiving-code-review:5"]["status"] == "running"
    assert rows["receiving-code-review:1"]["status"] == "unobserved"
    assert rows["receiving-code-review:1"]["evidence"] == []


def test_nested_shape_byte_compat_vs_v006_pure_layers():
    """Additive-only PROOF: strip the nested `steps` keys from the
    expanded view and what remains is the derive_steps output itself,
    key-for-key — the v0.0.6 stage-row shape is byte-compatible, and
    order_notes never moved."""
    from argus.adapters import superpowers as sp
    evs = _pure_marker_stream("bc")
    mk = _markers(evs)
    base = steps.derive_steps(evs, mk, _workflow())
    ext = steps.derive_step_layers(evs, base, sp.SKILL_STEPS, mk)
    assert set(ext) == set(base)
    stripped = {k: v for k, v in ext.items() if k != "phases"}
    assert stripped == {k: v for k, v in base.items() if k != "phases"}
    for old, new in zip(base["phases"], ext["phases"]):
        assert set(new) == set(old) | {"steps"}
        assert {k: v for k, v in new.items() if k != "steps"} == old


# ============================================================ wire: grades


def test_delegation_grades_and_mutation_pairing(client, store):
    """confirmed arm: worker events carry trace.parent_worker_id AND the
    spawn names the session pair in metadata; the delegate_task call
    itself has NO shared id with the child -> its edge is the INFERRED
    name-FIFO arm with the basis string. Mutation pairing beside: the
    SAME rail without any carrier on the spawn flips that edge to
    inferred."""
    def rail(run, *, parent=True, spawn_meta=True):
        trace_kw = {"parent": run if parent else None}
        meta = ({"parent_session_id": run, "child_session_id": run + "c"}
                if spawn_meta else None)
        return [
            _ev(run, 0, "run_started", {"title": "t"}),
            _ev(run, 1, "tool_call", {"name": "delegate_task",
                                      "args_excerpt": '{"tasks": []}'}),
            _ev(run, 2, "worker_spawned", {"goal_excerpt": "child work"},
                worker=run + "c", metadata=meta, **trace_kw),
            _ev(run, 3, "tool_call", {"name": "terminal",
                                      "args_excerpt": '{"command": '
                                      '"pytest -q"}'},
                worker=run + "c", **trace_kw),
            _ev(run, 4, "run_status", {"status": "done"}),
        ]

    detail = _ingest(client, store, "dgv", rail("dgv"))
    validate("RunDetail", detail)
    _shape_pins(detail)
    deleg = _edges(detail, "delegation")
    run_worker = [e for e in deleg if e["a_type"] == "run"]
    assert run_worker and run_worker[0]["strength"] == "confirmed"
    assert "parent_worker_id" in run_worker[0]["basis"]
    spawn_edge = [e for e in deleg if e["a_type"] == "activity"]
    assert len(spawn_edge) == 1 and spawn_edge[0]["strength"] == "confirmed"
    fifo = [e for e in deleg if e["a_type"] == "tool_call"]
    assert len(fifo) == 1 and fifo[0]["strength"] == "inferred"
    assert "FIFO" in fifo[0]["basis"]

    # mutation pairing: strip the spawn's carriers -> THAT edge flips
    detail2 = _ingest(client, store, "dgw",
                      rail("dgw", parent=False, spawn_meta=False))
    spawn2 = [e for e in _edges(detail2, "delegation")
              if e["a_type"] == "activity"]
    assert len(spawn2) == 1 and spawn2[0]["strength"] == "inferred"
    assert "anti-temporal-guessing" in spawn2[0]["basis"]


def test_delegation_worker_identity_arm(client, store):
    """缺 child session honesty: a worker stream with NO spawn event at
    all still joins the run (run_id+worker_id ride the SAME events —
    solid), while the spawn ACTIVITY stays unobserved (no activity edge
    is invented)."""
    events = [
        _ev("wi", 0, "run_started", {"title": "t"}),
        _ev("wi", 1, "tool_call", {"name": "terminal",
                                   "args_excerpt": '{"command": "ls"}'},
            worker="wi-c"),
        _ev("wi", 2, "run_status", {"status": "done"}),
    ]
    detail = _ingest(client, store, "wi", events)
    validate("RunDetail", detail)
    deleg = _edges(detail, "delegation")
    assert len(deleg) == 1
    assert deleg[0]["a_type"] == "run" and deleg[0]["b_id"] == "wi-c"
    assert deleg[0]["strength"] == "confirmed"
    assert "worker identity" in deleg[0]["basis"]


def test_produced_lanes_graded(client, store):
    """lane 1 (path DECLARED in the call excerpt) == confirmed; lane 3
    (live-arm batch adjacency) == inferred. Mutation pairing: same rail,
    declared -> truncated-opaque flips the grade."""
    def rail(run, declare):
        call_args = (json.dumps({"path": "/out.md", "content": "x"})
                     if declare else '{"path": "/out.md", "cont')
        return [
            _ev(run, 0, "run_started", {"title": "t"}),
            _ev(run, 1, "tool_call", {"name": "write_file",
                                      "args_excerpt": call_args}, live=True),
            _ev(run, 2, "artifact", {"path": "/out.md",
                                     "artifact_kind": "file"}, live=True),
            _ev(run, 3, "tool_result", {"name": "write_file", "ok": True},
                live=True),
            _ev(run, 4, "run_status", {"status": "done"}),
        ]

    def ingest_two_arm(run, events):
        """R-H door: one batch is one dataset. The rail spans both arms
        (h-boundary rows + live-arm tool rows), so it ships as TWO batches
        onto the same run's disjoint seq slots — an out-of-order backfill,
        legal per ingest §Re-import policy."""
        h = [e for e in events
             if not e["source"]["raw_ref"].startswith("raw://live/")]
        live = [e for e in events if e not in h]
        for batch in (h, live):
            status, out = ingest_events(
                store, {"events": batch, "origin": "historical_import"})
            assert status == 200, out
        return client.get(f"/api/v1/runs/{run}").json()

    detail = ingest_two_arm("pr1", rail("pr1", True))
    validate("RunDetail", detail)
    produced = _edges(detail, "produced")
    assert len(produced) == 1
    assert produced[0]["strength"] == "confirmed"
    assert "args_excerpt" in produced[0]["basis"]
    assert produced[0]["a_type"] == "tool_call"
    assert produced[0]["b_type"] == "artifact"

    detail2 = ingest_two_arm("pr2", rail("pr2", False))
    produced2 = _edges(detail2, "produced")
    assert len(produced2) == 1
    assert produced2[0]["strength"] == "inferred"
    assert "adjacency" in produced2[0]["basis"]


def test_verified_by_carries_link_strength_with_mutation_pairing(
        client, store):
    """RED -> artifact -> GREEN (same worker, same target): the T2 chain
    links LAND as verified-by edges, strength carried through from
    links.artifacts. Mutation pairing: drop the artifact from the middle
    -> links.artifacts empties -> the verified-by edge disappears (only
    a temporal candidate may stand — and it says candidate)."""
    def rail(run, with_change):
        evs = [_ev(run, 0, "run_started", {"title": "t"}),
               _ev(run, 1, "tool_call", {"name": "terminal",
                                         "args_excerpt": json.dumps(
                                             {"command": "pytest -q"})}),
               _ev(run, 2, "tool_result", {"name": "terminal", "ok": True,
                                           "text_excerpt": "1 failed"})]
        if with_change:
            evs.append(_ev(run, 3, "artifact",
                           {"path": "src/calc.py", "artifact_kind": "file"}))
        evs += [
            _ev(run, 4 if with_change else 3, "tool_call",
                {"name": "terminal", "args_excerpt": json.dumps(
                    {"command": "pytest -q"})}),
            _ev(run, 5 if with_change else 4, "tool_result",
                {"name": "terminal", "ok": True,
                 "text_excerpt": "1 passed"}),
            _ev(run, 6 if with_change else 5, "run_status",
                {"status": "done"})]
        return evs

    events = rail("vb1", True)
    twins = [_twin_of_receipt(e) for e in events]
    for t, e in zip(twins, events):
        if e["seq"] == 2:      # the RED result twin carries exit_code 1
            t["raw"]["payload"] = {"role": "tool",
                                   "content": json.dumps(
                                       {"output": "1 failed",
                                        "exit_code": 1, "error": None})}
    detail = _ingest(client, store, "vb1", events, twins)
    validate("RunDetail", detail)
    vb = _edges(detail, "verified-by")
    assert len(vb) == 1
    assert vb[0]["strength"] == "inferred"        # positional, carried
    assert "carried through" in vb[0]["basis"]
    _shape_pins(detail)

    events2 = rail("vb2", False)
    detail2 = _ingest(client, store, "vb2", events2)
    assert _edges(detail2, "verified-by") == []


def _twin_of_receipt(ev):
    return {"ref": ev["source"]["raw_ref"],
            "raw": {"raw_id": ev["source"]["raw_ref"],
                    "received_at": "2026-12-03T00:00:00+00:00",
                    "dataset_id": "h", "runtime": "hermes",
                    "native_id": ev["event_id"][:8],
                    "payload": ev}}


def test_candidate_edges_are_inferred_only(client, store):
    """同 path similarity (green-only test command naming a written file)
    and temporal proximity BOTH land candidate/inferred — the grading
    law's floor: similarity/proximity never build anything stronger,
    whatever else the run looks like."""
    events = [
        _ev("cd", 0, "run_started", {"title": "t"}),
        _ev("cd", 1, "artifact", {"path": "/repo/tests/test_a.py",
                                  "artifact_kind": "file"}),
        _ev("cd", 2, "tool_call", {"name": "terminal",
                                   "args_excerpt": json.dumps(
                                       {"command": "pytest -q "
                                        "/repo/tests/test_a.py"})}),
        _ev("cd", 3, "tool_result", {"name": "terminal", "ok": True,
                                     "text_excerpt": "3 passed"}),
        _ev("cd", 4, "run_status", {"status": "done"}),
    ]
    twins = [_twin_of_receipt(e) for e in events]
    twins[3]["raw"]["payload"] = {"role": "tool",
                                  "content": json.dumps(
                                      {"output": "3 passed",
                                       "exit_code": 0, "error": None})}
    detail = _ingest(client, store, "cd", events, twins)
    validate("RunDetail", detail)
    cand = _edges(detail, "candidate")
    assert cand, "path-named in the command -> candidate edge"
    assert all(e["strength"] == "inferred" for e in cand)
    assert all("candidate" in e["basis"] for e in cand)
    # proximity leg: same artifact path OUTSIDE the command, within the
    # registered window -> still candidate/inferred (basis names 時間接近)
    events2 = [
        _ev("cp", 0, "run_started", {"title": "t"}),
        _ev("cp", 1, "tool_call", {"name": "terminal",
                                   "args_excerpt": json.dumps(
                                       {"command": "pytest -q"})}),
        _ev("cp", 2, "artifact", {"path": "/repo/zeta.py",
                                  "artifact_kind": "file"}),
        _ev("cp", 3, "tool_result", {"name": "terminal", "ok": True,
                                     "text_excerpt": "9 passed"}),
        _ev("cp", 4, "run_status", {"status": "done"}),
    ]
    twins2 = [_twin_of_receipt(e) for e in events2]
    twins2[3]["raw"]["payload"] = {"role": "tool",
                                   "content": json.dumps(
                                       {"output": "9 passed",
                                        "exit_code": 0, "error": None})}
    detail2 = _ingest(client, store, "cp", events2, twins2)
    prox = [e for e in _edges(detail2, "candidate")]
    assert prox and all("temporal proximity" in e["basis"] or "command names"
                        in e["basis"] for e in prox)
    assert all(e["strength"] == "inferred" for e in prox)


def test_relations_absent_when_nothing_derives(client, store):
    """iron law 2: a plain message-only run ships NO relations key —
    never [], never null."""
    events = [_ev("rn", 0, "run_started", {"title": "t"}),
              _ev("rn", 1, "message", {"role": "assistant",
                                       "text": "hello"}),
              _ev("rn", 2, "run_status", {"status": "done"})]
    detail = _ingest(client, store, "rn", events)
    assert "relations" not in detail


def test_relations_ordering_deterministic(client, store):
    detail = _ingest(client, store, "dt", [
        _ev("dt", 0, "run_started", {"title": "t"}),
        _ev("dt", 1, "tool_call", {"name": "delegate_task",
                                   "args_excerpt": "{}"}),
        _ev("dt", 2, "worker_spawned", {"goal_excerpt": "sub"},
            worker="dtc"),
        _ev("dt", 3, "tool_call", {"name": "write_file",
                                   "args_excerpt": json.dumps(
                                       {"path": "/a.md", "content": "x"})}),
        _ev("dt", 4, "artifact", {"path": "/a.md", "artifact_kind": "file"}),
        _ev("dt", 5, "run_status", {"status": "done"}),
    ])
    kinds = [e["kind"] for e in _edges(detail)]
    assert kinds == sorted(kinds, key=["delegation", "produced",
                                       "verified-by", "candidate"].index)
    again = client.get("/api/v1/runs/dt").json()
    assert json.dumps(_edges(again)) == json.dumps(_edges(detail))


# ============================================== links.step landing (T2->T3)


def test_links_step_lands_on_span_membership(client, store):
    """A verification whose evidence ts falls INSIDE a rendered step's
    evidence span claims that step_id; the derivation never guesses a
    step for evidence outside every span (null case beside)."""
    events = [
        _ev("ls", 0, "run_started", {"title": "t"}),
        _ev("ls", 1, "tool_call", {"name": "skill_view",
                                   "args_excerpt": json.dumps(
                                       {"skill": "superpowers:"
                                        "executing-plans"})}),
        _ev("ls", 2, "tool_call", {"name": "terminal",
                                   "args_excerpt": json.dumps(
                                       {"command": "pytest -q"})}),
        _ev("ls", 3, "tool_result", {"name": "terminal", "ok": True,
                                     "text_excerpt": "4 passed"}),
        _ev("ls", 4, "run_status", {"status": "done"}),
    ]
    twins = [_twin_of_receipt(e) for e in events]
    twins[3]["raw"]["payload"] = {"role": "tool",
                                  "content": json.dumps(
                                      {"output": "4 passed",
                                       "exit_code": 0, "error": None})}
    detail = _ingest(client, store, "ls", events, twins)
    validate("RunDetail", detail)
    step_ids = {st["step_id"] for ph in detail["steps"]["phases"]
                for st in ph["steps"]}
    rec = detail["verifications"][0]
    assert rec["links"]["step"] in step_ids, "landed on a rendered step"
    # the landing is SPAN-TRUE: recompute membership from the shipped
    # views (never a fixture-guessed id)
    spans = _verification_step_spans(detail["steps"], events_canonical(
        store, "ls"))
    ts_rec = min(e["ts"] for e in rec["evidence"] if e["ts"])
    hits = [sid for sid, s, e in spans if s <= ts_rec <= e]
    assert rec["links"]["step"] in hits


def events_canonical(store, run):
    return store.canonical_by_run(run, limit=500)


def test_links_step_null_when_no_span_contains(client, store):
    """null stays HONEST: a test run far outside every step window (no
    descriptor at all -> no steps view) never lands a step."""
    events = [
        _ev("nn", 0, "run_started", {"title": "t"}),
        _ev("nn", 1, "tool_call", {"name": "terminal",
                                   "args_excerpt": json.dumps(
                                       {"command": "pytest -q"})}),
        _ev("nn", 2, "tool_result", {"name": "terminal", "ok": True,
                                     "text_excerpt": "4 passed"}),
        _ev("nn", 3, "run_status", {"status": "done"}),
    ]
    twins = [_twin_of_receipt(e) for e in events]
    twins[2]["raw"]["payload"] = {"role": "tool",
                                  "content": json.dumps(
                                      {"output": "4 passed",
                                       "exit_code": 0, "error": None})}
    detail = _ingest(client, store, "nn", events, twins)
    assert "steps" not in detail                    # unrecognized rail
    assert detail["verifications"][0]["links"]["step"] is None


def test_landing_helper_pure_semantics():
    """Pure-function pins (RULING: first containing span BY START ORDER,
    ties by sorted step_id — independent of caller enumeration/dict
    order); unparseable clocks never match."""
    spans = [("a:1", "2026-05-01T00:00:00+00:00", "2026-05-01T00:00:02+00:00"),
             ("b:2", "2026-05-01T00:00:02+00:00", "2026-05-01T00:00:05+00:00")]
    rec = {"links": {"step": None, "artifacts": []},
           "evidence": [{"ts": "2026-05-01T00:00:03+00:00"},
                        {"ts": "2026-05-01T00:00:01+00:00"}]}
    _land_verification_steps([rec], spans)
    assert rec["links"]["step"] == "a:1"   # RULING (F-T3-R4 comment fix;
    # the old "rail order decides" line contradicted the docstring): both
    # spans contain an evidence ts (b:2 the FIRST-listed ts 00:03, a:1 the
    # second 00:01) — the winner is the span FIRST BY START ORDER (a:1
    # starts 00:00:00 < b:2's 00:00:02), ties by sorted step_id, NOT the
    # holder of the earliest hit in evidence-arrival order.
    rec2 = {"links": {"step": None, "artifacts": []},
            "evidence": [{"ts": "2026-05-01T09:00:00+00:00"}]}
    _land_verification_steps([rec2], spans)
    assert rec2["links"]["step"] is None
    rec3 = {"links": {"step": None, "artifacts": []}, "evidence": [{"ts": None}]}
    _land_verification_steps([rec3], spans)
    assert rec3["links"]["step"] is None


# ==================================================== migration nails DoD7


def test_v007_artifacts_and_raw_hop_unchanged(client, store):
    """DoD7 遷移釘: the v0.0.7 artifacts roll-up keeps its exact shape
    (occurrence keys, raw hop on its own events) ALONGSIDE the new
    relations — additive-only or this dies."""
    events = [
        _ev("mg", 0, "run_started", {"title": "t"}),
        _ev("mg", 1, "tool_call", {"name": "write_file",
                                   "args_excerpt": json.dumps(
                                       {"path": "/m.md",
                                        "content": "hi"})}),
        _ev("mg", 2, "artifact", {"path": "/m.md", "artifact_kind": "file"}),
        _ev("mg", 3, "run_status", {"status": "done"}),
    ]
    detail = _ingest(client, store, "mg", events)
    occ = detail["artifacts"][0]["occurrences"][0]
    assert set(occ) == {"event_id", "seq", "occurred_at", "worker_id", "ok",
                        "call_name", "stage"}
    assert occ["call_name"] == "write_file"
    hops = {e["source"]["raw_ref"] for e in store.canonical_by_run("mg")}
    assert all(h.startswith("raw://") for h in hops)   # raw hop 保鮮
    produced = _edges(detail, "produced")
    assert produced and produced[0]["b_id"] == occ["event_id"]
