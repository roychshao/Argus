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

Fix round 1 (review F-1): three GENUINE cross-process contention tests —
no mocks, no _FlakyConn: a real second OS process holds ``BEGIN IMMEDIATE``
on the same database file while this process hammers Store reads/writes.
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time

import pytest
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.query import run_exists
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

    # ground truth via the STORE's full run spine, single-threaded.
    # v0.0.12 Task 4: the list face is full-mask-filtered to bound runs by
    # design, so the no-dup/no-miss replay ground truth is the full
    # store spine (store.run_ids()), not the filtered list — keeping the
    # assertion at full strength over EVERY run's events.
    seen, n_rows = set(), 0
    for rid in store.run_ids():
        after = None
        while True:
            pg = store.canonical_by_run(rid, after_seq=after, limit=500)
            if not pg:
                break
            for ev in pg:
                seen.add(ev["event_id"])
                n_rows += 1
            after = pg[-1]["seq"]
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
        else:
            assert run_exists(store, rid)   # the query.py read face

    errors = _barriered(THREADS, op)
    assert not errors, f"{len(errors)} concurrent failures:\n" + "\n".join(
        errors[:10])


# ------------------------------------------------- cross-process contention
# Review F-1 (fix round 1): the mock-based recovery tests cannot see
# transaction-state poisoning, so these tests use a REAL second process:
# python -c opens the same SQLite file, takes BEGIN IMMEDIATE, inserts a
# canonical row, prints READY, sleeps hold_ms, COMMITs. The Store in this
# process hammers reads and writes across that window. Zero mocks.

_HOLDER_SCRIPT = """
import sqlite3, sys, time
db, hold_ms, ev_id, ev_json = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
con = sqlite3.connect(db)
con.execute("PRAGMA busy_timeout=15000")
while True:  # wait out our own side's brief write ops before grabbing the lock
    try:
        con.execute("BEGIN IMMEDIATE")
        break
    except sqlite3.OperationalError:
        time.sleep(0.02)
con.execute(
    "INSERT INTO canonical (event_id, run_id, seq, occurred_at, kind, event)"
    " VALUES (?, 'holder-run', 0, '2026-11-01T00:00:00+00:00', 'message', ?)",
    (ev_id, ev_json))
print("READY", flush=True)
time.sleep(hold_ms / 1000.0)
con.commit()
con.close()
"""

HOLDER_EVENT_JSON = json.dumps({
    "event_id": "019f-holder-0000-0000-000000000000",
    "occurred_at": "2026-11-01T00:00:00+00:00",
    "source": {"runtime": "hermes", "native_id": "holder",
               "native_type": "message",
               "raw_ref": "raw://live/019f-holder-0000-0000-000000000000"},
    "trace": {"run_id": "holder-run"}, "seq": 0, "kind": "message",
    "payload": {"role": "user", "text": "written-by-external-process"},
})


