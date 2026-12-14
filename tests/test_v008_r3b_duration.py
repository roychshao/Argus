"""v0.0.8 R3b — OPTIONAL duration_ms on the run-list item face.

OWNER RULING B (ledger 12/04-argus-v008-ledger.md, entry 12/05): the
Duration column of the Runs Explorer gets a REAL value, shipped by the
backend as one OPTIONAL additive READ key on RunSummary — `duration_ms`.
Ruling A (honest em-dash) stays the ABSENT face; B adds the measured one.

THE ONE LAW (the anti-second-definition rule, plan-level): the per-run
duration is derived by EXACTLY one function —
    run start (run_started ts, else first event — the _facts 'started')
      -> the MAIN stage's terminal run_status ts (the same value the
         detail face projects as stages[main].ended)
in millis, absent when either end is missing (absent == key NOT
present, never null, never 0). Both faces call the SAME helper
(query._run_duration_ms): stats_view's durations_ms accumulation and
_summary_row's optional key. Pinned here THREE ways:
  1. hand-computed table: the list items' duration_ms equals the
     docstring table per run (numbers from the table, not from code);
  2. list-vs-stats agreement: same store, both faces — stats
     count/p50/avg are exactly the statistics of the list items'
     durations (same runs, same numbers);
  3. monkeypatch DECOY: swapping the helper moves BOTH faces at once —
     if any face secretly re-derived its own number, the decoy would
     leave it behind and this test reddens.

HONESTY PINS: r-run (running — no terminal end) and r-msg (no status
event) carry NO duration_ms key at all; the serialized JSON proves the
null never rides the wire. interrupted/timed_out ARE terminal ends
(_facts' law, storage-policy §5) — r-int IS measured.

HAND-COMPUTED CORPUS TABLE (all ts +00:00):

 run     events                                              status    duration_ms
 ------  --------------------------------------------------  --------  ------------
 b-done  start 11-01 00:00:00 / run_status done    00:01:00   done      60000
 b-fail  start 11-02 00:00:00 / run_status failed  00:00:45   failed    45000
 b-int   start 11-03 00:00:00 / run_status interrupted 00:00:10 failed 10000
 b-run   start 11-04 00:00:00 / run_status running 00:00:05  running   --(no terminal)
 b-msg   start 11-05 00:00:00 / message            00:00:30   unknown   --(no status event)

measured durations (sorted): 10000, 45000, 60000  (n = 3, ODD)
  count = 3 ; p50 nearest-rank index (3-1)//2 = 1 -> 45000
  avg = 115000/3 = 38333.333333333336
single-run store (b-only): p50 == avg == 60000 — the face-to-face
  agreement number pinned exactly in test_single_run_faces_agree_exactly.

MUTATION KNIVES this file must catch:
  (a) a SECOND derivation site introduced (stats inline again, or list
      deriving from stages[-1]/last event) -> decoy knife 3 leaves one
      face behind -> RED; the structure grep in
      test_one_law_single_call_site REDs on a third call site;
  (b) null/0-filling the absent case -> honesty + schema tests RED;
  (c) counting non-terminal (running) ends -> b-run key present -> RED;
  (d) treating interrupted as non-terminal -> b-int key absent -> RED;
  (e) list deriving client/second law from 'started' vs first-event
      semantics — the decoy knife is law-shape agnostic and still moves
      both faces.
"""
import json
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from argus.backend import query
from argus.backend.app import create_app
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())

TABLE = {                      # run_id -> duration_ms (None == key absent)
    "b-done": 60000,
    "b-fail": 45000,
    "b-int": 10000,
    "b-run": None,
    "b-msg": None,
}


def validate(name, payload):
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def bus():
    return EventBus()


@pytest.fixture
def client(store, bus):
    with TestClient(create_app(store, bus)) as c:
        c.argus_bus = bus
        yield c


def mk_event(run, seq, kind="message", payload=None, ts=None):
    eid = new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-11-01T00:00:00+00:00",
        "source": {"runtime": "hermes", "native_id": f"n-{eid[:8]}",
                   "native_type": "message", "raw_ref": f"raw://live/{eid}"},
        "trace": {"run_id": run}, "seq": seq, "kind": kind,
        "payload": payload,
    }


def seed(client, runs):
    """One door POST per run — runs is a list of event lists.

    v0.0.12 (Task 4) full-mask: a run is listed only when BOUND — each
    seeded run also carries a `profile_bound` event through the SAME
    door (ts = the run's start, so the MIN(occurred_at) ordering key is
    undisturbed), keeping the duration laws under test observable on
    the wire. The binding id need not resolve (these faces test the
    duration law, not the declared graph)."""
    for evs in runs:
        run_id = evs[0]["trace"]["run_id"]
        bind = mk_event(run_id, max(e["seq"] for e in evs) + 1,
                        kind="profile_bound",
                        payload={"profile_id": "v008-bound"},
                        ts=evs[0]["occurred_at"])
        res = client.post("/ingest",
                          json={"events": evs + [bind], "origin": "live"})
        assert res.status_code == 200, res.text


def corpus_runs():
    return [
        [mk_event("b-done", 0, kind="run_started", payload={},
                  ts="2026-11-01T00:00:00+00:00"),
         mk_event("b-done", 1, kind="run_status", payload={"status": "done"},
                  ts="2026-11-01T00:01:00+00:00")],
        [mk_event("b-fail", 0, kind="run_started", payload={},
                  ts="2026-11-02T00:00:00+00:00"),
         mk_event("b-fail", 1, kind="run_status",
                  payload={"status": "failed"}, ts="2026-11-02T00:00:45+00:00")],
        [mk_event("b-int", 0, kind="run_started", payload={},
                  ts="2026-11-03T00:00:00+00:00"),
         mk_event("b-int", 1, kind="run_status",
                  payload={"status": "interrupted"},
                  ts="2026-11-03T00:00:10+00:00")],
        [mk_event("b-run", 0, kind="run_started", payload={},
                  ts="2026-11-04T00:00:00+00:00"),
         mk_event("b-run", 1, kind="run_status",
                  payload={"status": "running"}, ts="2026-11-04T00:00:05+00:00")],
        [mk_event("b-msg", 0, kind="run_started", payload={},
                  ts="2026-11-05T00:00:00+00:00"),
         mk_event("b-msg", 1, ts="2026-11-05T00:00:30+00:00")],
    ]


