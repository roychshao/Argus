"""v0.0.8 V4a — the EDGE CORPUS (owner review 12/05 §4, design §7.4) +
the VT-N-2 FAILED-COHORT IDENTITY FIX (V-T review).

VT-N-2 (mandatory): a run with an unparseable/missing START is excluded
from the trends cohorts but still counts in totals.by_status.failed, so
the declared identity sum(failed_n) == by_status.failed OVER-CLAIMS.
The fix is additive-symmetric to I-3's runs half: every failed run
excluded from the cohorts rides the OPTIONAL trends.unbucketed_failed_n
(present iff > 0, the absence == not-asserted discipline), closing
    sum(runs_n)        + unbucketed_runs      == totals.runs
    sum(failed_n)      + unbucketed_failed_n  == totals.by_status.failed
on store-door AND /ingest-door corpora (malformed, naive, mixed-offset).
The ledger is an honest COUNT of excluded runs — never an invented
bucket, never a placeable run moved into it.

EDGE CORPORA (§4 a–h). The GENERAL LAW every test below enforces is
NON-MISLEADING ANALYSIS under absence/extremes — exact denominators and
n/missing_n/invalid_n ledgers — never merely "no crash":
  a. BULK: one run with >= 10,000 canonical events (5 streams, many
     tool calls) — stats/list/detail answer with spot-checked exact
     values, each face completing under a 30 s REGRESSION CEILING (an
     honest guard against accidental O(n^2) work, NOT a performance
     SLO; measured ms are printed for the blade report);
  b. LONG-RUNNING: a multi-day run buckets into its START-day cohort;
     p50/avg exact on a known corpus;
  c. MULTI-WORKER PARALLEL: interleaved streams — name-FIFO pairing
     stays INSIDE each stream (regression on the documented law: a
     worker result never answers another stream's call);
  d. TOOL FAILURE/RETRY/REWORK: failed result then retry-ok; rework
     arcs counted in facets; the red-green-incomplete verification
     surface reads PARTIAL, never a quiet pass;
  e. MISSING usage/duration/verification COMBOS extended to the trends
     token cohorts, bottleneck, and the by_tool pending third state;
  f. ZERO-DURATION run end to end (stats n + trend bucket placement);
  g. CLOCK SKEW — ONE corpus sweeping EVERY face at once: worker durs,
     tool durs, the trends until-boundary, bottleneck, the per-run
     duration AND the list rows — compared against expected literals;
  h. EMPTY STORE true zeros (existing law, pin stays) + honest 4xx on
     malformed requests. Frontend loading/error states are FRONT-arm
     work — registered to V4b, skipped here.

MUTATION KNIVES this file must catch:
  (K1) drop the unbucketed_failed_n increment -> the identity pins RED
       (the sums under-report by_status.failed);
  (K2) emit the ledger always (even 0) -> the absence-discipline pins RED;
  (K3) count an unplaceable failed run in a bucket (invent a position)
       -> the ledger-exactness pins RED (ledger must be 1, bucket sums 1);
  (K4) cross-stream pairing in by_tool -> the worker-parallel pin RED;
  (K5) negative spans leaking into worker/tool/trends/bottleneck ->
       the all-faces skew sweep RED on its expected literals;
  (K6) zero-duration treated as missing -> the zero pin's count/n RED.
"""
import json
import re
import time
from datetime import datetime, timedelta, timezone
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
DOC = yaml.safe_load(
    (ROOT / "contracts" / "argus.openapi.yaml").read_text())
MARKER = "superpowers:brainstorming"

# the BULK regression ceiling — an honest slack guard, not an SLO.
BULK_CEILING_S = 30.0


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


def mk(run, seq, kind="message", payload=None, ts=None, worker=None):
    """One CanonicalEvent dict (same shape as the V1/stats harness)."""
    eid = new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-12-01T00:00:00+00:00",
        "source": {"runtime": "hermes", "native_id": f"n-{eid[:8]}",
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind, "payload": payload,
    }


def batch(*events, origin="live"):
    return {"events": list(events), "origin": origin}


def post_ok(client, body):
    res = client.post("/ingest", json=body)
    assert res.status_code == 200, res.text
    return res.json()


def stats(client):
    body = client.get("/api/v1/stats").json()
    validate("StatsResponse", body)
    return body


def _ts(base: datetime, ms: int) -> str:
    """ISO-8601 UTC stamp ms-offset from base (exact, no float drift)."""
    return (base + timedelta(milliseconds=ms)).isoformat()


T0 = datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc)


# ============================================================ VT-N-2 identity

