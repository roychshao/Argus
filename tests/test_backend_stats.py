"""v0.0.4 T3 — GET /api/v1/stats: honest aggregation + contract amendment.

Design spec §3 pins the shape (copy verbatim into openapi):

    totals:           {runs: n, by_status: {done|running|failed: n}}
    by_methodology:   {superpowers: n, declared:<id>: n, unrecognized: n}
    duration:         {avg_ms, p50_ms, count}
    window:           {since, until}
    synthetic_datasets: [dataset_id...]

by_status additionally carries `unknown`: §3's own comment says the
projection is the trace.py 4-value run-status vocabulary (storage-policy
§5), and a 3-key map would silently drop unknown runs (sum != totals.runs)
— the honesty laws forbid exactly that.

HAND-COMPUTED CORPUS TABLE (every expected number below derives from this
table, computed by hand, not by running the code):

 run     dataset        events (ts, +00:00)                          status   duration_ms  methodology bucket
 ------  -------------  -------------------------------------------  -------  -----------  ------------------
 r-sp    live           start 10-01 00:00:00 / msg(MARKER) /done 00:01:00   done     60000   superpowers (fingerprint)
 r-plain live           start 10-02 00:00:00 / done 00:02:00        done    120000   unrecognized
 r-fail  live           start 10-03 00:00:00 / failed 00:00:30      failed   30000   unrecognized
 r-run   live           start 10-04 00:00:00 / running 00:00:10    running  --(no terminal end)  unrecognized
 r-unk   live           start 10-05 00:00:00 / msg 00:00:30        unknown  --(no status event)  unrecognized
 r-int   live           start 10-06 00:00:00 / interrupted 00:00:45 failed  45000   unrecognized
 r-rev   live           start 10-07 00:00:00 / done 00:01:30        done     90000   superpowers <- LATEST of a
                                                                                             superseded chain (door
                                                                                             record was None=first)
 r-dev   live           start 10-08 00:00:00 / tool_call(unlisted)  done     12000   unrecognized (dev_activity
                       / done 00:00:12                                                           False — non-dev)
 d-a     demo:seed1     start 10-09 00:00:00 / done 00:03:00        done    180000   unrecognized
 d-b     demo:seed1     start 10-10 00:00:00 / failed 00:00:15      failed   15000   unrecognized
 r-dec   live           start 10-11 00:00:00 / done 00:02:30        done    150000   declared:mytool <- latest
                                                                                     record carries declared
                                                                                     evidence, methodology None

Totals:                 runs = 11
by_status:              done 6 + failed 3 + running 1 + unknown 1 = 11
durations (sorted):     12000, 15000, 30000, 45000, 60000, 90000, 120000, 150000, 180000   (n = 9, ODD)
  avg = 702000/9 = 78000.0 ; p50 nearest-rank = ceil(0.5*9)=5th -> index 4 -> 60000
  (r-run/r-unk excluded: no terminal end — count shows the denominator vs runs=11)
by_methodology:         superpowers 2 (r-sp, r-rev) + declared:mytool 1 (r-dec)
                        + unrecognized 8 (r-plain, r-fail, r-run, r-unk, r-int,
                                          r-dev, d-a, d-b) = 11
window:                 since 2026-10-01T00:00:00+00:00, until 2026-10-11T00:02:30+00:00
synthetic_datasets:     ["demo:seed1"]  (deduped across d-a/d-b; `live` never listed)

MUTATION KNIVES this file must catch (brief Step 4):
  (i)  latest chain -> first chain: r-rev and r-dec flip buckets -> RED
  (ii) p50 off-by-one, ODD n here (index 4 -> 3/5 are 45000/90000) and EVEN n
       in test_p50_even_count_nearest_rank (index 1 -> 2 is 30000) -> RED
  (iii) a reintroduced unlocked store._con read in query.py ->
       tests/test_backend_storage.py AST test -> RED (this file only rides
       the locked Store faces; nothing here bypasses them).

staleness: /stats is NOT event-driven — no EventBus publish, asserted by
the ring-quiet test at the bottom; clients refetch on the list-invalidate
cadence (openapi description carries the rule).
"""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.query import TOKEN_COST_ABSENT_REASON
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())
MARKER = "superpowers:brainstorming"


