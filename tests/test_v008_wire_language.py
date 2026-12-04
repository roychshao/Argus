"""v0.0.8 T3 — rendered wire surface is English (design §1.2, ruling 2A).

Pins the LANGUAGE of backend-PRODUCED on-the-wire strings, not merely
their source code: the two honest-absence constants, the 52 SKILL_STEPS
descriptor titles, relations/verification `basis` strings rendered
through the REAL path (door-shaped ingest + TestClient), and the
absence-reason rendering discipline:

  * TOKEN_COST_ABSENT_REASON renders ONLY on the zero-usage leg
    (n_runs_with_usage == 0); a usage-carrying store ships the triplet
    WITHOUT the reason key — quoting the reason next to present data
    would be the present-but-stale lie the honesty law forbids.
  * demo/synthetic corpus zh is DATA (ruling 3A) — out of scan surface;
    so are run titles (user data, never backend copy).

CJK scan charset: Han (incl. ext-A) + CJK punctuation + fullwidth forms —
strictly wider than the brief's [一-龥] floor.
"""
import json
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from argus import steps
from argus.adapters import superpowers as sp
from argus.backend.app import create_app
from argus.backend.ingest import ingest_events
from argus.backend.query import TOKEN_COST_ABSENT_REASON
from argus.backend.storage import Store
from argus.check_grammars import NOT_OBSERVED_BASIS
from argus.events import new_event_id

REPO = Path(__file__).resolve().parents[1]
TS = "2026-05-01T00:00:%02d+00:00"
CJK = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff"
                 r"\uf900-\ufaff\uff00-\uffef]")


def no_cjk(value, where):
    assert not CJK.search(value), f"{where} still carries zh: {value!r}"


# ------------------------------------------------------------ constants

def test_absence_constants_are_english_with_pinned_wording():
    assert NOT_OBSERVED_BASIS == \
        "Command finished normally; outcome not observed."
    assert TOKEN_COST_ABSENT_REASON == \
        "Not provided by source (event contract carries no token fields)."


def test_skill_steps_descriptor_strings_are_english():
    no_cjk(sp.SKILL_STEPS_PROVENANCE, "SKILL_STEPS_PROVENANCE")
    n = 0
    for rows in sp.SKILL_STEPS.values():
        for st in rows:
            no_cjk(st["title"], st["step_id"])
            n += 1
    assert n == 52


# ------------------------------------------------------------ wire harness

@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def client(store):
    with TestClient(create_app(store, None)) as c:
        yield c


def _ev(run, seq, kind, payload, *, worker=None, parent=None, metadata=None,
        live=False):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    if parent is not None:
        trace["parent_worker_id"] = parent
    ev = {"event_id": eid, "occurred_at": TS % seq, "seq": seq,
          "kind": kind, "payload": payload, "trace": trace,
          "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                     "native_type": "message",
                     "raw_ref": (f"raw://live/{eid}" if live
                                else f"raw://h/{eid}")}}
    if metadata is not None:
        ev["metadata"] = metadata
    return ev


def _twin_of(ev):
    return {"ref": ev["source"]["raw_ref"],
            "raw": {"raw_id": ev["source"]["raw_ref"],
                    "received_at": "2026-12-03T00:00:00+00:00",
                    "dataset_id": "h", "runtime": "hermes",
                    "native_id": ev["event_id"][:8], "payload": ev}}


def _ingest(client, store, run, events, twins=None):
    body = {"events": events, "origin": "historical_import"}
    if twins:
        body["_raw_twins"] = twins
    status, out = ingest_events(store, body)
    assert status == 200, out
    return client.get(f"/api/v1/runs/{run}").json()


# ------------------------------------------------- rendered relations legs