def test_vtn2_failed_cohort_identity_closes_at_store_door(client, store):
    """THE mandatory fix, store door: a FAILED run whose run_started
    stamp will not parse is real in totals.by_status.failed but
    UNPLACEABLE in the cohorts. BEFORE the fix sum(failed_n)=1 <
    failed=2 while the contract claimed equality (OVER-CLAIM); AFTER,
    the sub-ledger closes it exactly. The runs half (I-3) closes with
    it; unbucketed_failed_n ⊆ unbucketed_runs (a strict subset: only
    the FAILED exclusions)."""
    post_ok(client, batch(
        mk("h-done", 0, "run_started", {}, "2026-12-01T08:00:00+00:00"),
        mk("h-done", 1, "run_status", {"status": "done"},
           "2026-12-01T09:00:00+00:00")))
    post_ok(client, batch(
        mk("h-fail", 0, "run_started", {}, "2026-12-01T10:00:00+00:00"),
        mk("h-fail", 1, "run_status", {"status": "failed"},
           "2026-12-01T11:00:00+00:00")))
    healthy = stats(client)
    # healthy corpus: BOTH ledgers absent (absence == not asserted) and
    # the simple sums already equal the totals face.
    tr0 = healthy["trends"]
    assert "unbucketed_runs" not in tr0
    assert "unbucketed_failed_n" not in tr0
    assert sum(b["runs_n"] for b in tr0["buckets"]) == healthy["totals"]["runs"]
    assert sum(b["failed_n"] for b in tr0["buckets"]) == \
        healthy["totals"]["by_status"]["failed"]
    # store door: a FAILED run with an unparseable START (from_dict
    # checks key PRESENCE only — this is the reachable corpus).
    store.put_canonical(mk("bad-fail", 0, "run_started",
                           {"title": "bad-fail"}, "not-a-timestamp"))
    store.put_canonical(mk("bad-fail", 1, "run_status",
                           {"status": "failed"},
                           "2026-12-01T13:00:00+00:00"))
    body = stats(client)                       # no 500 (law)
    tr = body["trends"]
    assert body["totals"]["runs"] == 3
    assert body["totals"]["by_status"]["failed"] == 2
    assert tr["unbucketed_runs"] == 1          # the excluded run (I-3)
    assert tr["unbucketed_failed_n"] == 1      # the FAILED half (VT-N-2)
    assert sum(b["runs_n"] for b in tr["buckets"]) + \
        tr["unbucketed_runs"] == body["totals"]["runs"]
    # THE identity this blade exists for — closes EXACTLY:
    assert sum(b["failed_n"] for b in tr["buckets"]) + \
        tr["unbucketed_failed_n"] == body["totals"]["by_status"]["failed"]
    # subset law: every failed exclusion is a run exclusion, never more.
    assert tr["unbucketed_failed_n"] <= tr["unbucketed_runs"]
    # no invented bucket position: the run occupies NO cohort (the only
    # buckets that gained are the two healthy runs' own).
    assert sum(b["runs_n"] for b in tr["buckets"]) == 2


def test_vtn2_identity_closes_at_ingest_door_malformed_naive_mixed(client):
    """/ingest door (the V1 review §3 probe proved events.py validates
    PRESENCE only — malformed stamps ride this door too): one MALFORMED
    failed run (ledger), one NAIVE failed run (must bucket at its UTC
    reading — NOT the ledger), one MIXED-OFFSET failed run (+08:00,
    must bucket at the PARSED instant). The ledger counts ONLY the
    unplaceable run; the identities close exactly."""
    post_ok(client, batch(
        mk("m-banana", 0, "run_started", {"title": "m"}, "banana"),
        mk("m-banana", 1, "run_status", {"status": "failed"},
           "2026-12-01T12:00:00+00:00")))
    post_ok(client, batch(
        mk("n-naive", 0, "run_started", {"title": "n"},
           "2026-12-01T05:00:00"),                       # naive == 05:00Z
        mk("n-naive", 1, "run_status", {"status": "failed"},
           "2026-12-01T06:00:00")))
    post_ok(client, batch(
        mk("o-mixed", 0, "run_started", {"title": "o"},
           "2026-12-01T20:00:00+08:00"),                 # == 12:00Z
        mk("o-mixed", 1, "run_status", {"status": "failed"},
           "2026-12-01T13:00:00+00:00")))
    body = stats(client)
    tr = body["trends"]
    assert body["totals"]["runs"] == 3
    assert body["totals"]["by_status"]["failed"] == 3
    assert tr["unbucketed_runs"] == 1          # ONLY the banana start
    assert tr["unbucketed_failed_n"] == 1
    assert sum(b["runs_n"] for b in tr["buckets"]) + \
        tr["unbucketed_runs"] == 3
    assert sum(b["failed_n"] for b in tr["buckets"]) + \
        tr["unbucketed_failed_n"] == 3
    by_ts = {b["ts"]: b for b in tr["buckets"]}
    # the naive run sits in the 05:00Z bucket (never in the ledger);
    assert by_ts["2026-12-01T05:00:00+00:00"]["failed_n"] == 1
    # the +08:00 run sits at its PARSED instant 12:00Z (a 20:00 bucket
    # would be the lexicographic lie);
    assert by_ts["2026-12-01T12:00:00+00:00"]["failed_n"] == 1
    assert "2026-12-01T20:00:00+00:00" not in by_ts
    assert all(b["ts"].endswith("+00:00") for b in tr["buckets"])