def validate(name, payload):
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


def envelopes(client, res):
    validate("ErrorEnvelope", res.json())
    return res.json()["error"]["code"]


# ------------------------------------------------------------------ fixtures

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


def mk_event(run="r1", seq=0, kind="message", payload=None, eid=None,
             ds="live", ts=None, runtime="hermes"):
    eid = eid or new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-01-01T00:00:00+00:00",
        "source": {"runtime": runtime, "native_id": f"n-{eid[:8]}",
                   "native_type": "message", "raw_ref": f"raw://{ds}/{eid}"},
        "trace": {"run_id": run}, "seq": seq, "kind": kind,
        "payload": payload,
    }


def batch(*events, origin="live"):
    return {"events": list(events), "origin": origin}


def post_ok(client, body):
    res = client.post("/ingest", json=body)
    assert res.status_code == 200, res.text
    return res.json()


def _append_revision(store, run_id, *, methodology, evidence):
    """Append a superseding interpretation record LATER than the door's
    (created_at +10s) — the chain SHAPE is the fixture; evidence content is
    deliberately minimal and never fakes refs to events that don't carry
    markers."""
    prior = store.latest_interpretation(run_id)
    assert prior is not None            # the door always scanned (R-J)
    later = (datetime.fromisoformat(prior["created_at"])
             + timedelta(seconds=10)).isoformat()
    store.put_interpretation({
        "interpretation_id": new_event_id(), "run_id": run_id,
        "methodology": methodology, "dev_activity": prior["dev_activity"],
        "evidence": evidence, "supersedes": prior["interpretation_id"],
        "produced_by": "test-stats-corpus/revision", "created_at": later,
    })


# ------------------------------------------------ the hand-computed corpus

@pytest.fixture
def corpus(client, store):
    """Seeds exactly the table in the module docstring. Every POST is one
    run on its own door call; r-rev/r-dec then gain a superseding record."""
    post_ok(client, batch(
        mk_event("r-sp", 0, kind="run_started",
                 payload={"title": "sp"}, ts="2026-10-01T00:00:00+00:00"),
        mk_event("r-sp", 1, ts="2026-10-01T00:00:30+00:00",
                 payload={"role": "user", "text": f"go {MARKER} now"}),
        mk_event("r-sp", 2, kind="run_status", payload={"status": "done"},
                 ts="2026-10-01T00:01:00+00:00")))
    post_ok(client, batch(
        mk_event("r-plain", 0, kind="run_started", payload={},
                 ts="2026-10-02T00:00:00+00:00"),
        mk_event("r-plain", 1, kind="run_status", payload={"status": "done"},
                 ts="2026-10-02T00:02:00+00:00")))
    post_ok(client, batch(
        mk_event("r-fail", 0, kind="run_started", payload={},
                 ts="2026-10-03T00:00:00+00:00"),
        mk_event("r-fail", 1, kind="run_status", payload={"status": "failed"},
                 ts="2026-10-03T00:00:30+00:00")))
    post_ok(client, batch(
        mk_event("r-run", 0, kind="run_started", payload={},
                 ts="2026-10-04T00:00:00+00:00"),
        mk_event("r-run", 1, kind="run_status",
                 payload={"status": "running"}, ts="2026-10-04T00:00:10+00:00")))
    post_ok(client, batch(
        mk_event("r-unk", 0, kind="run_started", payload={},
                 ts="2026-10-05T00:00:00+00:00"),
        mk_event("r-unk", 1, ts="2026-10-05T00:00:30+00:00")))
    post_ok(client, batch(
        mk_event("r-int", 0, kind="run_started", payload={},
                 ts="2026-10-06T00:00:00+00:00"),
        mk_event("r-int", 1, kind="run_status",
                 payload={"status": "interrupted"},
                 ts="2026-10-06T00:00:45+00:00")))
    post_ok(client, batch(
        mk_event("r-rev", 0, kind="run_started", payload={},
                 ts="2026-10-07T00:00:00+00:00"),
        mk_event("r-rev", 1, kind="run_status", payload={"status": "done"},
                 ts="2026-10-07T00:01:30+00:00")))
    post_ok(client, batch(
        mk_event("r-dev", 0, kind="run_started", payload={},
                 ts="2026-10-08T00:00:00+00:00"),
        mk_event("r-dev", 1, kind="tool_call", ts="2026-10-08T00:00:06+00:00",
                 payload={"name": "frobnicate_unlisted", "args_excerpt": "{}"}),
        mk_event("r-dev", 2, kind="run_status", payload={"status": "done"},
                 ts="2026-10-08T00:00:12+00:00")))
    # demo runs enter via the SAME door, historical origin, `demo:` dataset
    post_ok(client, batch(
        mk_event("d-a", 0, kind="run_started", payload={}, ds="demo:seed1",
                 ts="2026-10-09T00:00:00+00:00"),
        mk_event("d-a", 1, kind="run_status", payload={"status": "done"},
                 ds="demo:seed1", ts="2026-10-09T00:03:00+00:00"),
        origin="historical_import"))
    post_ok(client, batch(
        mk_event("d-b", 0, kind="run_started", payload={}, ds="demo:seed1",
                 ts="2026-10-10T00:00:00+00:00"),
        mk_event("d-b", 1, kind="run_status", payload={"status": "failed"},
                 ds="demo:seed1", ts="2026-10-10T00:00:15+00:00"),
        origin="historical_import"))
    post_ok(client, batch(
        mk_event("r-dec", 0, kind="run_started", payload={},
                 ts="2026-10-11T00:00:00+00:00"),
        mk_event("r-dec", 1, kind="run_status", payload={"status": "done"},
                 ts="2026-10-11T00:02:30+00:00")))

    # revisions AFTER every ingest so created_at can never collide:
    _append_revision(store, "r-rev", methodology="superpowers", evidence=[])
    _append_revision(
        store, "r-dec", methodology=None,
        evidence=[{"type": "declared", "ref": "config://declared",
                   "value": "mytool"}])
    # sanity on the non-dev leg (the stats shape ignores dev_activity; this
    # pins the corpus claim that r-dev really is dev_activity False)
    assert store.latest_interpretation("r-dev")["dev_activity"] is False
    return client


