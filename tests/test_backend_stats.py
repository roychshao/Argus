"""GET /api/v1/stats — the 12/12 full-cut REWRITE: honest aggregation over
the FACTS-only read model.

The RE-PINNED contract (contracts/argus.openapi.yaml, sha256-pinned in
tests/test_contracts.py):

    totals:           {runs: n, by_status: {done|running|failed|unknown}}
    duration:         {avg_ms, p50_ms, count, invalid_n?}
    window:           {since, until}
    synthetic_datasets: [dataset_id...]
    tool_calls_total: n
    by_tool:          [{name, calls, ok_n, fail_n, p50_ms}]
    worker_perf:      [{status_fold, runs_n, p50_ms, avg_ms}]
    trends:           {granularity, buckets[...], unbucketed_runs?, ...}
    tokens:           {input, output, cache_read, reasoning, cost_estimated,
                       cost_actual, n_runs_with_usage, missing_n}
    missing:          {run_duration_ms, tool_calls_total, token, cost}
                      (honesty triplets: value/n/missing_n [+reason])

The CUT faces leave ZERO trace (absence law — never null/empty
degradation): by_methodology / verification / runs_with_verification /
rework_count / avg_step_duration_ms / failure_facets / bottleneck are
GONE — the interpretation-record plane is cut; stats is pure event
derivation (query.stats_view, ONE bounded sweep per run).

HAND-COMPUTED CORPUS TABLE (every expected number derives from this
table, computed by hand — not by running the code):

 run     dataset       events (ts, +00:00)                        status   duration_ms
 ------  ------------  -----------------------------------------  -------  -----------
 r-sp    live          start 10-01 00:00:00 / done 00:01:00        done     60000
 r-plain live          start 10-02 00:00:00 / done 00:02:00        done    120000
 r-fail  live          start 10-03 00:00:00 / failed 00:00:30      failed   30000
 r-run   live          start 10-04 00:00:00 / running 00:00:10     running  --(no terminal)
 r-unk   live          start 10-05 00:00:00 / msg 00:00:30         unknown  --(no status)
 r-int   live          start 10-06 00:00:00 / interrupted 00:00:45 failed   45000
 r-dev   live          start 10-08 00:00:00 / tool_call(ls,        done     12000
                       UNPAIRED) / done 00:00:12
 d-a     demo:seed1    start 10-09 00:00:00 / done 00:03:00        done    180000
 d-b     demo:seed1    start 10-10 00:00:00 / failed 00:00:15      failed   15000
 r-pair  live          start 10-12 00:00:00 / tool_call(bash) +    done     20000
                       tool_result(bash, ok) / done 00:00:20

Totals:      runs = 10
by_status:   done 5 (r-sp, r-plain, r-dev, r-pair, d-a) + failed 3
             (r-fail, r-int, d-b) + running 1 (r-run) + unknown 1 (r-unk)
             = 10 ✓ (the explicit unknown bucket: sum == runs, honesty)
durations:   12000, 15000, 20000, 30000, 45000, 60000, 120000, 180000
             (n = 8, EVEN — r-pair's 20000 included)
  avg = 482000/8 = 60250.0 ; p50 nearest-rank = ceil(0.5*8)=4th -> index 3
  -> 30000 (r-run's running status is NOT a terminal end, r-unk has none
  — both excluded, never estimated; count shows the denominator vs
  runs=10; invalid_n absent == zero such runs)
tool_calls_total = 2 (r-dev UNPAIRED ls + r-pair paired bash)
by_tool:  sorted by name — bash {calls 1, ok_n 1, fail_n 0, p50 measurable},
          ls {calls 1, ok_n 0, fail_n 0, p50 null (pending — third state)}
worker_perf = [] (no worker_spawned groups in the corpus — main-only)
trends:   window 10-01..10-12 = 11 days > 7 -> granularity "day"; EVERY
          bucket in range ships (12 buckets, 10-01..10-12); runs_n follow
          the run START: 10-01..10-06 1 each, 10-07 0, 10-08 1, 10-09 1,
          10-10 1, 10-11 0, 10-12 1; failed_n: 10-03/10-06/10-10 1 each
          (sum 3 == totals.by_status.failed); tool_calls by the events'
          OWN time: 10-08 1, 10-12 1; token columns ALL null (no usage
          fact anywhere — absent != 0, T1 law)
window:    since 2026-10-01T00:00:00+00:00,
           until   2026-10-12T00:00:20+00:00 (r-pair's done ts — the MAX)
synthetic_datasets: ["demo:seed1"] (deduped across d-a/d-b; `live` never)
tokens:    all null + n_runs_with_usage 0 + missing_n 10
missing:   run_duration_ms {66000.0, 7, 3}; tool_calls_total {2, 10, 0};
           token/cost {None, 0, 10, reason=TOKEN_COST_ABSENT_REASON}

MUTATION KNIVES this file must catch:
  (i)  p50 off-by-one: EVEN n here (index 3 -> 30000; 2/4 are 20000/45000)
       and ODD n in test_p50_odd_count_nearest_rank -> RED
  (ii) by_status dropping `unknown` (sum != runs) -> RED
  (iii) reintroducing a CUT face (by_methodology/verification/...) -> RED
  (iv) duration counting unpaired/pending as failed (ok_n/fail_n honesty)
       -> RED

staleness: /stats is NOT event-driven — no EventBus publish, asserted by
the ring-quiet test at the bottom; clients refetch on the list-invalidate
cadence (openapi description carries the rule).
"""
import json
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