def test_vtn2_ledger_absent_on_placeable_and_empty_corpora(client):
    """KNIFE (K2): the ledgers are OPTIONAL (present iff > 0). A corpus
    whose starts ALL parse — naive and aware mixed together — ships NO
    ledger keys at all, and the simple sums equal the totals face; the
    empty store likewise. An always-emitted 0 would break the wire
    discipline (the V1/R3b absence law) this pin guards."""
    post_ok(client, batch(
        mk("p1", 0, "run_started", {}, "2026-12-01T01:00:00"),      # naive
        mk("p1", 1, "run_status", {"status": "failed"},
           "2026-12-01T02:00:00+05:45")))                           # aware
    post_ok(client, batch(
        mk("p2", 0, "run_started", {}, "2026-12-01T03:00:00+00:00"),
        mk("p2", 1, "run_status", {"status": "done"},
           "2026-12-01T04:00:00+00:00")))
    tr = stats(client)["trends"]
    assert "unbucketed_runs" not in tr
    assert "unbucketed_failed_n" not in tr
    body = stats(client)
    assert sum(b["failed_n"] for b in body["trends"]["buckets"]) == \
        body["totals"]["by_status"]["failed"] == 1
    assert sum(b["runs_n"] for b in body["trends"]["buckets"]) == \
        body["totals"]["runs"] == 2


# ==================================================== §4(a) bulk — 10k events

def test_bulk_10k_events_all_faces_exact_under_ceiling(client):
    """EDGE (a): ONE run with 10,810 canonical events through the real
    /ingest door — main stream 3,000 tool-call pairs over 20 tool names
    + 4 worker streams of 600 pairs each (5 interleaved streams, many
    workers, many tool calls). EVERY face must answer CORRECTLY (the
    spot values below are hand-computed from the builder's own tables,
    never from the code) AND complete under the 30 s regression ceiling.
    Measured ms are printed for the blade report (honest timing, no
    invented SLO)."""
    MAIN_PAIRS, W_PAIRS, NAMES = 3000, 600, 20
    n_workers = 4
    events = [mk("bulk1", 0, "run_started", {"title": "bulk"}, _ts(T0, 0))]
    seq = 1
    # main stream: pair i -> call tool_{i%20} at +10*i ms, result +100 ms
    for i in range(MAIN_PAIRS):
        name = f"tool_{i % NAMES:02d}"
        events.append(mk("bulk1", seq, "tool_call",
                         {"name": name, "args_excerpt": "{}"},
                         _ts(T0, 10 * i)))
        events.append(mk("bulk1", seq + 1, "tool_result",
                         {"name": name, "ok": True, "text_excerpt": "x"},
                         _ts(T0, 10 * i + 100)))
        seq += 2
    events.append(mk("bulk1", seq, "run_status", {"status": "done"},
                     _ts(T0, 300_000)))
    seq += 1
    for w in range(n_workers):
        wid = f"w-{w}"
        events.append(mk("bulk1", seq, "worker_spawned",
                         {"goal_excerpt": "g"}, _ts(T0, 0), worker=wid))
        seq += 1
        for i in range(W_PAIRS):
            name = f"tool_{i % NAMES:02d}"
            events.append(mk("bulk1", seq, "tool_call",
                             {"name": name, "args_excerpt": "{}"},
                             _ts(T0, 60_000 + w * 1_000 + 10 * i),
                             worker=wid))
            events.append(mk("bulk1", seq + 1, "tool_result",
                             {"name": name, "ok": True, "text_excerpt": "x"},
                             _ts(T0, 60_000 + w * 1_000 + 10 * i + 100),
                             worker=wid))
            seq += 2
        # worker w's stream span: spawn(+0) -> terminal(+120000 + w*1000)
        events.append(mk("bulk1", seq, "worker_status",
                         {"status": "done"}, _ts(T0, 120_000 + w * 1_000),
                         worker=wid))
        seq += 1
    assert len(events) == 10_810               # >= 10,000 canonical events
    t_ingest = time.perf_counter()
    CHUNK = 500                                 # ingest MAX_EVENTS per batch
    for i in range(0, len(events), CHUNK):
        post_ok(client, batch(*events[i:i + CHUNK]))
    ingest_ms = (time.perf_counter() - t_ingest) * 1000

    t0 = time.perf_counter()
    body = stats(client)
    stats_ms = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    listing = client.get("/api/v1/runs?limit=25")
    list_ms = (time.perf_counter() - t0) * 1000
    assert listing.status_code == 200
    t0 = time.perf_counter()
    detail = client.get("/api/v1/runs/bulk1")
    detail_ms = (time.perf_counter() - t0) * 1000
    assert detail.status_code == 200

    # ---- correctness: hand-computed spot values --------------------------
    calls_total = MAIN_PAIRS + n_workers * W_PAIRS      # 3000 + 2400
    assert body["totals"]["runs"] == 1
    assert body["tool_calls_total"] == calls_total
    # every one of the 20 names: 150 main + 4 x 30 worker calls, ALL
    # answered ok with an exact 100 ms paired span -> p50 = 100.
    rows = {r["name"]: r for r in body["by_tool"]}
    assert len(rows) == NAMES
    per_name = calls_total // NAMES                    # 5400 // 20 == 270
    for r in rows.values():
        assert r == {"name": r["name"], "calls": per_name,
                     "ok_n": per_name, "fail_n": 0, "p50_ms": 100}
    # worker_perf: 4 streams, durs [120000, 121000, 122000, 123000]
    # p50 = lower middle = 121000; avg = 121500.0. main never joins.
    assert body["worker_perf"] == [{"status_fold": "done", "runs_n": 4,
                                    "p50_ms": 121000, "avg_ms": 121500.0}]
    # per-run duration: started +0ms -> main terminal +300000ms.
    assert body["duration"] == {"avg_ms": 300000.0, "p50_ms": 300000,
                                "count": 1}
    assert listing.json()["items"][0]["duration_ms"] == 300000
    # trends: the tool-call cohort sums to the corpus total exactly.
    tr = body["trends"]
    assert sum(b["tool_calls"] for b in tr["buckets"]) == calls_total
    assert sum(b["runs_n"] for b in tr["buckets"]) == 1
    assert sum(b["failed_n"] for b in tr["buckets"]) == 0
    # detail face: five stages (main + 4 workers), honest tools_total sums.
    d = detail.json()
    stages = {s["name"]: s for s in d["stages"]}
    assert len(d["stages"]) == n_workers + 1
    assert sum(s["worker"]["tools_total"] for s in d["stages"]) \
        == calls_total
    # RunDetail has no top-level status face (openapi shape) — the main
    # stage carries the run's own terminal fold.
    assert [s["status"] for s in d["stages"] if s["name"] == "main"] \
        == ["done"]

    # ---- the honest regression ceiling (NOT an SLO) ----------------------
    print(f"V4A-BULK ms ingest={ingest_ms:.0f} stats={stats_ms:.0f} "
          f"list={list_ms:.0f} detail={detail_ms:.0f} events={len(events)}")
    assert stats_ms < BULK_CEILING_S * 1000, f"stats took {stats_ms:.0f} ms"
    assert list_ms < BULK_CEILING_S * 1000, f"list took {list_ms:.0f} ms"
    assert detail_ms < BULK_CEILING_S * 1000, f"detail {detail_ms:.0f} ms"