@pytest.fixture
def corpus(client):
    seed(client, corpus_runs())
    return client


def items_by_id(client):
    res = client.get("/api/v1/runs?limit=50")
    assert res.status_code == 200
    return {i["run_id"]: i for i in res.json()["items"]}


# ------------------------------------------------------------- the list face

def test_list_item_duration_ms_matches_hand_computed_table(corpus):
    items = items_by_id(corpus)
    assert set(items) == set(TABLE)
    for run_id, want in TABLE.items():
        if want is None:
            assert "duration_ms" not in items[run_id], run_id
        else:
            assert items[run_id]["duration_ms"] == want, run_id


def test_absent_is_key_absent_never_null_never_zero(corpus):
    """Honesty pin (wire level): the two unmeasured runs carry NO key.
    A null-filled face would keep `"duration_ms": null` in the JSON —
    the sentinel below proves the key never ships at all."""
    items = items_by_id(corpus)
    for run_id in ("b-run", "b-msg"):
        sentinel = object()
        assert items[run_id].get("duration_ms", sentinel) is sentinel
        raw = json.dumps(items[run_id])
        assert "duration_ms" not in raw, run_id


def test_measured_runs_validate_against_run_summary_schema(corpus):
    """additionalProperties:false on RunSummary — a duration_ms the
    contract does not declare would REJECT here (wire-contract sync)."""
    for item in items_by_id(corpus).values():
        validate("RunSummary", item)


# ------------------------------------------------------- list-vs-stats law

def test_single_run_faces_agree_exactly(client):
    """ONE RUN: the stats p50/avg/count and the list item duration are
    the SAME number from the SAME derivation — exact equality, no
    tolerance (the anti-second-definition agreement pin)."""
    seed(client, [corpus_runs()[0]])            # b-done only: 60000
    item = items_by_id(client)["b-done"]
    dur = client.get("/api/v1/stats").json()["duration"]
    assert item["duration_ms"] == 60000
    assert dur == {"avg_ms": 60000.0, "p50_ms": 60000, "count": 1}


def test_stats_is_the_statistics_of_the_list_durations(corpus):
    """MULTI RUN: stats' denominator + nearest-rank p50 are exactly
    what the list face's durations produce (same population both faces)."""
    durs = sorted(i["duration_ms"] for i in items_by_id(corpus).values()
                  if "duration_ms" in i)
    assert durs == [10000, 45000, 60000]        # the docstring table
    dur = corpus.get("/api/v1/stats").json()["duration"]
    assert dur["count"] == len(durs) == 3
    assert dur["p50_ms"] == durs[(len(durs) - 1) // 2] == 45000
    assert dur["avg_ms"] == sum(durs) / len(durs)


# ------------------------------------------------------------ the decoy law

def test_helper_decoy_moves_both_faces_at_once(corpus, monkeypatch):
    """ONE LAW, functionally: replace query._run_duration_ms with a
    decoy. BOTH faces must move TOGETHER — a face holding a private
    second derivation would sit still and redden this test."""
    monkeypatch.setattr(query, "_run_duration_ms", lambda f: None)
    assert all("duration_ms" not in i for i in items_by_id(corpus).values())
    dur = corpus.get("/api/v1/stats").json()["duration"]
    assert dur == {"avg_ms": None, "p50_ms": None, "count": 0}
    monkeypatch.setattr(query, "_run_duration_ms", lambda f: 7)
    assert [i["duration_ms"] for i in items_by_id(corpus).values()] == [7] * 5
    dur = corpus.get("/api/v1/stats").json()["duration"]
    assert dur["p50_ms"] == 7 and dur["count"] == 5


def test_one_law_single_call_site():
    """ONE LAW, structurally: the helper is CALLED from exactly two
    sites (the stats loop and _summary_row), and the span formula
    exists in exactly ONE place (the helper body itself)."""
    src = (ROOT / "argus" / "backend" / "query.py").read_text()
    assert src.count("_run_duration_ms(f)") == 2, \
        "duration derivation must have EXACTLY two call sites (stats + list)"
    # the main-stage terminal-end span formula: only the helper builds it.
    assert src.count('s["name"] == "main"') == 1, \
        "second inline main-stage duration derivation detected"


def test_helper_is_pure_over_facts_dict():
    """The helper takes the SAME _facts dict both faces already build —
    zero extra SQL, zero second sweep (R-B read-shape law)."""
    f = {"started": "2026-11-01T00:00:00+00:00",
         "stages": [{"name": "main", "ended": "2026-11-01T00:00:45+00:00"}]}
    assert query._run_duration_ms(f) == 45000
    assert query._run_duration_ms({"started": None, "stages": []}) is None
    assert query._run_duration_ms(
        {"started": "2026-11-01T00:00:00+00:00",
         "stages": [{"name": "w1", "ended": "2026-11-01T00:00:45+00:00"}]}
    ) is None                                   # main absent -> unmeasured
    assert query._run_duration_ms(
        {"started": "2026-11-01T00:00:00+00:00",
         "stages": [{"name": "main", "ended": None}]}
    ) is None                                   # unterminated -> unmeasured