EXPECTED = {
    "totals": {"runs": 11,
               "by_status": {"done": 6, "running": 1, "failed": 3,
                             "unknown": 1}},
    "by_methodology": {"superpowers": 2, "declared:mytool": 1,
                       "unrecognized": 8},
    "duration": {"avg_ms": 78000.0, "p50_ms": 60000, "count": 9},
    "window": {"since": "2026-10-01T00:00:00+00:00",
               "until": "2026-10-11T00:02:30+00:00"},
    "synthetic_datasets": ["demo:seed1"],
    # v0.0.7.1 T5 additive section of the SAME hand-computed corpus:
    # no run carries a check command/result -> 0 verification records,
    # 0 runs with any (r-sp's only evidence is a marker message — never
    # a verification); tool_calls_total 1 (r-dev's unlisted tool call);
    # rework 0 (r-sp's single brainstorming instance is monotone; r-rev's
    # revised record resolves superpowers over events WITHOUT markers ->
    # empty phases, still counted in rework n=2); step rows: the
    # descriptor exposes 4 observable brainstorming rows and the corpus
    # evidences none -> n=0, missing_n=4 (缺 != 0 — never averaged in).
    "runs_with_verification": 0,
    "verification": {"passed": 0, "failed": 0, "partial": 0,
                     "not_observed": 0, "not_applicable": 0,
                     "records_total": 0, "self_reported": 0},
    "rework_count": 0,
    "tool_calls_total": 1,
    "avg_step_duration_ms": None,
    "missing": {
        "run_duration_ms": {"value": 78000.0, "n": 9, "missing_n": 2},
        "step_duration_ms": {"value": None, "n": 0, "missing_n": 4},
        "rework_count": {"value": 0, "n": 2, "missing_n": 9},
        "tool_calls_total": {"value": 1, "n": 11, "missing_n": 0},
        "verification_records": {"value": 0, "n": 0, "missing_n": 11},
        "token": {"value": None, "n": 0, "missing_n": 11,
                  "reason": TOKEN_COST_ABSENT_REASON},
        "cost": {"value": None, "n": 0, "missing_n": 11,
                 "reason": TOKEN_COST_ABSENT_REASON},
    },
    # ---- v0.0.8 T2 additive faces on the SAME hand-computed corpus
    # (no usage facts anywhere -> tokens all-missing, legacy token/cost
    # triplets unchanged; one pending call on r-dev -> by_tool one row,
    # p50 null — never 0; no worker streams -> worker_perf []; no raw
    # twins -> exit_code_hist {}; ten-day span -> DAY buckets, every day
    # 10-01..10-11 carries at least the run start (no carrier-less nulls
    # here); failed_n by START cohort: 10-03 r-fail, 10-06 r-int
    # (interrupted->failed), 10-10 d-b — sum == by_status.failed == 3):
    "by_tool": [{"name": "frobnicate_unlisted", "calls": 1, "ok_n": 0,
                 "fail_n": 0, "p50_ms": None}],
    "worker_perf": [],
    "failure_facets": {"exit_code_hist": {}, "failed_verifications": 0,
                       "by_stage_kind": {}},
    "bottleneck": {"slowest_stage_p50": None, "slowest_tool": None,
                   "rework_hotspots": []},
    "trends": {
        "granularity": "day",
        "buckets": [
            {"ts": f"2026-10-{d:02d}T00:00:00+00:00", "runs_n": 1,
             "failed_n": int(d in (3, 6, 10)), "tool_calls": int(d == 8),
             "tokens_in": None, "tokens_out": None}
            for d in range(1, 12)],
    },
    "tokens": {"input": None, "output": None, "cache_read": None,
               "reasoning": None, "cost_estimated": None,
               "cost_actual": None, "n_runs_with_usage": 0,
               "missing_n": 11},
}