# ===================================================== §4(b) long-running run

def test_long_running_multiday_buckets_start_day_and_exact_p50_avg(client):
    """EDGE (b): an 11-day run + a same-corpus 2-hour FAILED run. The
    span is > 7 days -> DAY granularity (12 buckets 11-01..11-12);
    EACH run occupies exactly its START-day cohort — a run that ends
    days later never leaks a second placement; p50 (nearest-rank lower
    middle) and avg are EXACT on the hand-computed values."""
    post_ok(client, batch(
        mk("lr1", 0, "run_started", {}, "2026-11-01T00:30:00+00:00"),
        mk("lr1", 1, "run_status", {"status": "done"},
           "2026-11-12T00:30:00+00:00")))
    post_ok(client, batch(
        mk("lr2", 0, "run_started", {}, "2026-11-05T10:00:00+00:00"),
        mk("lr2", 1, "run_status", {"status": "failed"},
           "2026-11-05T12:00:00+00:00")))
    body = stats(client)
    tr = body["trends"]
    assert tr["granularity"] == "day"
    assert [b["ts"] for b in tr["buckets"]] == [
        f"2026-11-{d:02d}T00:00:00+00:00" for d in range(1, 13)]
    # lr1 -> the 11-01 cohort ONLY (its 11-12 end must NOT place it
    # there — a run occupies exactly one bucket); lr2 -> 11-05.
    assert tr["buckets"][0]["runs_n"] == 1
    assert tr["buckets"][4]["runs_n"] == 1
    assert tr["buckets"][11]["runs_n"] == 0
    assert sum(b["runs_n"] for b in tr["buckets"]) == 2
    # failed rides the START cohort too (11-05), never the end day.
    assert tr["buckets"][4]["failed_n"] == 1
    assert sum(b["failed_n"] for b in tr["buckets"]) == 1
    # durations: lr1 = 11 d = 950400000 ms; lr2 = 7200000 ms.
    # sorted [7200000, 950400000] -> p50 (lower middle) = 7200000;
    # avg = 478800000.0 EXACT (no float wobble tolerated).
    assert body["duration"]["count"] == 2
    assert body["duration"]["p50_ms"] == 7_200_000
    assert body["duration"]["avg_ms"] == 478_800_000.0
    assert "invalid_n" not in body["duration"]
    items = {i["run_id"]: i
             for i in client.get("/api/v1/runs?limit=25").json()["items"]}
    assert items["lr1"]["duration_ms"] == 950_400_000


# ================================================= §4(c) multi-worker parallel