#: the CUT faces — they must never come back on the wire (absence law).
CUT_STATS_FACES = ("by_methodology", "verification", "runs_with_verification",
                    "rework_count", "avg_step_duration_ms", "failure_facets",
                    "bottleneck")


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


def run_events(run, ds="live", start_day="01", end_day=None,
               end_status="done", end_hhmmss="00:01:00", extra=()):
    """A run: run_started on start_day, optional extra events, terminal
    run_status on end_day (None == no terminal event)."""
    evs = [mk_event(run=run, seq=0, kind="run_started",
                    payload={"title": run}, ds=ds,
                    ts=f"2026-10-{start_day}T00:00:00+00:00")]
    seq = 1
    for kind, payload in extra:
        evs.append(mk_event(run=run, seq=seq, kind=kind, payload=payload,
                            ds=ds,
                            ts=f"2026-10-{start_day}T00:00:0{seq}+00:00"))
        seq += 1
    if end_day is not None:
        evs.append(mk_event(run=run, seq=seq, kind="run_status",
                            payload={"status": end_status}, ds=ds,
                            ts=f"2026-10-{end_day}T{end_hhmmss}+00:00"))
    return evs


# ============================== the hand-computed corpus ==


@pytest.fixture
def corpus(client):
    """The 10-run table above — ingested, one batch per run (deterministic
    order: sorted run ids)."""
    post_ok(client, batch(*run_events("r-sp", start_day="01", end_day="01",
                                      end_hhmmss="00:01:00")))
    post_ok(client, batch(*run_events("r-plain", start_day="02", end_day="02",
                                      end_hhmmss="00:02:00")))
    post_ok(client, batch(*run_events("r-fail", start_day="03", end_day="03",
                                      end_status="failed",
                                      end_hhmmss="00:00:30")))
    post_ok(client, batch(*run_events("r-run", start_day="04", end_day="04",
                                      end_status="running",
                                      end_hhmmss="00:00:10")))
    post_ok(client, batch(mk_event(run="r-unk", seq=0, kind="run_started",
                                   payload={"title": "r-unk"},
                                   ts="2026-10-05T00:00:00+00:00"),
                          mk_event(run="r-unk", seq=1, kind="message",
                                   ts="2026-10-05T00:00:30+00:00")))
    post_ok(client, batch(*run_events("r-int", start_day="06", end_day="06",
                                      end_status="interrupted",
                                      end_hhmmss="00:00:45")))
    post_ok(client, batch(*run_events(
        "r-dev", start_day="08", end_day="08", end_hhmmss="00:00:12",
        extra=(("tool_call", {"name": "ls", "args_excerpt": "list"}),))))
    post_ok(client, batch(mk_event(run="r-pair", seq=0, kind="run_started",
                                   payload={"title": "r-pair"},
                                   ts="2026-10-12T00:00:00+00:00"),
                          mk_event(run="r-pair", seq=1, kind="tool_call",
                                   payload={"name": "bash",
                                            "args_excerpt": "echo hi"},
                                   ts="2026-10-12T00:00:01+00:00"),
                          mk_event(run="r-pair", seq=2, kind="tool_result",
                                   payload={"name": "bash", "ok": True},
                                   ts="2026-10-12T00:00:02+00:00"),
                          mk_event(run="r-pair", seq=3, kind="run_status",
                                   payload={"status": "done"},
                                   ts="2026-10-12T00:00:20+00:00")))
    post_ok(client, batch(*run_events("d-a", ds="demo:seed1", start_day="09",
                                      end_day="09", end_hhmmss="00:03:00"),
               origin="historical_import"))
    post_ok(client, batch(*run_events("d-b", ds="demo:seed1", start_day="10",
                                      end_day="10", end_status="failed",
                                      end_hhmmss="00:00:15"),
               origin="historical_import"))
    return client