# ------------------------------------------------------------------- tests

def test_stats_corpus_matches_hand_computed_table(corpus):
    body = corpus.get("/api/v1/stats").json()
    assert body == EXPECTED


def test_stats_response_is_schema_valid(corpus):
    validate("StatsResponse", corpus.get("/api/v1/stats").json())


def test_stats_by_status_sums_to_total_runs(corpus):
    body = corpus.get("/api/v1/stats").json()
    assert sum(body["totals"]["by_status"].values()) == body["totals"]["runs"]


def test_stats_empty_db_is_honest_zeros(client):
    body = client.get("/api/v1/stats").json()
    validate("StatsResponse", body)
    assert body == {
        "totals": {"runs": 0, "by_status": {"done": 0, "running": 0,
                                            "failed": 0, "unknown": 0}},
        "by_methodology": {},
        "duration": {"avg_ms": None, "p50_ms": None, "count": 0},
        "window": {"since": None, "until": None},
        "synthetic_datasets": [],
        # v0.0.7.1 T5: an EMPTY store — every count is a TRUE zero
        # (nothing exists to be missing); averages/nulls are null; the
        # token/cost reason rides anyway (the contract still provides no
        # such field — 恆標 by law, not by data volume).
        "runs_with_verification": 0,
        "verification": {"passed": 0, "failed": 0, "partial": 0,
                         "not_observed": 0, "not_applicable": 0,
                         "records_total": 0, "self_reported": 0},
        "rework_count": 0,
        "tool_calls_total": 0,
        "avg_step_duration_ms": None,
        "missing": {
            "run_duration_ms": {"value": None, "n": 0, "missing_n": 0},
            "step_duration_ms": {"value": None, "n": 0, "missing_n": 0},
            "rework_count": {"value": 0, "n": 0, "missing_n": 0},
            "tool_calls_total": {"value": 0, "n": 0, "missing_n": 0},
            "verification_records": {"value": 0, "n": 0, "missing_n": 0},
            "token": {"value": None, "n": 0, "missing_n": 0,
                      "reason": TOKEN_COST_ABSENT_REASON},
            "cost": {"value": None, "n": 0, "missing_n": 0,
                    "reason": TOKEN_COST_ABSENT_REASON},
        },
        # v0.0.8 T2: empty store — every face is an empty/true-zero
        # projection; trends ships hour granularity + zero buckets;
        # tokens all-null with missing_n 0 (there are no runs to miss).
        "by_tool": [],
        "worker_perf": [],
        "failure_facets": {"exit_code_hist": {},
                           "failed_verifications": 0,
                           "by_stage_kind": {}},
        "bottleneck": {"slowest_stage_p50": None, "slowest_tool": None,
                       "rework_hotspots": []},
        "trends": {"granularity": "hour", "buckets": []},
        "tokens": {"input": None, "output": None, "cache_read": None,
                   "reasoning": None, "cost_estimated": None,
                   "cost_actual": None, "n_runs_with_usage": 0,
                   "missing_n": 0},
    }


