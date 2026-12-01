"""v0.0.3.2 Task 1 — SQLite concurrent-read stabilization (red-first tests).

Root cause (design spec §1, controller-measured): ONE shared sqlite
connection (check_same_thread=False) served every uvicorn threadpool
handler; READ paths executed on it without taking ``Store._lock`` — cursors
and transaction state crossed under concurrency (InterfaceError / corrupt
rows -> sanitized 500s). WAL does not protect same-connection threading.

These tests pin the fix: every store read is serialized under the lock,
plus PRAGMA busy_timeout and bounded locked/busy retry (error semantics
unchanged — final failure still raises, never a swallowed 200/empty).

Scale: THREADS x OPS threads. Default OPS=20 (1/10 scale, suite-friendly:
BASE measured ~14% failure per request at 8 threads, so a red run is
essentially certain and the fixed run is deterministic-green). Deep full
repro: ``ARGUS_T1_OPS=200 pytest tests/test_backend_concurrency.py``
(standalone script: .superpowers/sdd-v0032/stress_t1.py).
"""
import os
import threading

import pytest
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.query import list_runs_page, run_exists
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import new_event_id

THREADS = 8
OPS = int(os.environ.get("ARGUS_T1_OPS", "20"))

RUNS = 5
EVENTS_PER_RUN = 30


def mk_event(run, seq, payload=None):
    eid = new_event_id()
    return {
        "event_id": eid,
        "occurred_at": f"2026-11-01T{seq // 3600 % 24:02d}:"
                       f"{seq // 60 % 60:02d}:{seq % 60:02d}+00:00",
        "source": {"runtime": "hermes", "native_id": f"n-{eid[:8]}",
                   "native_type": "message", "raw_ref": f"raw://live/{eid}"},
        "trace": {"run_id": run}, "seq": seq, "kind": "message",
        "payload": payload or {"role": "user", "text": f"e{seq} " + "x" * 32},
    }


def seed(store):
    for r in range(RUNS):
        run_id = f"seed-run-{r}"
        for s in range(EVENTS_PER_RUN):
            ev = mk_event(run_id, s)
            store.write_raw({"raw_id": ev["source"]["raw_ref"],
                             "received_at": "2026-11-01T00:00:00+00:00",
                             "dataset_id": "live", "runtime": "hermes",
                             "native_id": ev["source"]["native_id"],
                             "payload": ev})
            store.put_canonical(ev)
        store.put_interpretation(
            {"interpretation_id": new_event_id(), "run_id": run_id,
             "methodology": None, "dev_activity": None, "evidence": [],
             "supersedes": None, "produced_by": "concurrency-test",
             "created_at": "2026-11-01T00:00:00+00:00"})


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    seed(s)
    yield s
    s.close()


@pytest.fixture
def client(store):
    # raise_server_exceptions=False: handler-crash evidence surfaces as the
    # sanitized 500 the wire actually shows (error boundary under test too).
    with TestClient(create_app(store, EventBus()),
                    raise_server_exceptions=False) as c:
        yield c