def test_rendered_relations_basis_english_all_arms(client, store):
    """Every relations arm whose basis carried a zh fragment: the
    name-FIFO spawn flip (anti-temporal-guessing), the worker-identity
    arm (missing child session), produced lane 3 adjacency (temporal
    proximity), and the candidate similarity/proximity legs."""
    # delegation rail WITHOUT any carrier on the spawn -> the inferred
    # activity edge carries the name-FIFO basis string.
    rail = [
        _ev("wl1", 0, "run_started", {"title": "t"}),
        _ev("wl1", 1, "tool_call", {"name": "delegate_task",
                                    "args_excerpt": '{"tasks": []}'}),
        _ev("wl1", 2, "worker_spawned", {"goal_excerpt": "child work"},
            worker="wl1c"),
        _ev("wl1", 3, "tool_call", {"name": "terminal",
                                    "args_excerpt": '{"command": '
                                    '"pytest -q"}'}, worker="wl1c"),
        _ev("wl1", 4, "run_status", {"status": "done"}),
    ]
    detail = _ingest(client, store, "wl1", rail)
    assert detail["relations"], "delegation edges derived"

    # worker-identity arm: worker stream, NO spawn event at all.
    events = [
        _ev("wl2", 0, "run_started", {"title": "t"}),
        _ev("wl2", 1, "tool_call", {"name": "terminal",
                                    "args_excerpt": '{"command": "ls"}'},
            worker="wl2-c"),
        _ev("wl2", 2, "run_status", {"status": "done"}),
    ]
    detail2 = _ingest(client, store, "wl2", events)
    wid_edges = [e for e in detail2["relations"]
                 if "worker identity" in e["basis"]]
    assert wid_edges, "worker-identity arm rendered"

    # produced lane 3: live-arm adjacency (truncated declared excerpt).
    events3 = [
        _ev("wl3", 0, "run_started", {"title": "t"}, live=True),
        _ev("wl3", 1, "tool_call", {"name": "write_file",
                                    "args_excerpt": '{"path": '
                                    '"/out.md", "cont'}, live=True),
        _ev("wl3", 2, "artifact", {"path": "/out.md",
                                   "artifact_kind": "file"}, live=True),
        _ev("wl3", 3, "tool_result", {"name": "write_file", "ok": True},
            live=True),
        _ev("wl3", 4, "run_status", {"status": "done"}, live=True),
    ]
    detail3 = _ingest(client, store, "wl3", events3)
    adjacency = [e for e in detail3["relations"]
                 if "adjacency" in e["basis"]]
    assert adjacency, "lane-3 adjacency arm rendered"

    # candidate legs, cd-shape (command NAMES the artifact path -> the
    # similarity basis) and cp-shape (path outside the command, inside
    # the registered window -> the proximity basis).
    events4 = [
        _ev("wl4", 0, "run_started", {"title": "t"}),
        _ev("wl4", 1, "artifact", {"path": "/repo/tests/test_a.py",
                                   "artifact_kind": "file"}),
        _ev("wl4", 2, "tool_call", {"name": "terminal",
                                    "args_excerpt": json.dumps(
                                        {"command": "pytest -q "
                                         "/repo/tests/test_a.py"})}),
        _ev("wl4", 3, "tool_result", {"name": "terminal", "ok": True,
                                      "text_excerpt": "3 passed"}),
        _ev("wl4", 4, "run_status", {"status": "done"}),
    ]
    twins4 = [_twin_of(e) for e in events4]
    twins4[3]["raw"]["payload"] = {"role": "tool",
                                   "content": json.dumps(
                                       {"output": "3 passed",
                                        "exit_code": 0, "error": None})}
    detail4 = _ingest(client, store, "wl4", events4, twins4)
    cand = [e for e in detail4["relations"] if e["kind"] == "candidate"]
    assert cand, "candidate similarity edge rendered"

    events5 = [
        _ev("wl5", 0, "run_started", {"title": "t"}),
        _ev("wl5", 1, "tool_call", {"name": "terminal",
                                    "args_excerpt": json.dumps(
                                        {"command": "pytest -q"})}),
        _ev("wl5", 2, "artifact", {"path": "/repo/zeta.py",
                                   "artifact_kind": "file"}),
        _ev("wl5", 3, "tool_result", {"name": "terminal", "ok": True,
                                      "text_excerpt": "9 passed"}),
        _ev("wl5", 4, "run_status", {"status": "done"}),
    ]
    twins5 = [_twin_of(e) for e in events5]
    twins5[3]["raw"]["payload"] = {"role": "tool",
                                   "content": json.dumps(
                                       {"output": "9 passed",
                                        "exit_code": 0, "error": None})}
    detail5 = _ingest(client, store, "wl5", events5, twins5)
    prox = [e for e in detail5["relations"] if e["kind"] == "candidate"]
    assert prox, "candidate proximity edge rendered"

    for d in (detail, detail2, detail3, detail4, detail5):
        for e in d.get("relations", []):
            no_cjk(e["basis"], f"relations[{e['kind']}] basis")


# ------------------------------------------------- rendered verification leg