def test_stats_duration_denominator_excludes_unterminated(corpus):
    """count is the measured denominator, NOT totals.runs: r-run (running,
    no terminal end) and r-unk (no run_status) must be excluded — the gap
    9 < 11 is the honest exposure §3 demands."""
    body = corpus.get("/api/v1/stats").json()
    assert body["duration"]["count"] == 9 < body["totals"]["runs"] == 11


def test_stats_p50_odd_count_nearest_rank(corpus):
    """Corpus durations, n=9 (odd): nearest-rank ceil(0.5*9)=5th -> 60000.
    MUTATION: index (n-1)//2+1 -> 90000, (n-1)//2-1 -> 45000 — both RED."""
    assert corpus.get("/api/v1/stats").json()["duration"]["p50_ms"] == 60000


def test_stats_p50_even_count_nearest_rank(client):
    """n=4 (even): nearest-rank ceil(0.5*4)=2nd -> 20000.
    MUTATION: the upper-middle index n//2 -> 30000 -> RED here."""
    for i, (start, end) in enumerate(
            [("2026-10-01T00:00:00+00:00", "2026-10-01T00:00:10+00:00"),
             ("2026-10-02T00:00:00+00:00", "2026-10-02T00:00:20+00:00"),
             ("2026-10-03T00:00:00+00:00", "2026-10-03T00:00:30+00:00"),
             ("2026-10-04T00:00:00+00:00", "2026-10-04T00:00:40+00:00")]):
        post_ok(client, batch(
            mk_event(f"e{i}", 0, kind="run_started", payload={}, ts=start),
            mk_event(f"e{i}", 1, kind="run_status",
                     payload={"status": "done"}, ts=end)))
    # one unterminated run must NOT join the denominator
    post_ok(client, batch(
        mk_event("e-x", 0, kind="run_started", payload={},
                 ts="2026-10-05T00:00:00+00:00"),
        mk_event("e-x", 1, kind="run_status", payload={"status": "running"},
                 ts="2026-10-05T00:00:05+00:00")))
    body = client.get("/api/v1/stats").json()
    assert body["totals"]["runs"] == 5
    assert body["duration"]["count"] == 4
    assert body["duration"]["p50_ms"] == 20000
    assert body["duration"]["avg_ms"] == 25000.0


def test_stats_by_methodology_latest_chain_only(corpus):
    """r-rev: door record says None (first of the chain), the superseding
    record says superpowers — only the LATEST counts, once.
    MUTATION (brief 4i): first-of-chain -> superpowers drops to 1 and
    unrecognized/declared buckets shift -> RED."""
    body = corpus.get("/api/v1/stats").json()
    assert body["by_methodology"]["superpowers"] == 2
    assert body["by_methodology"].get("declared:mytool") == 1
    assert body["by_methodology"]["unrecognized"] == 8
    assert sum(body["by_methodology"].values()) == body["totals"]["runs"]


def test_stats_rejects_every_query_param(client):
    """No params are accepted this version (window filters are future §3):
    ANY query string -> 400 invalid-request, existing error discipline."""
    for bad in ({"foo": "1"}, {"limit": "5"}, {"since": "2026-10-01"}):
        res = client.get("/api/v1/stats", params=bad)
        assert res.status_code == 400, bad
        assert envelopes(client, res) == "invalid-request"


def test_stats_post_is_method_not_allowed(client):
    res = client.post("/api/v1/stats", json={})
    assert res.status_code == 405
    assert envelopes(client, res) == "method-not-allowed"