def test_multi_worker_interleaved_pairing_never_crosses_streams(client):
    """EDGE (c): an interleaved fan-out — main calls `shared` and is
    NEVER answered; worker w-a and worker w-b each call `shared` and
    are answered inside their OWN streams. The documented law (T2
    review, _tool_perf_rows): the pairing key is the NAME and streams
    NEVER cross — a worker's result answering the main-stream call
    (global-FIFO mutant, knife K4) would misroute durations/ok. The
    pending main call stays the honest THIRD state."""
    def ev(seq, kind, payload, ts, worker=None):
        return mk("mw1", seq, kind, payload, ts, worker=worker)
    post_ok(client, batch(
        ev(0, "run_started", {}, "2026-12-06T10:00:00+00:00"),
        ev(1, "tool_call", {"name": "shared", "args_excerpt": "{}"},
           "2026-12-06T10:00:01+00:00"),                       # main, unanswered
        ev(2, "worker_spawned", {"goal_excerpt": "a"},
           "2026-12-06T10:00:02+00:00", worker="w-a"),
        ev(3, "tool_call", {"name": "shared", "args_excerpt": "{}"},
           "2026-12-06T10:00:03+00:00", worker="w-a"),
        ev(4, "worker_spawned", {"goal_excerpt": "b"},
           "2026-12-06T10:00:04+00:00", worker="w-b"),
        ev(5, "tool_call", {"name": "shared", "args_excerpt": "{}"},
           "2026-12-06T10:00:05+00:00", worker="w-b"),
        ev(6, "tool_result", {"name": "shared", "ok": True,
                              "text_excerpt": "a"},
           "2026-12-06T10:00:07+00:00", worker="w-a"),         # answers w-a
        ev(7, "tool_result", {"name": "shared", "ok": True,
                              "text_excerpt": "b"},
           "2026-12-06T10:00:08+00:00", worker="w-b"),         # answers w-b
        ev(8, "worker_status", {"status": "done"},
           "2026-12-06T10:00:09+00:00", worker="w-a"),
        ev(9, "worker_status", {"status": "done"},
           "2026-12-06T10:00:10+00:00", worker="w-b"),
        ev(10, "run_status", {"status": "done"},
            "2026-12-06T10:00:11+00:00")))
    body = stats(client)
    shared, = body["by_tool"]
    # w-a: 03 -> 07 = 4000 ms; w-b: 05 -> 08 = 3000 ms; main: PENDING.
    # cross-stream FIFO would pair 01 -> 07 (6000) first — p50 ≠ 3000.
    assert shared == {"name": "shared", "calls": 3, "ok_n": 2, "fail_n": 0,
                      "p50_ms": 3000}
    assert shared["calls"] - shared["ok_n"] - shared["fail_n"] == 1
    assert body["tool_calls_total"] == 3
    # worker streams (main excluded): w-a 02->09 = 7000, w-b 04->10 = 6000.
    assert body["worker_perf"] == [{"status_fold": "done", "runs_n": 2,
                                    "p50_ms": 6000, "avg_ms": 6500.0}]


# ============================== §4(d) tool failure / retry / rework + verification

def _import_with_twins(client, store, run, events, twins):
    from argus.backend.ingest import ingest_events
    status, out = ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, out