def _start_holder(db_path, hold_ms):
    """Spawn the contender; block until it confirms the write lock is HELD.

    Waits for the holder's READY line WITHOUT select.select on the pipe:
    select(2) only works on sockets under Windows, not on pipes, so a
    background thread reads the line and hands it back through a queue with
    a timeout — cross-platform, same wait-then-read semantics as before.
    """
    proc = subprocess.Popen(
        [sys.executable, "-c", _HOLDER_SCRIPT, str(db_path), str(int(hold_ms)),
         json.loads(HOLDER_EVENT_JSON)["event_id"], HOLDER_EVENT_JSON],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    q = queue.Queue()

    def _read_ready():
        try:
            q.put(proc.stdout.readline())
        except Exception:  # a read error == no READY; never hang the caller
            q.put("")

    threading.Thread(target=_read_ready, daemon=True).start()
    try:
        line = q.get(timeout=15)
    except queue.Empty:
        line = ""
    if line.strip() != "READY":
        try:
            rest = proc.communicate(timeout=5)[0] or ""
        except subprocess.TimeoutExpired:
            proc.kill()
            rest = ""
        pytest.fail(f"holder never took the lock: {line!r} {rest[:2000]!r}")
    return proc


def _finish_holder(proc):
    proc.stdout.read()
    proc.wait(timeout=15)
    assert proc.returncode == 0, "holder process died mid-contention"


BASE_TS_A = "2026-11-01T00:00:00+00:00"


def test_contention_shorter_than_busy_timeout_stalls_bounded(tmp_path):
    """F-2 stall budget: a ~300ms external hold must cost ~300ms, not the
    old ~20s worst case — the write succeeds through sqlite's INTERNAL wait,
    and the held commit is visible with zero retries burned."""
    path = tmp_path / "a.db"
    store = Store(path)
    try:
        holder = _start_holder(path, 300)
        t0 = time.monotonic()
        ev = mk_event("stall-run", 0)
        assert store.write_raw({
            "raw_id": ev["source"]["raw_ref"], "received_at": BASE_TS_A,
            "dataset_id": "live", "runtime": "hermes",
            "native_id": ev["source"]["native_id"], "payload": ev}) == \
            ("accepted", None)
        assert store.put_canonical(ev) == ("accepted", None)
        elapsed = time.monotonic() - t0
        _finish_holder(holder)
        assert elapsed < 2.0, \
            f"300ms contention cost {elapsed:.2f}s — stall budget broken"
        # the holder's commit is visible immediately: no stale snapshot
        assert store.run_ids() == ["holder-run", "stall-run"] or \
            "holder-run" in store.run_ids()
    finally:
        store.close()


def test_contention_longer_than_busy_timeout_recovers_via_retry(tmp_path):
    """F-1 core: contention EXCEEDS busy_timeout, so a real
    OperationalError('database is locked') fires. Without rollback-on-busy
    the retry re-executes inside the failed open transaction: every attempt
    after the first fails instantly, the op raises, and the shared conn is
    POISONED — later reads answer from the stale WAL snapshot (the holder's
    committed run invisible => a dashboard 200 with 'no new runs') and
    later writes fail in milliseconds forever. With the fix, attempt 2
    starts from a fresh snapshot and recovers within the retry budget."""
    from argus.backend import storage
    path = tmp_path / "b.db"
    store = Store(path)
    try:
        timeout_ms = store._con.execute("PRAGMA busy_timeout").fetchone()[0]
        budget_s = ((storage._BUSY_RETRIES + 1) * timeout_ms
                    + storage._BUSY_RETRIES * storage._BUSY_BACKOFF_S * 1000) / 1000
        holder = _start_holder(path, timeout_ms + 250)

        # hammer READS through the Store during the whole hold
        stop = threading.Event()
        hammer_errors = []

        def reader(tid):
            while not stop.is_set():
                try:
                    store.run_ids()
                    store.canonical_by_run("holder-run", limit=5)
                except Exception as exc:  # noqa: BLE001
                    hammer_errors.append(f"t{tid}: {exc!r}")
                time.sleep(0.005)
        readers = [threading.Thread(target=reader, args=(t,), daemon=True)
                   for t in range(2)]
        # hammer WRITEs too (fire-and-record; final asserts own the timing)
        writers_done = []

        def writer(tid):
            try:
                store.put_canonical(mk_event(f"bwrite-run-{tid}", 0))
                writers_done.append(tid)
            except Exception as exc:  # noqa: BLE001
                hammer_errors.append(f"w{tid}: {exc!r}")
        writers = [threading.Thread(target=writer, args=(t,)) for t in range(2)]

        for t in readers + writers:
            t.start()
        t0 = time.monotonic()
        probe = mk_event("bprobe-run", 0)
        verdict = store.put_canonical(probe)  # poisoned build: RAISES (RED)
        recovered = time.monotonic() - t0
        for t in writers:
            t.join(timeout=budget_s + 5)
        stop.set()
        for t in readers:
            t.join(timeout=5)
        _finish_holder(holder)

        assert not hammer_errors, hammer_errors[:5]
        assert verdict == ("accepted", None)
        assert len(writers_done) == 2, "contended writes never recovered"
        assert recovered < budget_s, \
            f"recovery took {recovered:.2f}s >= retry budget {budget_s:.2f}s"

        # post-contention: reads are FRESH and writes are INSTANT — the
        # single most damning F-1 signature is the stale 200 read.
        seen = store.run_ids()
        assert "holder-run" in seen, "stale-snapshot read: holder invisible"
        assert store.get_canonical(
            probe["event_id"]) is not None, "probe write not visible"
        for k in range(2):
            t1 = time.monotonic()
            assert store.put_canonical(mk_event(f"heal-run-{k}", 0)) == \
                ("accepted", None)
            assert time.monotonic() - t1 < 0.5, \
                "post-contention write still poisoned (slow or failing)"
    finally:
        store.close()


def test_eventual_busy_failure_sanitized_500_and_no_poison_left(tmp_path):
    """The budget-exhausted path, over the REAL wire: a hold LONGER than
    the full retry budget (busy_timeout sped up on this Store's conn to
    keep the test fast — mechanism, not shipped number) must answer
    POST /ingest with the sanitized 500 internal-error — never 200, never
    an empty success — and must leave the shared conn ROLLBACK-CLEAN so
    the next read sees the holder's freshly committed run (not a stale
    snapshot)."""
    from argus.backend import storage
    path = tmp_path / "c.db"
    store = Store(path)
    try:
        FAST_MS = 150
        store._con.execute(f"PRAGMA busy_timeout={FAST_MS}")  # per-conn
        budget_ms = ((storage._BUSY_RETRIES + 1) * FAST_MS
                     + storage._BUSY_RETRIES * storage._BUSY_BACKOFF_S * 1000)
        # v0.0.12 Task 4 full-mask: the list shows only BOUND runs — bind
        # holder-run up front so the fresh-read assertion below
        # (`"holder-run" in ids`) tests the poison law, not the by-design
        # full-mask filter. run_profile_bind is a SEPARATE table; the pre-insert
        # does not interfere with the holder's canonical writes.
        store.record_profile_binding("holder-run", "holder-prof")
        holder = _start_holder(path, budget_ms + 400)
        with TestClient(create_app(store, EventBus()),
                        raise_server_exceptions=False) as client:
            r = client.post("/ingest", json={
                "events": [mk_event("c-http-run", 0)], "origin": "live"})
            _finish_holder(holder)
            assert r.status_code == 500, r.text[:200]
            body = r.json()
            assert body["error"]["code"] == "internal-error"
            assert "locked" not in r.text and "database" not in r.text.lower(), \
                "raw sqlite detail leaked to the wire"
            # contention is OVER and the write legitimately failed — but the
            # conn must NOT be poisoned: this read must be fresh (poisoned
            # build answers 200 with the holder's run missing => RED)
            g = client.get("/api/v1/runs")
            assert g.status_code == 200, g.text[:200]
            ids = [it["run_id"] for it in g.json()["items"]]
            assert "holder-run" in ids, \
                "stale-snapshot 200 after failed txn — conn poisoned"
            assert "c-http-run" not in ids, "failed write must not persist"
    finally:
        store.close()