def test_stats_synthetic_datasets_probe_dedupes_and_sorts(client):
    """Detection = dataset-id probe (design §4): raw-store dataset ids with
    the `demo:` prefix, deduped, sorted; 'live' is never synthetic."""
    post_ok(client, batch(
        mk_event("z", 0, kind="run_started", payload={}, ds="demo:zeta",
                 ts="2026-10-01T00:00:00+00:00"),
        mk_event("z", 1, kind="run_status", payload={"status": "done"},
                 ds="demo:zeta", ts="2026-10-01T00:00:01+00:00"),
        origin="historical_import"))
    post_ok(client, batch(
        mk_event("a", 0, kind="run_started", payload={}, ds="demo:alpha",
                 ts="2026-10-01T01:00:00+00:00"),
        mk_event("a", 1, kind="run_status", payload={"status": "done"},
                 ds="demo:alpha", ts="2026-10-01T01:00:01+00:00"),
        origin="historical_import"))
    post_ok(client, batch(
        mk_event("a2", 0, kind="run_started", payload={}, ds="demo:alpha",
                 ts="2026-10-01T02:00:00+00:00"),
        mk_event("a2", 1, kind="run_status", payload={"status": "done"},
                 ds="demo:alpha", ts="2026-10-01T02:00:01+00:00"),
        origin="historical_import"))
    post_ok(client, batch(
        mk_event("live1", 0, kind="run_started", payload={},
                 ts="2026-10-01T03:00:00+00:00"),
        mk_event("live1", 1, kind="run_status", payload={"status": "done"},
                 ts="2026-10-01T03:00:01+00:00")))
    body = client.get("/api/v1/stats").json()
    assert body["synthetic_datasets"] == ["demo:alpha", "demo:zeta"]


def test_stats_window_is_full_history_snapshot(corpus):
    w = corpus.get("/api/v1/stats").json()["window"]
    assert w == {"since": "2026-10-01T00:00:00+00:00",
                 "until": "2026-10-11T00:02:30+00:00"}


def test_stats_never_publishes_to_the_bus(corpus):
    """/stats is a pure read projection — NOT event-driven (staleness rule
    lives in the openapi description: refetch at the list-invalidate
    cadence). A GET must add zero frames to the replay ring."""
    post_ok(corpus, batch(
        mk_event("p1", 0, kind="run_started", payload={},
                 ts="2026-10-01T00:00:00+00:00")))
    corpus.get("/api/v1/stats")
    ring = corpus.argus_bus._ring
    before = len(ring)
    for _ in range(3):
        assert corpus.get("/api/v1/stats").status_code == 200
    assert len(ring) == before


# =========================================== v0.0.7.1 T5 — analytics additive
# A FOURTH hand-computed mini-corpus for the additive metrics (kept apart
# from the §3 corpus so THIS table stays reviewable):
#
# run   events                                                          derived
# ----  --------------------------------------------------------------  -------------------------------
# a-ver run_started / msg(superpowers:brainstorming) / tool_call(pytest  passed record 1 (grammar "5
#       tests/test_a.py") / tool_result(ok, "5 passed in 0.20s", twin     passed", exit 0 plane),
#       exit_code 0) / msg(finishing) / msg(executing-plans) / done       rework note finish->implement
# a-f   run_started / tool_call(pytest -q) / tool_result(ok=True!, twin   failed record 1 (R9 exit-
#       exit_code 1, "2 failed") / failed                                code plane beats ok-blind)
# a-c   run_started / assistant msg "all tests passed" / done            self_reported record 1
#                                                                        (status not_observed)
# a-b   run_started / done                                              no records (unrecognized)
#
# expectations: runs_with_verification 3, records_total 3 (passed 1 /
#   failed 1 / not_observed 1 / self_reported 1 / partial 0 / na 0),
#   rework_count 1 (n=1 — only a-ver resolves to a descriptor),
#   tool_calls_total 2 (a-ver + a-f calls),
#   missing: verification_records {value 3, n 3, missing_n 1},
#          rework {value 1, n 1, missing_n 3}, tool {value 2, n 4, 0},
#          run_duration {n 4, missing_n 0}, token/cost {value null, n 0,
#          missing_n 4, reason}, step_duration {n>=0, n+missing_n>0,
#          value == top-level avg (invariant — row count is descriptor-
#          table-dependent, the EQUALITY is the pin)}.


def _t5_ev(client, store, run, events, twins):
    body = {"events": events, "origin": "historical_import",
            "_raw_twins": twins}
    from argus.backend.ingest import ingest_events
    status, out = ingest_events(store, body)
    assert status == 200, out