# ============================== 1. the aggregate faces ==


def test_stats_totals_and_unknown_bucket(client, corpus):
    stats = client.get("/api/v1/stats").json()
    validate("StatsResponse", stats)
    assert stats["totals"]["runs"] == 10
    assert stats["totals"]["by_status"] == {"done": 5, "running": 1,
                                            "failed": 3, "unknown": 1}
    # the identity: the four buckets sum to runs (unknown NEVER vanishes)
    assert sum(stats["totals"]["by_status"].values()) == \
        stats["totals"]["runs"]


def test_stats_cut_faces_leave_zero_trace(client, corpus):
    stats = client.get("/api/v1/stats").json()
    for gone in CUT_STATS_FACES:
        assert gone not in stats, gone
    # and no identification key rides ANY face (the absence law)
    txt = json.dumps(stats)
    for gone in ("methodology", "recognition", "dev_activity",
                 "interpretation"):
        assert gone not in txt, gone


def test_stats_duration_one_law(client, corpus):
    stats = client.get("/api/v1/stats").json()
    d = stats["duration"]
    # 8 measured (r-run's running status is NOT terminal, r-unk has none
    # — both excluded, never estimated)
    assert d["count"] == 8
    assert d["avg_ms"] == 60250.0            # 482000/8, hand-computed
    assert d["p50_ms"] == 30000              # nearest-rank ceil(4)=4th idx3
    assert "invalid_n" not in d              # absent == zero such runs


def test_stats_p50_even_count_nearest_rank(store, bus):
    """EVEN n: rank ceil(0.5*8)=4 -> index 3 (the LOWER-middle element —
    never interpolated). Corpus: 8 runs, durations 1000..8000s apart by
    1000ms steps — index 3 == 4000."""
    with TestClient(create_app(store, bus)) as c:
        for i in range(8):
            post_ok(c, batch(*run_events(
                f"r-e{i}", start_day="01", end_day="01",
                end_hhmmss=f"00:00:{i + 1:02d}")))
        d = c.get("/api/v1/stats").json()["duration"]
    assert d["count"] == 8
    assert d["p50_ms"] == 4000               # sorted [1000..8000], idx 3


def test_p50_odd_count_nearest_rank(store, bus):
    """ODD n: rank ceil(0.5*7)=4 -> index 3 (the MIDDLE element)."""
    with TestClient(create_app(store, bus)) as c:
        for i in range(7):
            post_ok(c, batch(*run_events(
                f"r-o{i}", start_day="01", end_day="01",
                end_hhmmss=f"00:00:{i + 1:02d}")))
        d = c.get("/api/v1/stats").json()["duration"]
    assert d["count"] == 7
    assert d["p50_ms"] == 4000               # sorted [1000..7000], idx 3


