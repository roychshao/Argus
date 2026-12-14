"""v0.0.8 V1 — the DURATION-VALIDITY LAW, read/derivation layer only.

OWNER REVIEW 12/05 §1 (design §7.1): the negative-span guard registered
by the R3b review as a v-next candidate is DEMANDED here — fixing it is
authorized by instruction, not drift.

THE LAW (one classification, every consumer):
    valid        ⇔ both endpoints parse AND delta_ms >= 0
                   (zero is a REAL valid measurement);
    INVALID      — endpoints EXIST but delta_ms < 0 (clock skew) or an
                   existing endpoint will not parse: never enters ANY
                   aggregate list; the run-list duration_ms key is
                   OMITTED; the stats duration facet counts it as
                   invalid_n;
    UNMEASURED   — an endpoint missing/null: same omission, distinct
                   accounting (NOT invalid_n).
The RAW/CANONICAL PLANES ARE NEVER REWRITTEN (ADR-0001) — the proof is
the byte-equality pin at the bottom of this file: canonical and raw
rows are bit-identical before and after stats/list/detail calls on a
clock-skew corpus.

CONTRACT SURFACE: exactly one additive OPTIONAL key —
StatsResponse.duration.invalid_n (⊆ missing_n; existing keys' meanings
byte-unchanged). Pinned schema-side in test_contracts.py and wire-side
below (a payload with invalid_n must validate against the declared
schema — additionalProperties:false law).

MUTATION KNIVES this file must catch:
  (a) drop the negative guard in _duration_state (delta_ms < 0 ships)
      -> the skew corpus leaks a negative number into stats JSON -> RED;
  (b) zero-fill the invalid/absent case -> count/denominator RED;
  (c) count invalid runs in durations_ms -> p50/avg RED;
  (d) count unparseable-but-present endpoints as UNMEASURED (skip
      invalid_n) -> invalid_n exactness RED;
  (e) rewrite a stored event to "fix" it -> byte-equality pin RED;
  (f) emit invalid_n always (breaks the R3b dict-equality face pins)
      -> the backward-compat absence test RED.
"""
import hashlib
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
    eid = new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-11-01T00:00:00+00:00",
        "source": {"runtime": "hermes", "native_id": f"n-{eid[:8]}",
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind, "payload": payload,
    }


def seed(client, runs):
    # v0.0.12 (Task 4) full-mask: a run is listed only when BOUND — each
    # seeded run also carries a `profile_bound` event through the SAME
    # door (ts = the run's start, ordering key undisturbed), keeping the
    # duration laws observable. The binding id need not resolve.
    for evs in runs:
        run_id = evs[0]["trace"]["run_id"]
        bind = mk(run_id, max(e["seq"] for e in evs) + 1, "profile_bound",
                  {"profile_id": "v008-bound"}, evs[0]["occurred_at"])
        res = client.post("/ingest",
                          json={"events": evs + [bind], "origin": "live"})
        assert res.status_code == 200, res.text


def items_by_id(client):
    res = client.get("/api/v1/runs?limit=50")
    assert res.status_code == 200
    return {i["run_id"]: i for i in res.json()["items"]}


# ------------------------------------------------- the pure classification