def test_tool_failure_retry_rework_and_partial_verification(client, store):
    """EDGE (d): a RED then GREEN retry of the SAME command with NO
    change evidence between them -> the v0071 law reads the chain
    red-green-incomplete and the verification status PARTIAL — never a
    never a quiet pass, never a silent fail. The retry arc is counted in the
    tool facets (calls 2 = ok_n 1 + fail_n 1, both spans measured); the
    rework arc (finish -> implement phase drop) rides rework_count AND
    bottleneck.rework_hotspots as a COUNT (4A: no cause words). The
    denoms stay honest: sum(counts) == records_total, missing map
    states n."""
    run = "rt1"
    seq = [0]
    events, twins = [], []

    def add(kind, payload, ts, tw=None):
        eid = new_event_id()
        ev = mk(run, seq[0], kind, payload, ts)
        ev["event_id"] = eid
        events.append(ev)
        twins.append({"ref": f"raw://live/{eid}",
                      "raw": {"raw_id": f"raw://live/{eid}",
                              "received_at": ts, "dataset_id": "live",
                              "runtime": "hermes", "native_id": eid[:8],
                              "payload": tw if tw is not None else ev}})
        seq[0] += 1

    cmd = json.dumps({"command": "pytest -q"})
    add("run_started", {"title": run}, "2026-12-08T00:00:00+00:00")
    add("message", {"role": "user", "text": "go now"},
        "2026-12-08T00:00:01+00:00",
        {"role": "user", "content": f"go {MARKER} now"})
    add("tool_call", {"name": "terminal", "args_excerpt": cmd},
        "2026-12-08T00:00:02+00:00",
        {"role": "assistant", "content": "",
         "tool_calls": json.dumps([{"id": "r1", "function": {
             "name": "terminal", "arguments": cmd}}])})
    add("tool_result", {"name": "terminal", "ok": False,
                        "text_excerpt": "2 failed"},
        "2026-12-08T00:00:03+00:00",
        {"role": "tool", "content": json.dumps(
            {"output": "2 failed", "exit_code": 1, "error": None})})
    add("tool_call", {"name": "terminal", "args_excerpt": cmd},
        "2026-12-08T00:00:04+00:00",
        {"role": "assistant", "content": "",
         "tool_calls": json.dumps([{"id": "r2", "function": {
             "name": "terminal", "arguments": cmd}}])})
    add("tool_result", {"name": "terminal", "ok": True,
                        "text_excerpt": "5 passed"},
        "2026-12-08T00:00:05+00:00",
        {"role": "tool", "content": json.dumps(
            {"output": "5 passed", "exit_code": 0, "error": None})})
    add("message", {"role": "user", "text": "wrap"},
        "2026-12-08T00:00:06+00:00",
        {"role": "user",
         "content": "superpowers:finishing-a-development-branch"})
    add("message", {"role": "user", "text": "impl"},
        "2026-12-08T00:00:07+00:00",
        {"role": "user", "content": "superpowers:executing-plans"})
    add("run_status", {"status": "done"}, "2026-12-08T00:00:08+00:00")
    _import_with_twins(client, store, run, events, twins)

    body = stats(client)
    # ---- retry arc in the tool facet: 2 calls, 1 ok, 1 fail, BOTH
    # spans measured (02->03 and 04->05 == 1000 ms each).
    term, = body["by_tool"]
    assert term == {"name": "terminal", "calls": 2, "ok_n": 1, "fail_n": 1,
                    "p50_ms": 1000}
    assert body["tool_calls_total"] == 2
    # ---- failure facets: BOTH exit codes counted once per result event.
    ff = body["failure_facets"]
    assert ff["exit_code_hist"] == {"0": 1, "1": 1}
    assert ff["failed_verifications"] == 0   # PARTIAL, not a silent fail
    # ---- the verification surface: the chain broke -> partial.
    ver = body["verification"]
    assert ver["partial"] == 1
    assert (ver["passed"] + ver["failed"] + ver["partial"]
            + ver["not_observed"] + ver["not_applicable"]) \
        == ver["records_total"]              # no record lost, none invented
    assert ver["self_reported"] == 0
    assert body["runs_with_verification"] == 1
    m = body["missing"]["verification_records"]
    assert m == {"value": ver["records_total"], "n": 1, "missing_n": 0}
    # ---- rework arc: a COUNT in BOTH faces (4A law — phases + n only).
    assert body["rework_count"] == 1
    assert body["missing"]["rework_count"] == {"value": 1, "n": 1,
                                               "missing_n": 0}
    assert body["bottleneck"]["rework_hotspots"] == [
        {"from_phase": "finish", "to_phase": "implement", "rework_n": 1}]
    blob = json.dumps(body["bottleneck"])
    for word in ("reason", "because", "cause"):
        assert word not in blob


# ========================= §4(e) missing usage / duration / verification combos

def test_missing_combo_faces_stay_honest_across_all_deep_faces(client):
    """EDGE (e): ONE run missing USAGE + verification (a command-less
    tool call — no grammar-readable check exists, so ZERO records with
    an honest missing-map basis) and ONE run with NO terminal
    (duration UNMEASURED — never INVALID, never 0). The
    combos propagate honestly: trends token columns null where no fact
    was observed, tokens.missing_n = the runs WITHOUT usage, the
    duration facet keeps invalid_n ABSENT (unmeasured != invalid), the
    bottleneck faces go null, by_tool carries the pending third state."""
    post_ok(client, batch(
        mk("u1", 0, "run_started", {}, "2026-12-01T10:00:00+00:00"),
        mk("u1", 1, "tool_call", {"name": "probe", "args_excerpt": "{}"},
           "2026-12-01T10:00:01+00:00"),                     # no result
        mk("u1", 2, "run_status", {"status": "done",
                                   "usage": {"input_tokens": 100,
                                             "output_tokens": 40}},
           "2026-12-01T10:10:00+00:00")))
    post_ok(client, batch(
        mk("u2", 0, "run_started", {}, "2026-12-01T11:00:00+00:00"),
        mk("u2", 1, "run_status", {"status": "running"},
           "2026-12-01T11:00:05+00:00")))                    # no terminal
    body = stats(client)
    # tokens: only u1's fact exists; the missing face states the basis.
    assert body["tokens"]["input"] == 100
    assert body["tokens"]["output"] == 40
    assert body["tokens"]["n_runs_with_usage"] == 1
    assert body["tokens"]["missing_n"] == 1
    # trends token cohorts: u1's usage lands at its OWN fact hour, the
    # u2 hour is an observed zero of RUNS but NULL tokens (never 0).
    tr = body["trends"]
    by_ts = {b["ts"]: b for b in tr["buckets"]}
    assert by_ts["2026-12-01T10:00:00+00:00"]["tokens_in"] == 100
    assert by_ts["2026-12-01T10:00:00+00:00"]["tokens_out"] == 40
    u2_bucket = by_ts["2026-12-01T11:00:00+00:00"]
    assert u2_bucket["runs_n"] == 1                 # a TRUE started run
    assert u2_bucket["tokens_in"] is None           # unobserved == null
    assert u2_bucket["tokens_out"] is None
    # duration facet: u1 valid 600000 ms; u2 UNMEASURED -> missing_n,
    # and NOT invalid_n (the absence distinction, §7.1 law).
    assert body["duration"] == {"avg_ms": 600000.0, "p50_ms": 600000,
                                "count": 1}
    assert "invalid_n" not in body["duration"]
    assert body["missing"]["run_duration_ms"] == {"value": 600000.0,
                                                  "n": 1, "missing_n": 1}
    # by_tool third state: the unanswered probe call is neither ok nor
    # failed and carries NO duration.
    probe, = body["by_tool"]
    assert probe == {"name": "probe", "calls": 1, "ok_n": 0, "fail_n": 0,
                     "p50_ms": None}
    # bottleneck: nothing measurable -> both slowest faces null.
    assert body["bottleneck"]["slowest_tool"] is None
    assert body["bottleneck"]["slowest_stage_p50"] is None
    # verification: u1's command-less probe call (no grammar-readable
    # command) yields NO record at all — the honest answer is records 0
    # with the missing map stating n/missing_n (absence is LEDGED,
    # never dressed as a not_observed "check" that was never declared).
    ver = body["verification"]
    assert ver["records_total"] == 0
    assert sum(ver[k] for k in ("passed", "failed", "partial",
                                "not_observed", "not_applicable")) \
        == ver["records_total"]              # no record lost, none invented
    assert body["runs_with_verification"] == 0
    m = body["missing"]["verification_records"]
    assert m == {"value": 0, "n": 0, "missing_n": body["totals"]["runs"]}