@pytest.fixture
def t5corpus(client, store):
    import json as _json
    def evt(seq, kind, payload, eid, ts):
        return {"event_id": eid, "occurred_at": ts,
                "source": {"runtime": "hermes", "native_id": f"n{seq}",
                           "native_type": "message",
                           "raw_ref": f"raw://h/{eid}"},
                "trace": {"run_id": "a-x"}, "seq": seq, "kind": kind,
                "payload": payload}
    def twin(eid, ts, payload):
        return {"ref": f"raw://h/{eid}",
                "raw": {"raw_id": f"raw://h/{eid}", "received_at": ts,
                        "dataset_id": "h", "runtime": "hermes",
                        "native_id": eid[:8], "payload": payload}}
    TS = lambda s: f"2026-12-01T00:00:{s:02d}+00:00"  # noqa: E731
    for run, build in (
        ("a-ver", "ver"), ("a-f", "fail"), ("a-c", "claim"), ("a-b", "bare"),
    ):
        events, twins = [], []
        seq = 0

        def add(kind, payload, *, tw=None, ts=None):
            nonlocal seq
            eid = new_event_id()
            e = evt(seq, kind, payload, eid, ts or TS(seq))
            e["trace"]["run_id"] = run
            events.append(e)
            twins.append(twin(eid, ts or TS(seq),
                              tw if tw is not None else e))
            seq += 1
        add("run_started", {"title": run})
        if build == "ver":
            add("message", {"role": "user", "text": "go now"},
                tw={"role": "user", "content": f"go {MARKER} now"})
            cmd = _json.dumps({"command": "pytest -q tests/test_a.py"})
            add("tool_call", {"name": "terminal", "args_excerpt": cmd},
                tw={"role": "assistant", "content": "",
                    "tool_calls": _json.dumps([{"id": "tc1", "function": {
                        "name": "terminal", "arguments": cmd}}])})
            add("tool_result", {"name": "terminal", "ok": True,
                                "text_excerpt": "5 passed in 0.20s"},
                tw={"role": "tool",
                    "content": _json.dumps({"output": "5 passed in 0.20s",
                                           "exit_code": 0,
                                           "error": None})})
            add("message", {"role": "user", "text": "wrap"},
                tw={"role": "user",
                    "content": "superpowers:finishing-a-development-branch"})
            add("message", {"role": "user", "text": "impl"},
                tw={"role": "user",
                    "content": "superpowers:executing-plans"})
            add("run_status", {"status": "done"})
        elif build == "fail":
            cmd = _json.dumps({"command": "pytest -q"})
            add("tool_call", {"name": "terminal", "args_excerpt": cmd},
                tw={"role": "assistant", "content": "",
                    "tool_calls": _json.dumps([{"id": "tcx", "function": {
                        "name": "terminal", "arguments": cmd}}])})
            add("tool_result", {"name": "terminal", "ok": True,
                                "text_excerpt": "2 failed"},
                tw={"role": "tool",
                    "content": _json.dumps({"output": "2 failed",
                                           "exit_code": 1,
                                           "error": None})})
            add("run_status", {"status": "failed"})
        elif build == "claim":
            add("message", {"role": "assistant", "text": "all tests passed"},
                tw={"role": "assistant", "content": "all tests passed"})
            add("run_status", {"status": "done"})
        else:
            add("run_status", {"status": "done"})
        _t5_ev(client, store, run, events, twins)
    return client