def test_duration_state_classifies_the_three_outcomes():
    Z = "2026-11-01T%02d:00:00+00:00"
    assert query._duration_state(Z % 0, Z % 1) == \
        (query.DURATION_VALID, 3600000)
    assert query._duration_state(Z % 1, Z % 0) == \
        (query.DURATION_INVALID, None)          # clock skew: negative
    assert query._duration_state(Z % 0, Z % 0) == \
        (query.DURATION_VALID, 0)               # zero is a real measurement
    assert query._duration_state(None, Z % 1) == \
        (query.DURATION_UNMEASURED, None)       # endpoint absent
    assert query._duration_state(Z % 0, None) == \
        (query.DURATION_UNMEASURED, None)
    assert query._duration_state("banana", Z % 1) == \
        (query.DURATION_INVALID, None)          # existing but unparseable
    assert query._duration_state(Z % 0, 1234) == \
        (query.DURATION_INVALID, None)          # non-str value that exists
    assert query._duration_state(Z % 0, "2026-11-01T00:30:00+00:00") == \
        (query.DURATION_VALID, 1800000)
    # mixed offsets order CHRONOLOGICALLY: 20:00+08:00 == 12:00Z.
    assert query._duration_state("2026-11-01T20:00:00+08:00",
                                 "2026-11-01T13:00:00+00:00") == \
        (query.DURATION_VALID, 3600000)
    assert query._duration_state("2026-11-01T20:00:00+08:00",
                                 "2026-11-01T11:00:00+00:00") == \
        (query.DURATION_INVALID, None)     # 11:00Z < 12:00Z == skew


def test_run_duration_ms_returns_number_only_when_valid():
    def facts(start, end):
        return {"started": start,
                "stages": [{"name": "main", "ended": end}]}
    Z = "2026-11-01T%02d:00:00+00:00"
    assert query._run_duration_ms(facts(Z % 0, Z % 1)) == 3600000
    assert query._run_duration_ms(facts(Z % 1, Z % 0)) is None   # skew
    assert query._run_duration_ms(facts(Z % 0, None)) is None    # unmeasured
    assert query._run_duration_ms(facts("banana", Z % 1)) is None
    # validity accounting shares the ONE main-stage lookup:
    assert query._run_duration_validity(facts(Z % 1, Z % 0)) == \
        (query.DURATION_INVALID, None)
    assert query._run_duration_validity(facts(Z % 0, Z % 0)) == \
        (query.DURATION_VALID, 0)


# ------------------------------------------- the wire faces on skew + zero

def skew_zero_runs():
    return [
        # v-ok: valid 60s
        [mk("v-ok", 0, "run_started", {}, "2026-11-01T00:00:00+00:00"),
         mk("v-ok", 1, "run_status", {"status": "done"},
            "2026-11-01T00:01:00+00:00")],
        # v-zero: ZERO duration — a real valid measurement, must be counted
        [mk("v-zero", 0, "run_started", {}, "2026-11-02T00:00:00+00:00"),
         mk("v-zero", 1, "run_status", {"status": "done"},
            "2026-11-02T00:00:00+00:00")],
        # k-skew: endpoints EXIST, terminal ts EARLIER than start —
        # contract-legal ISO, reversed order (clock skew), negative span
        [mk("k-skew", 0, "run_started", {}, "2026-11-03T10:00:00+00:00"),
         mk("k-skew", 1, "run_status", {"status": "done"},
            "2026-11-03T09:00:00+00:00")],
        # u-open: running — NO terminal end -> UNMEASURED (not invalid)
        [mk("u-open", 0, "run_started", {}, "2026-11-04T00:00:00+00:00"),
         mk("u-open", 1, "run_status", {"status": "running"},
            "2026-11-04T00:00:05+00:00")],
    ]


@pytest.fixture
def law_corpus(client):
    seed(client, skew_zero_runs())
    return client


def test_clock_skew_run_omits_duration_key_never_null_or_zero(law_corpus):
    items = items_by_id(law_corpus)
    assert items["v-ok"]["duration_ms"] == 60000
    assert items["v-zero"]["duration_ms"] == 0      # zero ships — it is real
    sentinel = object()
    assert items["k-skew"].get("duration_ms", sentinel) is sentinel
    assert "duration_ms" not in json.dumps(items["k-skew"])
    assert items["u-open"].get("duration_ms", sentinel) is sentinel
    for item in items.values():
        validate("RunSummary", item)