# ==================================================== §4(f) zero-duration run

def test_zero_duration_run_counts_everywhere_it_belongs(client):
    """EDGE (f): started == terminal == the SAME stamp. Zero is a REAL
    valid measurement (§7.1): it rides duration.count, p50 and avg
    EXACTLY as 0/0.0 (never missing_n, never invalid_n), the LIST row
    ships duration_ms: 0 (the key PRESENT), and the trends cohort
    places the run at that instant like any other."""
    post_ok(client, batch(
        mk("zd1", 0, "run_started", {}, "2026-12-03T09:15:00+00:00"),
        mk("zd1", 1, "run_status", {"status": "done"},
           "2026-12-03T09:15:00+00:00")))
    body = stats(client)
    assert body["duration"] == {"avg_ms": 0.0, "p50_ms": 0, "count": 1}
    assert "invalid_n" not in body["duration"]
    assert body["missing"]["run_duration_ms"] == {"value": 0.0, "n": 1,
                                                  "missing_n": 0}
    items = {i["run_id"]: i for i in
             client.get("/api/v1/runs?limit=25").json()["items"]}
    assert items["zd1"]["duration_ms"] == 0      # key present, value 0
    tr = body["trends"]
    assert sum(b["runs_n"] for b in tr["buckets"]) == 1
    assert "unbucketed_runs" not in tr
    assert "unbucketed_failed_n" not in tr


# ============================================== §4(g) clock skew — ALL faces