def test_stats_t5_verification_metrics_hand_computed(t5corpus):
    body = t5corpus.get("/api/v1/stats").json()
    validate("StatsResponse", body)
    assert body["runs_with_verification"] == 3
    assert body["verification"] == {
        "passed": 1, "failed": 1, "partial": 0, "not_observed": 1,
        "not_applicable": 0, "records_total": 3, "self_reported": 1}
    # ---- v0.0.8 T2 faces on this SAME hand-computed mini-corpus:
    # by_tool: a-ver + a-f each one terminal call/result pair, duration
    # 1000 ms each (call :0N -> result :0N+1) -> p50 1000, ok_n 2 (both
    # canonical payloads ship ok True — a-f's FAILURE lives on the
    # exit_code/twin plane, R9: by_tool `ok` mirrors _tool_rows' canonical
    # ok, the twin exit_code never rewrites it here).
    assert body["by_tool"] == [{"name": "terminal", "calls": 2, "ok_n": 2,
                                "fail_n": 0, "p50_ms": 1000}]
    assert body["worker_perf"] == []          # no worker streams seeded
    assert body["failure_facets"]["exit_code_hist"] == {"0": 1, "1": 1}
    assert body["failure_facets"]["failed_verifications"] == 1
    assert body["failure_facets"]["by_stage_kind"] == {}
    assert body["bottleneck"]["rework_hotspots"] == [
        {"from_phase": "finish", "to_phase": "implement", "rework_n": 1}]
    assert body["bottleneck"]["slowest_tool"] == {"name": "terminal",
                                                  "p50_ms": 1000}
    assert body["tokens"] == {"input": None, "output": None,
                              "cache_read": None, "reasoning": None,
                              "cost_estimated": None, "cost_actual": None,
                              "n_runs_with_usage": 0, "missing_n": 4}
    # the exit-code plane BEATS the ok-blind: a-f's result ships
    # ok=True AND exit_code=1 -> counted FAILED (R9 nail, no silent pass).
    # the 宣稱 run contributes a not_observed record and the self_reported
    # carve — never a passed (宣稱 != 證據):
    assert body["verification"]["passed"] == 1
    assert body["verification"]["failed"] == 1
    assert body["verification"]["self_reported"] == 1
    assert body["rework_count"] == 1
    assert body["tool_calls_total"] == 2
    m = body["missing"]
    assert m["verification_records"] == {"value": 3, "n": 3, "missing_n": 1}
    assert m["rework_count"] == {"value": 1, "n": 1, "missing_n": 3}
    assert m["tool_calls_total"] == {"value": 2, "n": 4, "missing_n": 0}
    assert m["run_duration_ms"]["n"] == 4
    assert m["token"] == {"value": None, "n": 0, "missing_n": 4,
                          "reason": TOKEN_COST_ABSENT_REASON}
    assert m["cost"] == {"value": None, "n": 0, "missing_n": 4,
                         "reason": TOKEN_COST_ABSENT_REASON}
    # step-duration invariant (row count is descriptor-data, not corpus-
    # data — the EQUALITY is the pin): the triplet's value mirrors the
    # headline; n + missing_n > 0 whenever a descriptor run exists.
    assert m["step_duration_ms"]["value"] == body["avg_step_duration_ms"]
    assert m["step_duration_ms"]["n"] + m["step_duration_ms"]["missing_n"] > 0
    # MUTATION KNIVES this file must catch: dropping the exit_code plane
    # (a-f -> not_observed), counting self_reported toward passed, folding
    # token into 0, and forgetting the order_notes scan all redden here.


def test_stats_t5_additive_keys_are_optional_backward_compat(corpus):
    """A pre-v0.0.7.1 server payload (keys ABSENT) still validates — the
    required list was untouched by the amendment (R7 convention).
    v0.0.8 T2 extends the same proof: the SIX new deep-aggregation faces
    are optional too — a pre-v0.0.8 payload deletes them and validates."""
    body = corpus.get("/api/v1/stats").json()
    for k in ("runs_with_verification", "verification", "rework_count",
              "tool_calls_total", "avg_step_duration_ms", "missing",
              "by_tool", "worker_perf", "failure_facets", "bottleneck",
              "trends", "tokens"):
        del body[k]
    validate("StatsResponse", body)


def test_stats_t5_no_single_run_trend_claim(corpus):
    """brief §5: 不可用單一 Run 推論——the payload ships COUNTS and
    DENOMINATORS only; no rates/percents fields may ever enter.
    v0.0.8 T2 AMENDMENT (plan Task 2): trends IS now a shipped face —
    the pin's LAW survives narrowed: the trends buckets carry absolute
    COUNTS only (runs_n/failed_n/tool_calls/tokens), never rates, and
    the v0.0.7.1 ban on derived-percentage fields holds corpus-wide."""
    body = corpus.get("/api/v1/stats").json()
    blob = json.dumps(body)
    assert "rate" not in blob and "%" not in blob
    for bucket in body["trends"]["buckets"]:
        assert set(bucket) == {"ts", "runs_n", "failed_n", "tool_calls",
                               "tokens_in", "tokens_out"}