def test_stats_duration_facet_exact_invalid_accounting(law_corpus):
    dur = law_corpus.get("/api/v1/stats").json()["duration"]
    # valid population = {60000, 0} — k-skew NEVER leaks in
    assert dur["count"] == 2
    assert dur["p50_ms"] == 0                       # lower middle of [0, 60000]
    assert dur["avg_ms"] == 30000.0
    assert dur["invalid_n"] == 1                    # k-skew ONLY (u-open is
    #                                                 UNMEASURED, not invalid)
    stats = law_corpus.get("/api/v1/stats").json()
    m = stats["missing"]["run_duration_ms"]
    assert m["n"] == 2
    assert m["missing_n"] == stats["totals"]["runs"] - 2   # meaning unchanged
    assert m["missing_n"] >= dur["invalid_n"]              # invalid ⊆ missing
    validate("StatsResponse", stats)                # wire-contract sync pin


def test_no_negative_number_anywhere_in_stats_json(law_corpus):
    """Aggregate-scan honesty: EVERY duration/percentile face must be free
    of the skew run — no negative number may appear in the stats JSON."""
    body = law_corpus.get("/api/v1/stats").text
    obj = json.loads(body)

    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k.endswith("_ms") and isinstance(v, (int, float)):
                    assert v >= 0, (k, v)
                walk(v)
        elif isinstance(node, list):
            for v in node:
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    assert v >= 0
                else:
                    walk(v)
    walk(obj)


def test_trends_denominator_honesty_under_clock_skew(law_corpus):
    """A skew run has a VALID start (ordering is a fact even when the
    duration is broken): the cohort keeps sum(runs_n) == totals.runs."""
    stats = law_corpus.get("/api/v1/stats").json()
    buckets = stats["trends"]["buckets"]
    assert sum(b["runs_n"] for b in buckets if b["runs_n"] is not None) \
        == stats["totals"]["runs"] == 4


# ---------------------------------------- worker_perf + by_tool skew arms

def worker_tool_skew_runs():
    return [
        # main duration valid (60s); worker_spawned rides the MAIN stream
        # (contract shape); the worker stream's FIRST event is stamped
        # 02:00 and its terminal worker_status at 01:00 — SKEWED span.
        [mk("w-skew", 0, "run_started", {}, "2026-11-05T00:00:00+00:00"),
         mk("w-skew", 1, "worker_spawned", {"goal_excerpt": "g"},
            "2026-11-05T00:00:10+00:00"),
         mk("w-skew", 2, "message", {"role": "user", "text": "later-first"},
            "2026-11-05T02:00:00+00:00", worker="w-1"),
         mk("w-skew", 3, "worker_status", {"status": "done"},
            "2026-11-05T01:00:00+00:00", worker="w-1"),   # ends BEFORE starts
         mk("w-skew", 4, "tool_call", {"name": "Bash", "args_excerpt": {}},
            "2026-11-05T00:00:30+00:00"),
         mk("w-skew", 5, "tool_result", {"name": "Bash", "ok": True},
            "2026-11-05T00:00:00+00:00"),                 # result BEFORE call
         mk("w-skew", 6, "run_status", {"status": "done"},
            "2026-11-05T00:01:00+00:00")],
        # worker stream with a VALID span (start 00:00:10 -> end 00:00:40),
        # tool pair valid (1000 ms)
        [mk("w-ok", 0, "run_started", {}, "2026-11-06T00:00:00+00:00"),
         mk("w-ok", 1, "worker_spawned", {"goal_excerpt": "g"},
            "2026-11-06T00:00:05+00:00"),
         mk("w-ok", 2, "message", {"role": "user", "text": "work"},
            "2026-11-06T00:00:10+00:00", worker="w-2"),
         mk("w-ok", 3, "worker_status", {"status": "done"},
            "2026-11-06T00:00:40+00:00", worker="w-2"),
         mk("w-ok", 4, "tool_call", {"name": "Bash", "args_excerpt": {}},
            "2026-11-06T00:00:20+00:00"),
         mk("w-ok", 5, "tool_result", {"name": "Bash", "ok": True},
            "2026-11-06T00:00:21+00:00"),
         mk("w-ok", 6, "run_status", {"status": "done"},
            "2026-11-06T00:01:00+00:00")],
    ]