def test_rendered_verification_basis_english(client, store):
    """R14' tier 3 rendered: exit-0 command with NO grammar-readable
    summary -> not_observed whose basis is the English constant."""
    events = [
        _ev("wb1", 0, "run_started", {"title": "t"}),
        _ev("wb1", 1, "tool_call", {"name": "terminal",
                                    "args_excerpt": json.dumps(
                                        {"command": "pytest -q"})}),
        _ev("wb1", 2, "tool_result", {"name": "terminal", "ok": True}),
        _ev("wb1", 3, "run_status", {"status": "done"}),
    ]
    twins = [_twin_of(e) for e in events]
    twins[2]["raw"]["payload"] = {"role": "tool",
                                  "content": json.dumps(
                                      {"output": "", "exit_code": 0,
                                       "error": None})}
    detail = _ingest(client, store, "wb1", events, twins)
    recs = detail.get("verifications", [])
    assert recs, "verification record rendered"
    nb = [r for r in recs if r["status"] == "not_observed"]
    assert nb and all(r["basis"] == NOT_OBSERVED_BASIS for r in nb)
    for r in recs:
        if r.get("basis"):
            no_cjk(r["basis"], "verification basis")


# ------------------------------------------------- rendered step-layer titles

def test_rendered_step_titles_english(client, store):
    """StepLayer rows carry the descriptor's titles verbatim on the
    wire — the rendered column must be CJK-free end to end."""
    events = [
        _ev("wt1", 0, "run_started", {"title": "t"}),
        _ev("wt1", 1, "tool_call", {"name": "skill_view",
                                    "args_excerpt": json.dumps(
                                        {"skill":
                                         "superpowers:brainstorming"})}),
        _ev("wt1", 2, "tool_call", {"name": "skill_view",
                                    "args_excerpt": json.dumps(
                                        {"skill": "superpowers:"
                                         "receiving-code-review"})}),
        _ev("wt1", 3, "run_status", {"status": "done"}),
    ]
    detail = _ingest(client, store, "wt1", events)
    rows = [s for ph in detail["steps"]["phases"] for s in ph.get("steps", [])]
    assert rows, "descriptor step rows rendered"
    for r in rows:
        no_cjk(r["title"], f"StepLayer {r['step_id']} title")


# ------------------------------------------------- absent-only reason law

def test_absence_reason_renders_only_when_usage_absent(client, store):
    """CONTEXT pin 4: the (now English) reason coexists with the
    usage-carrying path — it renders ONLY when zero usage facts were
    observed; a usage-bearing run ships the triplet with NO reason key."""
    absent = [
        _ev("wr1", 0, "run_started", {"title": "t"}),
        _ev("wr1", 1, "run_status", {"status": "done"}),
    ]
    _ingest(client, store, "wr1", absent)
    body = client.get("/api/v1/stats").json()
    assert body["missing"]["token"]["reason"] == TOKEN_COST_ABSENT_REASON
    assert body["missing"]["cost"]["reason"] == TOKEN_COST_ABSENT_REASON
    no_cjk(body["missing"]["token"]["reason"], "stats missing.token.reason")

    events = [
        _ev("wu1", 0, "run_started", {"title": "t"}),
        _ev("wu1", 1, "run_status", {"status": "done",
                                     "usage": {"input_tokens": 100,
                                               "output_tokens": 20}}),
    ]
    _ingest(client, store, "wu1", events)
    body2 = client.get("/api/v1/stats").json()
    assert body2["missing"]["token"]["n"] == 1, "usage fact counted"
    assert "reason" not in body2["missing"]["token"], \
        "present usage must never quote the absence reason"
    assert "reason" not in body2["missing"]["cost"]


def test_stats_and_run_detail_surfaces_scanned_cjk_free(client, store):
    """Belt pin: the four wire faces the blade touches — basis, reason,
    relations, step titles — plus the stats `trends`/`bottleneck` copy
    (declared EN already by T2) scan zero-Han over one real corpus."""
    events = [
        _ev("ws1", 0, "run_started", {"title": "t"}),
        _ev("ws1", 1, "tool_call", {"name": "delegate_task",
                                    "args_excerpt": '{"tasks": []}'}),
        _ev("ws1", 2, "worker_spawned", {"goal_excerpt": "child work"},
            metadata={"parent_session_id": "ws1",
                      "child_session_id": "ws1c"}),
        _ev("ws1", 3, "run_status", {"status": "done"}),
    ]
    detail = _ingest(client, store, "ws1", events)

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ("basis", "reason") or \
                        (path.endswith("steps") and k == "title"):
                    if isinstance(v, str):
                        no_cjk(v, f"{path}.{k}")
                walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]")

    walk(detail, "run_detail")
    body = client.get("/api/v1/stats").json()

    def leaves(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from leaves(v)
        elif isinstance(node, list):
            for v in node:
                yield from leaves(v)
        elif isinstance(node, str):
            yield node
    for s in leaves(body.get("bottleneck", {})) :
        no_cjk(s, "stats.bottleneck string leaf")
    for s in leaves(body.get("trends", {})):
        no_cjk(s, "stats.trends string leaf")