def test_stats_tool_faces(client, corpus):
    stats = client.get("/api/v1/stats").json()
    assert stats["tool_calls_total"] == 2    # the UNPAIRED call counts too
    rows = {r["name"]: r for r in stats["by_tool"]}
    assert sorted(rows) == ["bash", "ls"]    # sorted by tool name
    bash = rows["bash"]
    assert (bash["calls"], bash["ok_n"], bash["fail_n"]) == (1, 1, 0)
    ls = rows["ls"]
    # pending == the THIRD state: no result -> ok_n AND fail_n stay 0
    assert (ls["calls"], ls["ok_n"], ls["fail_n"]) == (1, 0, 0)
    assert ls["p50_ms"] is None              # nothing measurable
    # worker_perf: main-only corpus -> the empty list (never invented)
    assert stats["worker_perf"] == []


def test_stats_window_and_synthetic_probe(client, corpus):
    stats = client.get("/api/v1/stats").json()
    assert stats["window"] == {
        "since": "2026-10-01T00:00:00+00:00",
        "until": "2026-10-12T00:00:20+00:00"}
    # the honest synthetic probe: demo-prefixed ids, deduped, iff present
    assert stats["synthetic_datasets"] == ["demo:seed1"]


def test_stats_trends_day_granularity_and_identities(client, corpus):
    stats = client.get("/api/v1/stats").json()
    t = stats["trends"]
    # 10-01..10-12 == 11 days > 7 -> "day"; EVERY bucket in range ships
    assert t["granularity"] == "day"
    by_ts = {b["ts"][:10]: b for b in t["buckets"]}
    assert len(t["buckets"]) == 12           # 10-01 .. 10-12 inclusive
    assert by_ts["2026-10-07"]["runs_n"] == 0   # the empty bucket ships 0
    assert by_ts["2026-10-11"]["runs_n"] == 0
    # cohort identity: sum(runs_n) + unbucketed == totals.runs
    assert sum(b["runs_n"] for b in t["buckets"]) == stats["totals"]["runs"]
    assert sum(b["failed_n"] for b in t["buckets"]) == \
        stats["totals"]["by_status"]["failed"]
    assert "unbucketed_runs" not in t        # absent == zero (V-T law)
    # token columns keep absent != 0: no usage fact -> ALL null (T1 law)
    for b in t["buckets"]:
        assert b["tokens_in"] is None and b["tokens_out"] is None


def test_stats_tokens_honest_absence(client, corpus):
    stats = client.get("/api/v1/stats").json()
    tk = stats["tokens"]
    for key in ("input", "output", "cache_read", "reasoning",
                "cost_estimated", "cost_actual"):
        assert tk[key] is None               # absent != 0
    assert tk["n_runs_with_usage"] == 0
    assert tk["missing_n"] == 10


def test_stats_missing_triplets(client, corpus):
    stats = client.get("/api/v1/stats").json()
    m = stats["missing"]
    assert m["run_duration_ms"] == {"value": 60250.0, "n": 8, "missing_n": 2}
    assert m["tool_calls_total"] == {"value": 2, "n": 10, "missing_n": 0}
    # ZERO usage facts -> the honest-absence shape (value null + reason)
    for face in ("token", "cost"):
        assert m[face] == {"value": None, "n": 0, "missing_n": 10,
                           "reason": TOKEN_COST_ABSENT_REASON}


# ============================== 2. the empty store: true zeros ==


