"""v0.0.8 V1 — naive stamps read as UTC (F-T2-R12 dissolved) + malformed
stamp honesty at every face.

F-T2-R12 (ledger): a naive/aware MIXED corpus crashed stats_view —
TypeError comparing offset-aware with offset-less datetimes — and the
same crash class hits any non-str/unparseable stamp reaching the
derivation path. THE LAW (query._parse_ts docstring, design §7.1):
naive ISO == UTC at read time; ordering comparisons use the SAME
normalization; unparseable == ABSENT data (classified invalid when the
endpoint exists, unmeasured when it doesn't), never a 500.

INGEST HONESTY (documented here per the brief's instruction to pin what
the front door actually validates): CanonicalEvent.from_dict checks
occurred_at PRESENCE only — NOT ISO parseability, NOT str-ness, NOT
chronological ordering of a run's events. So contract-legal reversed
durations AND malformed stamps BOTH reach the store through /ingest,
and the read layer must degrade honestly (pinned below via the door;
the storage API is the second, validation-free door, also pinned).
"""
import json
from datetime import timezone
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from argus.backend import query
from argus.backend.app import create_app
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import CanonicalEvent, new_event_id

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


# ------------------------------------------------ the read-time law itself

def test_parse_ts_treats_naive_as_utc():
    assert query._parse_ts("2026-11-01T05:00:00") == \
        query._parse_ts("2026-11-01T05:00:00+00:00")
    assert query._parse_ts("2026-11-01T05:00:00").tzinfo is timezone.utc
    # naive is UTC, NOT local: 13:00Z is later than naive-05:00 == 05:00Z
    assert query._parse_ts("2026-11-01T13:00:00+00:00") > \
        query._parse_ts("2026-11-01T05:00:00")
    # mixed offsets ORDER chronologically (the law of F-T2-R1, unchanged)
    assert query._parse_ts("2026-11-01T20:00:00+08:00") == \
        query._parse_ts("2026-11-01T12:00:00Z")


def test_ordered_operations_never_raise_on_naive_aware_mix():
    stamps = ["2026-11-01T05:00:00",              # naive
              "2026-11-01T13:00:00+08:00",         # 05:00Z
              "2026-11-01T06:00:00Z"]              # later
    assert min(stamps, key=query._parse_ts) == "2026-11-01T05:00:00"
    assert max(stamps, key=query._parse_ts) == "2026-11-01T06:00:00Z"


# ------------------------------------------- the naive+aware mix corpus

MIXED = [
    # naive start 00:00, aware end 01:00Z -> EXACTLY 3600000 ms (UTC law)
    [mk("m-naive", 0, "run_started", {}, "2026-11-01T00:00:00"),
     mk("m-naive", 1, "run_status", {"status": "done"},
        "2026-11-01T01:00:00+00:00")],
    # +08:00 start (== 12:00Z) with a Z end at 13:00Z -> 3600000 ms valid
    [mk("m-tz8", 0, "run_started", {}, "2026-11-01T20:00:00+08:00"),
     mk("m-tz8", 1, "run_status", {"status": "done"},
        "2026-11-01T13:00:00+00:00")],
    # +08:00 start (== 12:00Z) with a Z end at 11:30Z -> NEGATIVE -> invalid
    [mk("m-tz8-skew", 0, "run_started", {}, "2026-11-01T20:00:00+08:00"),
     mk("m-tz8-skew", 1, "run_status", {"status": "done"},
        "2026-11-01T11:30:00+00:00")],
]


@pytest.fixture
def mixed(client):
    # v0.0.12 (Task 4) full-mask: a run is listed only when BOUND — each
    # mixed run also carries a `profile_bound` event (ts = the run's
    # start, so the naive/aware ordering law under test is undisturbed).
    for evs in MIXED:
        run_id = evs[0]["trace"]["run_id"]
        bind = mk(run_id, max(e["seq"] for e in evs) + 1, "profile_bound",
                  {"profile_id": "v008-naive"}, evs[0]["occurred_at"])
        assert client.post("/ingest",
                           json={"events": evs + [bind], "origin": "live"}
                           ).status_code == 200
    return client


def test_mixed_naive_aware_corpus_crashes_no_face(mixed):
    """THE F-T2-R12 DISSOLUTION: stats/list/detail all answer 200 on a
    naive+aware+mixed-offset corpus (pre-V1: 500 on stats)."""
    assert mixed.get("/api/v1/stats").status_code == 200
    res = mixed.get("/api/v1/runs?limit=50")
    assert res.status_code == 200
    for item in res.json()["items"]:
        assert mixed.get(f"/api/v1/runs/{item['run_id']}").status_code == 200


def test_mixed_corpus_durations_and_invalid_n(mixed):
    items = {i["run_id"]: i
             for i in mixed.get("/api/v1/runs?limit=50").json()["items"]}
    assert items["m-naive"]["duration_ms"] == 3600000   # naive == UTC
    assert items["m-tz8"]["duration_ms"] == 3600000     # offset-aware order
    assert "duration_ms" not in items["m-tz8-skew"]     # negative -> omitted
    dur = mixed.get("/api/v1/stats").json()["duration"]
    assert dur["count"] == 2 and dur["invalid_n"] == 1
    assert dur["p50_ms"] == 3600000 and dur["avg_ms"] == 3600000.0