@pytest.fixture
def wt_corpus(client):
    seed(client, worker_tool_skew_runs())
    return client


def test_worker_perf_excludes_skewed_stream_span(wt_corpus):
    stats = wt_corpus.get("/api/v1/stats").json()
    done = [f for f in stats["worker_perf"] if f["status_fold"] == "done"][0]
    assert done["runs_n"] == 2                  # BOTH streams still counted
    assert done["p50_ms"] == 30000              # ONLY the valid stream's span
    assert done["avg_ms"] == 30000.0


def test_by_tool_excludes_negative_call_result_span(wt_corpus):
    stats = wt_corpus.get("/api/v1/stats").json()
    bash = [t for t in stats["by_tool"] if t["name"] == "Bash"][0]
    assert bash["calls"] == 2                   # the call is still a fact
    assert bash["ok_n"] == 2                    # both were ANSWERED ok
    assert bash["p50_ms"] == 1000               # only the valid pair's latency


# --------------------------------------- backward compatibility / absence

def test_valid_corpus_emits_no_invalid_n_key(client):
    """Additive law, wire side: with ZERO invalid runs the facet dict is
    byte-identical to the pre-V1 shape (the R3b dict-equality pins prove
    clients never saw an invalid_n key; absence == not asserted)."""
    seed(client, skew_zero_runs()[:1] + skew_zero_runs()[3:])  # v-ok + u-open
    dur = client.get("/api/v1/stats").json()["duration"]
    assert dur == {"avg_ms": 60000.0, "p50_ms": 60000, "count": 1}
    assert "invalid_n" not in dur


def test_empty_corpus_stats_shape(client):
    stats = client.get("/api/v1/stats").json()
    assert stats["duration"] == {"avg_ms": None, "p50_ms": None, "count": 0}
    validate("StatsResponse", stats)


# ------------------------------------------------- stored planes untouched

def _plane_rows(store):
    with store._lock:
        can = store._con.execute(
            "SELECT event_id, run_id, seq, occurred_at, kind, event "
            "FROM canonical ORDER BY event_id").fetchall()
        raw = store._con.execute(
            "SELECT raw_id, event_id, received_at, payload "
            "FROM raw ORDER BY raw_id").fetchall()
    return hashlib.sha256(
        json.dumps([can, raw], sort_keys=True,
                   default=str).encode()).hexdigest()


def test_clock_skew_never_rewrites_stored_events(store, client):
    """THE ZERO-OVERWRITE REGRESSION PIN (ADR-0001, read-time derivation):
    the raw/canonical planes are byte-identical before and after every
    read face has classified (and hidden) the skew."""
    seed(client, skew_zero_runs() + worker_tool_skew_runs())
    before = _plane_rows(store)
    assert client.get("/api/v1/stats").status_code == 200
    assert client.get("/api/v1/runs?limit=50").status_code == 200
    for run_id in items_by_id(client):
        assert client.get(f"/api/v1/runs/{run_id}").status_code == 200
        assert client.get(f"/api/v1/runs/{run_id}/events").status_code == 200
        assert client.get(f"/api/v1/runs/{run_id}/interpretation") \
            .status_code in (200, 404)
    assert _plane_rows(store) == before, "a read face REWROTE stored events"


def test_detail_wire_projects_the_raw_stamps_untouched(client):
    """RunDetail stages carry the event stamps VERBATIM (absent endpoints
    stay absent) — the law filters NUMBERS in derivations, never rewrites
    the wire's raw evidence."""
    seed(client, skew_zero_runs()[2:3])           # k-skew only
    item = items_by_id(client)["k-skew"]
    detail = client.get("/api/v1/runs/k-skew").json()
    main = [s for s in detail["stages"] if s["name"] == "main"][0]
    assert main["started"] == "2026-11-03T10:00:00+00:00"
    assert main["ended"] == "2026-11-03T09:00:00+00:00"
    assert "duration_ms" not in item