def test_clock_skew_single_corpus_sweeps_every_face(client):
    """EDGE (g): ONE corpus, a negative span at EVERY face AT ONCE:
      * main run: terminal BEFORE started        -> duration INVALID
        (count 0, invalid_n 1, list key OMITTED — never negative/0);
      * worker stream: terminal BEFORE the spawn -> worker_perf keeps
        runs_n but NO duration (p50/avg null);
      * tool pair: result BEFORE the call        -> by_tool keeps
        calls/ok_n but NO duration (p50 null);
      * bottleneck: reads the same excluded population -> null;
      * trends: the skewed terminal event still sets the clock RANGE
        (event_times are stamps, not durations) — the until boundary
        lands on the LATEST valid stamp, and the run buckets at its
        START hour;
    every expected value is a literal computed from the table below.
    KNIFE (K5): any leak of a negative number anywhere reddens the
    scan at the end."""
    def ev(seq, kind, payload, ts, worker=None):
        return mk("sk", seq, kind, payload, ts, worker=worker)
    post_ok(client, batch(
        ev(0, "run_started", {"title": "sk"},
           "2026-12-01T12:00:00+00:00"),
        ev(1, "worker_spawned", {"goal_excerpt": "x"},
           "2026-12-01T12:00:30+00:00", worker="w-x"),
        ev(2, "tool_call", {"name": "slow", "args_excerpt": "{}"},
           "2026-12-01T12:01:00+00:00"),
        ev(3, "tool_result", {"name": "slow", "ok": True,
                              "text_excerpt": "r"},
           "2026-12-01T12:00:45+00:00"),                        # skew: -15s
        ev(4, "worker_status", {"status": "done"},
           "2026-12-01T12:00:15+00:00", worker="w-x"),          # skew: -15s
        ev(5, "run_status", {"status": "done"},
           "2026-12-01T11:00:00+00:00")))                       # skew: -1h
    body = stats(client)
    # per-run duration face:
    assert body["duration"] == {"avg_ms": None, "p50_ms": None,
                                "count": 0, "invalid_n": 1}
    assert body["missing"]["run_duration_ms"] == {"value": None, "n": 0,
                                                  "missing_n": 1}
    # list face: the key is physically ABSENT (never null, never 0).
    item, = client.get("/api/v1/runs?limit=25").json()["items"]
    assert "duration_ms" not in item
    # worker face: the stream counts, its span never enters durs.
    assert body["worker_perf"] == [{"status_fold": "done", "runs_n": 1,
                                    "p50_ms": None, "avg_ms": None}]
    # tool face: call + ok count survive; the negative span is gone.
    slow, = body["by_tool"]
    assert slow == {"name": "slow", "calls": 1, "ok_n": 1, "fail_n": 0,
                    "p50_ms": None}
    assert body["bottleneck"]["slowest_tool"] is None
    assert body["bottleneck"]["slowest_stage_p50"] is None
    # trends faces: the range follows the CLOCK (event stamps), the
    # cohort follows the START (12:00 hour). Buckets 11:00 and 12:00.
    tr = body["trends"]
    assert tr["granularity"] == "hour"
    assert tr["buckets"] == [
        {"ts": "2026-12-01T11:00:00+00:00", "runs_n": 0, "failed_n": 0,
         "tool_calls": 0, "tokens_in": None, "tokens_out": None},
        {"ts": "2026-12-01T12:00:00+00:00", "runs_n": 1, "failed_n": 0,
         "tool_calls": 1, "tokens_in": None, "tokens_out": None}]
    assert body["window"]["until"] == "2026-12-01T12:01:00+00:00"
    assert sum(b["runs_n"] for b in tr["buckets"]) == 1
    assert sum(b["tool_calls"] for b in tr["buckets"]) == \
        body["tool_calls_total"] == 1
    # THE sweep knife: no negative number on ANY stats face.
    assert not re.search(r'(?<=[:\[,])\s*-\d', json.dumps(body))


# ================================================ §4(h) empty store + honest 4xx

def test_empty_store_true_zeros_stated_basis_and_no_ledgers(client):
    """EDGE (h), backend half (loading/error UI is FRONT — V4b): the
    empty store answers with TRUE ZEROS where the population is known
    (totals, empty maps/lists) and NULLS with a stated basis where
    NOTHING was observed (duration avg/p50, every token scalar) — the
    existing absence law, pin stays, NOW also asserting the two cohort
    LEDGERS are absent (nothing excluded because nothing exists)."""
    body = stats(client)
    assert body["totals"] == {"runs": 0, "by_status": {"done": 0,
                                                      "running": 0,
                                                      "failed": 0,
                                                      "unknown": 0}}
    assert body["duration"] == {"avg_ms": None, "p50_ms": None, "count": 0}
    assert body["trends"] == {"granularity": "hour", "buckets": []}
    assert "unbucketed_runs" not in body["trends"]
    assert "unbucketed_failed_n" not in body["trends"]
    assert body["by_tool"] == [] and body["worker_perf"] == []
    assert body["failure_facets"] == {"exit_code_hist": {},
                                      "failed_verifications": 0,
                                      "by_stage_kind": {}}
    assert body["bottleneck"] == {"slowest_stage_p50": None,
                                  "slowest_tool": None,
                                  "rework_hotspots": []}
    # the stated basis: absent data says WHY, never a dressed zero.
    from argus.backend.query import TOKEN_COST_ABSENT_REASON
    assert body["missing"]["token"] == {"value": None, "n": 0,
                                        "missing_n": 0,
                                        "reason": TOKEN_COST_ABSENT_REASON}
    assert body["missing"]["run_duration_ms"] == {"value": None, "n": 0,
                                                  "missing_n": 0}


def test_malformed_requests_answer_honest_4xx_never_500(client):
    """EDGE (h) half 2: malformed requests at BOTH doors answer 4xx
    with the honest error envelope — never a 500, never a silent
    accept. (The exhaustive refusal matrix lives in test_backend_api;
    this sweep pins the faces the edge corpus leans on.)"""
    res = client.post("/ingest", content=b"{not json",
                      headers={"content-type": "application/json"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "invalid-request"
    res = client.post("/ingest", json={"events": [], "origin": "live",
                                       "extra": 1})
    assert res.status_code == 400
    res = client.post("/ingest", json={"events": [{"kind": "message"}],
                                       "origin": "live"})
    assert res.status_code == 400      # schema-invalid event, zero writes
    res = client.get("/api/v1/runs?status=bogus")
    assert res.status_code == 400
    res = client.get("/api/v1/runs?limit=abc")
    assert res.status_code == 400
    # the store stayed empty through every refusal (zero-writes law):
    assert client.get("/api/v1/stats").json()["totals"]["runs"] == 0