def test_trends_bucket_naive_run_with_aware_corpus(mixed):
    """Bucketing uses the same normalization: m-naive (00:00 naive ==
    00:00Z) and m-tz8 (20:00+08 == 12:00Z) land in DIFFERENT UTC hour
    buckets; the cohort law sum(runs_n) == totals.runs still holds."""
    stats = mixed.get("/api/v1/stats").json()
    buckets = stats["trends"]["buckets"]
    assert stats["totals"]["runs"] == 3
    assert sum(b["runs_n"] for b in buckets
               if b["runs_n"] is not None) == 3
    by_ts = {b["ts"][:13]: b["runs_n"] for b in buckets
             if b["runs_n"] is not None}
    assert by_ts["2026-11-01T00"] == 1                  # m-naive, as 00Z
    assert by_ts["2026-11-01T12"] == 2    # m-tz8 AND m-tz8-skew == 12:00Z


def test_window_until_is_chronological_not_lexicographic(mixed):
    """The `until` walk parses (aware) — a mixed-offset corpus reports
    the TRUE latest instant, not the string max (law home: _parse_ts)."""
    w = mixed.get("/api/v1/stats").json()["window"]
    # the real chronologically-latest stamp is m-tz8's end 13:00Z — a
    # LEXICOGRAPHIC string max would instead report the +08:00 stamps
    assert query._parse_ts(w["until"]) == \
        query._parse_ts("2026-11-01T13:00:00+00:00")


# --------------------------------------- malformed stamps: doors + faces

def test_ingest_door_accepts_malformed_iso_honestly(store, client):
    """DOCUMENTED DOOR BEHAVIOR (pinned so this file goes RED if the
    ingest law moves): /ingest validates PRESENCE of occurred_at, NOT
    parseability — 'banana' lands in the store, and stats/list/detail
    must survive it (the read layer's duty, not a rewrite)."""
    bad = [mk("d-banana", 0, "run_started", {}, "banana-not-a-date"),
           mk("d-banana", 1, "run_status", {"status": "done"},
              "2026-11-01T00:10:00+00:00"),
           # v0.0.12 Task 4 full-mask: bind the run so it appears in the list
           # (the duration-absence law below is asserted on the LIST).
           mk("d-banana", 2, "profile_bound",
              {"profile_id": "v008-naive"}, "2026-11-01T00:10:00+00:00")]
    res = client.post("/ingest", json={"events": bad, "origin": "live"})
    assert res.status_code == 200                     # leniency pinned
    assert all(r["disposition"] == "accepted"
               for r in res.json()["results"])
    # the stored canonical row carries the bad stamp VERBATIM (no rewrite)
    body = client.get("/api/v1/runs/d-banana/events").json()
    assert any(e["occurred_at"] == "banana-not-a-date" for e in body["items"])
    # every face answers, nothing 500s, and the duration is ABSENT:
    assert client.get("/api/v1/runs?limit=50").status_code == 200
    assert client.get("/api/v1/runs/d-banana").status_code == 200
    stats = client.get("/api/v1/stats")
    assert stats.status_code == 200
    items = {i["run_id"]: i
             for i in client.get("/api/v1/runs?limit=50").json()["items"]}
    assert "duration_ms" not in items["d-banana"]
    # endpoint EXISTS but unparseable -> counted INVALID, never silent
    dur = stats.json()["duration"]
    assert dur["count"] == 0 and dur.get("invalid_n") == 1
    validate("StatsResponse", stats.json())   # the declared face ships legal


def test_store_level_unparseable_end_and_nonstr(client, store):
    """Second door (storage API, zero validation): the store-level
    fixtures the brief calls for — UNMEASURABLE stamps on the ENDPOINT
    side must not crash stats and must land in invalid_n. (The
    run-start-side non-str case is covered through the /ingest door
    above and in the negative-classification unit test.)"""
    def put(run, seq, kind, ts, payload=None):
        ev = {"event_id": new_event_id(), "occurred_at": ts,
              "source": {"runtime": "hermes", "native_id": f"n-{seq}",
                         "native_type": kind,
                         "raw_ref": f"raw://store/{run}-{seq}"},
              "trace": {"run_id": run}, "seq": seq, "kind": kind,
              "payload": payload if payload is not None else {}}
        assert store.put_canonical(ev)[0] == "accepted"
    put("s-badend", 0, "run_started", "2026-11-01T00:00:00+00:00")
    put("s-badend", 1, "run_status", "00:10 garbage",
        {"status": "done"})
    put("s-badstart", 0, "run_started", 12345)           # non-str start
    put("s-badstart", 1, "run_status", "2026-11-02T00:10:00+00:00",
        {"status": "done"})
    # v0.0.12 Task 4 full-mask: bind both runs (store level — these fixtures
    # bypass the HTTP door) so the list face below can see them.
    store.record_profile_binding("s-badend", "v008-naive")
    store.record_profile_binding("s-badstart", "v008-naive")
    stats = client.get("/api/v1/stats")
    assert stats.status_code == 200
    dur = stats.json()["duration"]
    assert dur["count"] == 0                     # neither run measured
    assert dur["invalid_n"] == 2                 # both endpoints EXIST
    items = {i["run_id"]: i
             for i in client.get("/api/v1/runs?limit=50").json()["items"]}
    assert "duration_ms" not in items["s-badend"]
    assert "duration_ms" not in items["s-badstart"]
    for run_id in items:
        assert client.get(f"/api/v1/runs/{run_id}").status_code == 200


def test_from_dict_presence_only_pin():
    """The unit-level statement of the door law above: from_dict REQUIRES
    occurred_at but never parses it — that is why the read guard is
    mandatory, not decorative."""
    base = {"event_id": new_event_id(),
            "source": {"runtime": "hermes", "native_id": "n",
                       "native_type": "t", "raw_ref": "raw://live/x"},
            "trace": {"run_id": "r"}, "seq": 0, "kind": "run_started",
            "payload": {}}
    CanonicalEvent.from_dict(dict(base, occurred_at="banana"))   # no raise
    with pytest.raises(ValueError):
        CanonicalEvent.from_dict(dict(base))                     # required