def _barriered(threads, body):
    """Release `threads` workers from a Barrier onto body(tid, i) ops."""
    errors = []
    barrier = threading.Barrier(threads)

    def worker(tid):
        try:
            barrier.wait(timeout=60)
        except threading.BrokenBarrierError as exc:
            errors.append(f"barrier: {exc!r}")
            return
        for i in range(OPS):
            try:
                body(tid, i)
            except Exception as exc:  # noqa: BLE001 — any escape is a failure
                errors.append(f"t{tid} i{i}: {type(exc).__name__}: {exc}")

    ths = [threading.Thread(target=worker, args=(t,)) for t in range(threads)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    return errors


# ------------------------------------------------------------ HTTP surface

def test_http_mixed_reads_and_ingest_zero_failures(client, store):
    """>=8 threads x OPS mixed list/detail/events/instance reads with
    interleaved /ingest writes — zero non-200 answers (BASE: ~14% 500s)."""
    run_ids = [f"seed-run-{r}" for r in range(RUNS)]

    def op(tid, i):
        kind = i % 6
        if kind == 0:
            r = client.get("/api/v1/runs", params={"limit": 25})
        elif kind == 1:
            r = client.get("/api/v1/runs",
                           params={"status": "done", "limit": 5})
        elif kind == 2:
            r = client.get(f"/api/v1/runs/{run_ids[tid % RUNS]}")
        elif kind == 3:
            r = client.get(f"/api/v1/runs/{run_ids[tid % RUNS]}/events",
                           params={"limit": 10})
        elif kind == 4:
            r = client.get("/api/v1/instance")
        else:
            evs = [mk_event(f"live-run-{tid}", i * 2 + k) for k in range(2)]
            r = client.post("/ingest", json={"events": evs, "origin": "live"})
        if r.status_code != 200:
            raise AssertionError(
                f"HTTP {r.status_code}: {r.text[:200]}")

    errors = _barriered(THREADS, op)
    assert not errors, f"{len(errors)} concurrent failures:\n" + "\n".join(
        errors[:10])


def test_concurrent_results_match_single_threaded_walk(client, store):
    """No dup / no miss: the union of every event the stress phase wrote
    must equal a single-threaded replay walk of the same store."""
    accepted = []

    def op(tid, i):
        if i % 4 == 0:
            client.get("/api/v1/runs")
        elif i % 4 == 1:
            client.get("/api/v1/instance")
        else:
            evs = [mk_event(f"cons-run-{tid}", i * 2 + k) for k in range(2)]
            r = client.post("/ingest", json={"events": evs, "origin": "live"})
            assert r.status_code == 200, r.text
            accepted.extend(res["event_id"] for res in r.json()["results"]
                            if res["disposition"] == "accepted")

    errors = _barriered(THREADS, op)
    assert not errors, errors[:5]

    # ground truth via the public query face, single-threaded
    seen, cursor, n_rows = set(), None, 0
    while True:
        page = list_runs_page(store, limit=25, cursor=cursor)
        for item in page["items"]:
            rid = item["run_id"]
            after = None
            while True:
                pg = store.canonical_by_run(rid, after_seq=after, limit=500)
                if not pg:
                    break
                for ev in pg:
                    seen.add(ev["event_id"])
                    n_rows += 1
                after = pg[-1]["seq"]
        if not page["next_cursor"]:
            break
        cursor = page["next_cursor"]
    # seed wrote RUNS*EVENTS_PER_RUN events; stress added `accepted`.
    assert n_rows >= RUNS * EVENTS_PER_RUN + len(accepted)
    assert len(seen) == n_rows, "duplicate event rows appeared"
    # every accepted stress event is present exactly once
    assert accepted and set(accepted) <= seen
    assert len(set(accepted)) == len(accepted)


# ------------------------------------------------------- raw store threads

def test_raw_store_read_threads_zero_errors(store):
    """Threads hitting Store read/write methods directly (same conn path as
    uvicorn's threadpool, minus HTTP): any sqlite cross-thread error fails."""
    run_ids = [f"seed-run-{r}" for r in range(RUNS)]
    detail_id = store.canonical_by_run(run_ids[0], limit=1)[0]["event_id"]

    def op(tid, i):
        kind = i % 8
        rid = run_ids[(tid + i) % RUNS]
        if kind == 0:
            store.run_ids()
        elif kind == 1:
            store.run_first_ts()
        elif kind == 2:
            store.canonical_by_run(rid, limit=10)
        elif kind == 3:
            ev = mk_event(f"raw-run-{tid}", i)
            store.write_raw({"raw_id": ev["source"]["raw_ref"],
                             "received_at": "2026-11-01T00:00:00+00:00",
                             "dataset_id": "live", "runtime": "hermes",
                             "native_id": ev["source"]["native_id"],
                             "payload": ev})
            store.put_canonical(ev)
        elif kind == 4:
            list(store.iter_raw())
        elif kind == 5:
            store.get_raw(detail_id)
            store.latest_interpretation(rid)
        elif kind == 6:
            store.activities_for_run(rid)
            store.interpretation_history(rid)
        else:
            assert run_exists(store, rid)   # the query.py read face

    errors = _barriered(THREADS, op)
    assert not errors, f"{len(errors)} concurrent failures:\n" + "\n".join(
        errors[:10])