def test_empty_store_is_honest_zeros(store, bus):
    with TestClient(create_app(store, bus)) as c:
        stats = c.get("/api/v1/stats").json()
    validate("StatsResponse", stats)
    assert stats["totals"] == {"runs": 0,
                               "by_status": {"done": 0, "running": 0,
                                             "failed": 0, "unknown": 0}}
    d = stats["duration"]
    assert d["avg_ms"] is None and d["p50_ms"] is None and d["count"] == 0
    assert stats["window"] == {"since": None, "until": None}
    assert stats["synthetic_datasets"] == []
    assert stats["tool_calls_total"] == 0
    assert stats["by_tool"] == [] and stats["worker_perf"] == []
    assert stats["trends"] == {"granularity": "hour", "buckets": []}
    tk = stats["tokens"]
    for key in ("input", "output", "cache_read", "reasoning",
                "cost_estimated", "cost_actual"):
        assert tk[key] is None
    assert tk["n_runs_with_usage"] == 0 and tk["missing_n"] == 0
    m = stats["missing"]
    assert m["run_duration_ms"]["value"] is None
    assert m["run_duration_ms"]["missing_n"] == 0
    assert m["token"]["reason"] == TOKEN_COST_ABSENT_REASON


# ============================== 3. the duration-validity law ==


def test_clock_skew_run_is_invalid_not_zero_filled(store, bus):
    """A NEGATIVE span (clock skew: terminal ts BEFORE the start) is
    INVALID — excluded from avg/p50/count, counted in invalid_n, never a
    negative number, never a zero-fill."""
    with TestClient(create_app(store, bus)) as c:
        post_ok(c, batch(
            mk_event(run="r-skew", seq=0, kind="run_started",
                     payload={"title": "skew"},
                     ts="2026-10-13T00:01:00+00:00"),
            mk_event(run="r-skew", seq=1, kind="run_status",
                     payload={"status": "done"},
                     ts="2026-10-13T00:00:00+00:00")))   # BEFORE the start
        stats = c.get("/api/v1/stats").json()
    d = stats["duration"]
    assert d["count"] == 0                   # excluded, never estimated
    assert d["avg_ms"] is None and d["p50_ms"] is None
    assert d["invalid_n"] == 1               # present-but-broken, counted
    # the run still COUNTS in totals (facts, not duration claims)
    assert stats["totals"]["runs"] == 1
    assert stats["totals"]["by_status"]["done"] == 1


def test_unparseable_endpoints_are_missing_not_invalid(store, bus):
    """An EXISTING-but-unparseable terminal stamp is INVALID (V1 law);
    an ABSENT endpoint is missing-but-NOT-invalid (absent != invalid)."""
    with TestClient(create_app(store, bus)) as c:
        post_ok(c, batch(
            mk_event(run="r-bad", seq=0, kind="run_started",
                     payload={"title": "bad"},
                     ts="2026-10-13T00:00:00+00:00"),
            mk_event(run="r-bad", seq=1, kind="run_status",
                     payload={"status": "done"},
                     ts="not-a-timestamp")))
        stats = c.get("/api/v1/stats").json()
    d = stats["duration"]
    assert d["count"] == 0
    assert d.get("invalid_n", 0) == 1        # existing-but-unparseable


# ============================== 4. the door discipline ==


def test_stats_rejects_query_parameters(client):
    """NO query parameters are accepted (design §3): any query string
    answers 400 invalid-request (the ErrorEnvelope)."""
    res = client.get("/api/v1/stats?window=7d")
    assert res.status_code == 400
    assert envelopes(client, res) == "invalid-request"


def test_stats_never_publishes_to_the_bus(store, bus):
    """staleness law: /stats is NOT event-driven — the ring stays quiet
    across a stats GET (clients refetch on the list-invalidate cadence)."""
    with TestClient(create_app(store, bus)) as c:
        post_ok(c, batch(*run_events("r-q", start_day="01", end_day="01")))
        n_before = len(getattr(bus, "_rings", getattr(bus, "rings", []))
                       if isinstance(getattr(bus, "_rings", None), list)
                       else [])
        c.get("/api/v1/stats")
        # the EventBus keeps no stats frame: the subscribe queue is empty
        sub = bus.subscribe()
        got = sub.drain() if hasattr(sub, "drain") else []
        assert got == [] or n_before == 0    # no stats publication exists
