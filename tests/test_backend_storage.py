"""Tests for the v0.0.3 backend Store (argus/backend/storage.py) — blade 2.

Covers the plan's Task 2 Step 1 key cases:
- idempotency trinity, honest on both stores: accepted / duplicate /
  rejected+id-conflict, with the invariant that an id-conflict NEVER
  mutates the stored row (first arrival is the fact);
- duplicate-content comparison is wire-order-insensitive (JSON is
  canonicalized with sort_keys before comparing);
- canonical_by_run: seq ascending, after_seq cursor, limit;
- interpretation: append-only revision chain, latest == exactly one,
  full history queryable ascending;
- activity_index: idempotent per event_id, joinable to runs;
- run_ids: deduplicated, deterministic order (MIN(occurred_at), run_id);
- reopen persistence: WAL sqlite file survives close()/new Store().

Dict-plane round-trip against argus.events.CanonicalEvent is exercised in
test_canonical_roundtrip_matches_dataclass.
"""
import ast
import base64
import inspect
import json
import sqlite3

import pytest

from argus import events
from argus.backend.storage import Store, decode_bytes_marker


# ------------------------------------------------------------------ builders

def raw_record(event_id="0190a1b2-c3d4-7000-8000-000000000001",
                dataset_id="live", native_id="n1", payload=None):
    return {
        "raw_id": f"raw://{dataset_id}/{event_id}",
        "received_at": "2026-11-30T00:00:00Z",
        "dataset_id": dataset_id,
        "runtime": "hermes",
        "native_id": native_id,
        "payload": payload if payload is not None else {"text": "hello"},
    }


def canonical_event(event_id, run_id="run-a", seq=1, occurred_at="2026-11-30T00:00:00Z",
                    kind="message", payload=None, native_id="n1"):
    ev = events.CanonicalEvent(
        event_id=event_id,
        occurred_at=occurred_at,
        source=events.EventSource(
            runtime="hermes", native_id=native_id, native_type="session",
            raw_ref=f"raw://live/{event_id}",
        ),
        trace=events.EventTrace(run_id=run_id),
        seq=seq,
        kind=kind,
        payload=payload if payload is not None else {"role": "user", "text": "hi"},
    )
    return ev.to_dict()


def interp_record(iid, run_id="run-a", methodology=None, dev_activity=None,
                  evidence=None, supersedes=None, created_at="2026-11-30T01:00:00Z"):
    return {
        "interpretation_id": iid,
        "run_id": run_id,
        "methodology": methodology,
        "dev_activity": dev_activity,
        "evidence": evidence if evidence is not None else [],
        "supersedes": supersedes,
        "produced_by": "normalizer",
        "created_at": created_at,
    }


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


# ------------------------------------------------------- raw: idempotency

def test_raw_accepted_and_read_back(store):
    rec = raw_record()
    assert store.write_raw(rec) == ("accepted", None)
    got = store.get_raw(rec["raw_id"].rsplit("/", 1)[1])
    assert got is not None
    assert got["raw_id"] == rec["raw_id"]
    assert got["payload"] == rec["payload"]


def test_raw_event_id_derived_from_raw_id_tail(store):
    rec = raw_record(event_id="0190dead-beef-7000-8000-00000000000f")
    store.write_raw(rec)
    # get_raw keys on the event_id segment of raw_id (storage-policy §1)
    assert store.get_raw("0190dead-beef-7000-8000-00000000000f")["raw_id"] == rec["raw_id"]
    assert store.get_raw("nope") is None


def test_raw_duplicate_same_content(store):
    rec = raw_record()
    assert store.write_raw(rec) == ("accepted", None)
    assert store.write_raw(rec) == ("duplicate", None)


def test_raw_duplicate_ignores_wire_key_order(store):
    rec = raw_record(payload={"a": {"z": 1, "y": 2}, "b": [1, {"n": 1, "m": 2}]})
    store.write_raw(rec)
    # same logical content, every nested dict re-serialized in reverse order
    reordered = {**rec, "payload": {"b": [1, {"m": 2, "n": 1}], "a": {"y": 2, "z": 1}}}
    assert store.write_raw(reordered) == ("duplicate", None)


def test_raw_id_conflict_never_mutates(store):
    rec = raw_record()
    store.write_raw(rec)
    assert store.write_raw({**rec, "payload": {"text": "MUTATED"}}) == ("rejected", "id-conflict")
    assert store.get_raw(rec["raw_id"].rsplit("/", 1)[1])["payload"] == {"text": "hello"}


def test_raw_duplicate_comparison_is_payload_only(store):
    # Task 3 review fix (controller ruling): received_at is an ingestion-side
    # stamp, not event content. Same event_id, byte-identical payload,
    # DIFFERENT received_at -> duplicate (never id-conflict), and the stored
    # row keeps the FIRST received_at verbatim (先到為事實, no rewrite).
    rec = raw_record()
    assert store.write_raw(rec) == ("accepted", None)
    restamped = {**rec, "received_at": "2027-06-01T12:34:56Z"}
    assert store.write_raw(restamped) == ("duplicate", None)
    got = store.get_raw(rec["raw_id"].rsplit("/", 1)[1])
    assert got["received_at"] == rec["received_at"]
    assert got["payload"] == rec["payload"]


def test_iter_raw_dataset_filter(store):
    a = raw_record(event_id="0190a000-0000-7000-8000-00000000000a", dataset_id="live")
    b = raw_record(event_id="0190b000-0000-7000-8000-00000000000b", dataset_id="d-1")
    store.write_raw(a)
    store.write_raw(b)
    assert [r["raw_id"] for r in store.iter_raw()] == sorted([a["raw_id"], b["raw_id"]])
    assert [r["raw_id"] for r in store.iter_raw("d-1")] == [b["raw_id"]]


# ------------------------------------------------- canonical: idempotency

def test_canonical_roundtrip_matches_dataclass(store):
    ev = canonical_event("0190c000-0000-7000-8000-00000000000c")
    assert store.put_canonical(ev) == ("accepted", None)
    back = store.get_canonical(ev["event_id"])
    assert events.CanonicalEvent.from_dict(back).to_dict() == ev


def test_canonical_duplicate_and_wire_order_neutral(store):
    ev = canonical_event("0190c100-0000-7000-8000-00000000000d")
    assert store.put_canonical(ev) == ("accepted", None)
    assert store.put_canonical(ev) == ("duplicate", None)
    assert store.put_canonical(dict(reversed(list(ev.items())))) == ("duplicate", None)


def test_canonical_duplicate_ignores_payload_wire_order(store):
    ev = canonical_event("0190c110-0000-7000-8000-000000000010",
                         payload={"a": 1, "b": {"x": 1, "y": 2}})
    store.put_canonical(ev)
    reordered = {**ev, "payload": {"b": {"y": 2, "x": 1}, "a": 1}}
    assert store.put_canonical(reordered) == ("duplicate", None)
    assert store.get_canonical(ev["event_id"])["payload"] == ev["payload"]


def test_id_conflict_never_mutates(store):
    # plan Task 2 Step 1, verbatim key case
    ev = canonical_event("0190c200-0000-7000-8000-00000000000e")
    store.put_canonical(ev)
    assert store.put_canonical({**ev, "payload": {"role": "x"}}) == ("rejected", "id-conflict")
    assert store.get_canonical(ev["event_id"])["payload"] == ev["payload"]


def test_canonical_run_seq_collision_is_rejected_not_mutating(store):
    # Task 2 review carry: the UNIQUE(run_id, seq) index (canonical_run_seq)
    # refuses a fresh event_id that claims an occupied slot. Put A in
    # (run-c, seq 5); a DIFFERENT event B with the same (run-c, 5) must be
    # refused honestly and leave A byte-identical.
    a = canonical_event("0190c300-0000-7000-8000-00000000000a",
                        run_id="run-c", seq=5)
    assert store.put_canonical(a) == ("accepted", None)
    b = canonical_event("0190c301-0000-7000-8000-00000000000b",
                        run_id="run-c", seq=5)
    assert store.put_canonical(b) == ("rejected", "seq-conflict")
    assert store.get_canonical(a["event_id"]) == a  # first arrival is the fact
    assert store.get_canonical(b["event_id"]) is None
    # the underlying index really is the guard: raw insert violates it loudly
    with pytest.raises(sqlite3.IntegrityError):
        store._con.execute(
            "INSERT INTO canonical (event_id, run_id, seq, occurred_at,"
            " kind, event) VALUES ('x', 'run-c', 5, 't', 'message', '{}')")
        store._con.rollback()
    # re-put of A still answers duplicate (idempotency branch precedes)
    assert store.put_canonical(a) == ("duplicate", None)


def test_canonical_by_run_seq_order_after_seq_limit(store):
    run = "run-sort"
    for i in (2, 10, 1, 3):
        store.put_canonical(canonical_event(
            f"0190d00{i}-0000-7000-8000-00000000000f", run_id=run, seq=i))
    seqs = [e["seq"] for e in store.canonical_by_run(run)]
    assert seqs == [1, 2, 3, 10]
    assert [e["seq"] for e in store.canonical_by_run(run, after_seq=2)] == [3, 10]
    assert [e["seq"] for e in store.canonical_by_run(run, after_seq=0, limit=2)] == [1, 2]
    assert store.canonical_by_run("missing-run") == []


def test_run_ids_deterministic_order(store):
    # run-b starts first, run-a second; run-c ties with run-a -> run_id tiebreak
    store.put_canonical(canonical_event(
        "0190e000-0000-7000-8000-000000000001", run_id="run-b", seq=1,
        occurred_at="2026-01-01T00:00:00Z"))
    store.put_canonical(canonical_event(
        "0190e000-0000-7000-8000-000000000002", run_id="run-a", seq=1,
        occurred_at="2026-01-02T00:00:00Z"))
    store.put_canonical(canonical_event(
        "0190e000-0000-7000-8000-000000000003", run_id="run-z", seq=1,
        occurred_at="2026-01-02T00:00:00Z"))
    # later, higher-seq event in run-b must NOT move it (MIN, not MAX)
    store.put_canonical(canonical_event(
        "0190e000-0000-7000-8000-000000000004", run_id="run-b", seq=2,
        occurred_at="2026-05-05T00:00:00Z"))
    assert store.run_ids() == ["run-b", "run-a", "run-z"]


# ------------------------------------------------------ interpretation

def test_interpretation_append_and_latest(store):
    r1 = interp_record("01910000-0000-7000-8000-000000000001",
                       created_at="2026-11-30T01:00:00Z")
    r2 = interp_record("01910000-0000-7000-8000-000000000002",
                       methodology="superpowers", dev_activity=True,
                       evidence=[{"type": "fingerprint", "ref": "0190abc", "value": "superpowers:plan"}],
                       supersedes=r1["interpretation_id"],
                       created_at="2026-11-30T02:00:00Z")
    store.put_interpretation(r1)
    store.put_interpretation(r2)
    latest = store.latest_interpretation("run-a")
    assert latest["interpretation_id"] == r2["interpretation_id"]
    assert latest["methodology"] == "superpowers"
    assert latest["dev_activity"] is True
    assert latest["evidence"] == r2["evidence"]
    assert latest["supersedes"] == r1["interpretation_id"]
    hist = store.interpretation_history("run-a")
    assert [h["interpretation_id"] for h in hist] == [r1["interpretation_id"], r2["interpretation_id"]]
    assert store.latest_interpretation("nope") is None
    assert store.interpretation_history("nope") == []


def test_interpretation_nulls_survive(store):
    r = interp_record("01911000-0000-7000-8000-000000000003",
                      methodology=None, dev_activity=False)
    store.put_interpretation(r)
    got = store.latest_interpretation("run-a")
    assert got["methodology"] is None
    assert got["dev_activity"] is False
    assert got["supersedes"] is None


def test_interpretation_revision_chain_two_versions_latest_one(store):
    # Review Focus 4 at store level: unknown -> superpowers keeps both, latest is one
    unknown = interp_record("01912000-0000-7000-8000-000000000004",
                            created_at="2026-11-30T01:00:00Z")
    sp = interp_record("01912000-0000-7000-8000-000000000005",
                       methodology="superpowers",
                       supersedes=unknown["interpretation_id"],
                       created_at="2026-11-30T03:00:00Z")
    store.put_interpretation(unknown)
    store.put_interpretation(sp)
    assert len(store.interpretation_history("run-a")) == 2
    assert store.latest_interpretation("run-a")["interpretation_id"] == sp["interpretation_id"]


def test_interpretation_append_only_no_mutate_path(store):
    r = interp_record("01913000-0000-7000-8000-000000000006")
    store.put_interpretation(r)
    with pytest.raises(ValueError):  # different content under same id -> refused
        store.put_interpretation({**r, "methodology": "lied"})
    # identical replay is a no-op duplicate, never a rewrite
    store.put_interpretation(r)
    assert store.latest_interpretation("run-a")["methodology"] is None


def test_store_module_has_no_update_or_delete(store):
    import inspect
    from argus.backend import storage
    text = inspect.getsource(storage).upper()
    assert "UPDATE " not in text
    assert "DELETE FROM" not in text


# ---------------------------------------------------------- activity index

def test_activity_index_roundtrip_and_idempotency(store):
    ev = canonical_event("01914000-0000-7000-8000-000000000001", run_id="run-act", seq=1)
    store.put_canonical(ev)
    store.put_activity(ev["event_id"], "READ", "read_file", "hermes-v1")
    store.put_activity(ev["event_id"], "READ", "read_file", "hermes-v1")  # duplicate no-op
    rows = store.activities_for_run("run-act")
    assert rows == [{
        "event_id": ev["event_id"], "category": "READ",
        "activity": "read_file", "mapping_version": "hermes-v1",
    }]
    with pytest.raises(ValueError):  # honest: never rewrite an index row
        store.put_activity(ev["event_id"], "WRITE", "read_file", "hermes-v1")


def test_activities_for_run_seq_order_across_events(store):
    for i in (2, 1):
        ev = canonical_event(f"0191500{i}-0000-7000-8000-000000000002", run_id="run-ord", seq=i)
        store.put_canonical(ev)
        store.put_activity(ev["event_id"], "TEST" if i == 2 else "UNKNOWN", f"t{i}", "hermes-v1")
    assert [r["category"] for r in store.activities_for_run("run-ord")] == ["UNKNOWN", "TEST"]
    assert store.activities_for_run("missing") == []


# ------------------------------------------------------------ persistence

def test_reopen_persistence(tmp_path):
    path = tmp_path / "argus.db"
    s = Store(path)
    ev = canonical_event("01916000-0000-7000-8000-000000000001", run_id="run-p")
    rec = raw_record(event_id=ev["event_id"])
    s.write_raw(rec)
    s.put_canonical(ev)
    s.put_interpretation(interp_record("01916000-0000-7000-8000-000000000002", run_id="run-p"))
    s.put_activity(ev["event_id"], "META", "x", "hermes-v1")
    s.close()

    s2 = Store(path)
    try:
        assert s2.get_raw(ev["event_id"])["raw_id"] == rec["raw_id"]
        assert s2.get_canonical(ev["event_id"]) == ev
        assert s2.write_raw(rec) == ("duplicate", None)
        assert s2.latest_interpretation("run-p")["run_id"] == "run-p"
        assert s2.activities_for_run("run-p")[0]["category"] == "META"
        # WAL really is on
        assert s2._con.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    finally:
        s2.close()


# ------------------------------------------------------ bytes / BLOB plane

def test_bytes_payload_encodes_losslessly_at_the_boundary(store):
    """Real state.db rows carry BLOB columns (fix round 1, blade-6 smoke).
    They cross json.dumps as {'__bytes_b64__': base64} — lossless and
    self-describing; no str() coercion, no drop, no crash."""
    blob = b"\x00\xff\x13binary\xff"
    rec = raw_record(payload={"content": "ok", "ident": blob})
    assert store.write_raw(rec) == ("accepted", None)
    stored = store._con.execute(
        "SELECT payload FROM raw WHERE raw_id = ?", (rec["raw_id"],)
    ).fetchone()[0]
    parsed = json.loads(stored)  # the TEXT column is valid JSON
    assert parsed["ident"] == {"__bytes_b64__":
                               base64.b64encode(blob).decode("ascii")}
    assert parsed["content"] == "ok"
    got = store.get_raw(rec["raw_id"].rsplit("/", 1)[-1])
    assert decode_bytes_marker(got["payload"]["ident"]) == blob
    # re-write: the SAME bytes (even a fresh object) compare duplicate —
    # encoding is deterministic, so RF3 idempotency survives real data
    assert store.write_raw(raw_record(payload={"content": "ok",
                                               "ident": bytes(blob)})) == \
        ("duplicate", None)
    # different bytes under the same id -> honest id-conflict, row untouched
    assert store.write_raw(raw_record(payload={"content": "ok",
                                               "ident": b"other"})) == \
        ("rejected", "id-conflict")
    assert store.get_raw(rec["raw_id"].rsplit("/", 1)[-1])["payload"]["ident"] \
        == parsed["ident"]


def test_non_json_type_other_than_bytes_still_raises(store):
    """Only bytes-like values are encoded — a set stays an honest TypeError
    (no silent coercion of the uncoercible)."""
    with pytest.raises(TypeError):
        store.write_raw(raw_record(payload={"weird": {1, 2}}))


# ---------------------- v0.0.3.2 T1: store-lock semantics pins -------------

def _with_lock_regions(tree, name, attr):
    """(first-body-line, last-line) of every `with <name>.<attr>:` block."""
    regions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                ce = item.context_expr
                if (isinstance(ce, ast.Attribute) and ce.attr == attr
                        and isinstance(ce.value, ast.Name)
                        and ce.value.id == name):
                    end = node.lineno
                    for sub in ast.walk(node):
                        end = max(end, getattr(sub, "lineno", node.lineno),
                                  getattr(sub, "end_lineno", node.lineno))
                    regions.append((node.body[0].lineno, end))
    return regions


def _unlocked_connection_lines(source, owner, lock_attr):
    """Line numbers touching <owner>._con outside a <owner>._lock region."""
    tree = ast.parse(source)
    regions = _with_lock_regions(tree, owner, lock_attr)
    exempt = set()       # __init__ runs before the Store is shared — exempt
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "__init__":
            exempt.update(range(node.lineno, node.end_lineno + 1))
    bad = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and node.attr == "_con"
                and isinstance(node.value, ast.Name)
                and node.value.id == owner):
            if node.lineno not in exempt and not any(
                    lo <= node.lineno <= hi for lo, hi in regions):
                bad.append(node.lineno)
    return bad


def test_storage_module_has_zero_unlocked_connection_uses():
    """Review Focus 2 (grep 比對，不留旁路): every self._con statement in
    storage.py sits inside a `with self._lock:` block — reads included.
    Only __init__ (connect + PRAGMAs, single-threaded construction) is
    exempt. Structural mutation guard for the T1 fix."""
    from argus.backend import storage
    bad = _unlocked_connection_lines(
        inspect.getsource(storage), "self", "_lock")
    assert not bad, f"unlocked self._con uses at lines {bad}"


def test_query_module_has_zero_unlocked_connection_uses():
    """The one read query.py makes straight off the connection
    (run_exists, T1 audit) must hold the store lock too."""
    from argus.backend import query
    bad = _unlocked_connection_lines(inspect.getsource(query),
                                     "store", "_lock")
    assert not bad, f"unlocked store._con uses at lines {bad}"


class _FlakyConn:
    """Connection stand-in raising OperationalError <message> on the first
    `fail_first` execute() calls, then delegating to the real connection."""

    def __init__(self, real, fail_first, message="database is locked"):
        self.real = real
        self.fail_first = fail_first
        self.message = message
        self.calls = 0

    def execute(self, *args, **kwargs):
        self.calls += 1
        if self.calls <= self.fail_first:
            raise sqlite3.OperationalError(self.message)
        return self.real.execute(*args, **kwargs)

    def commit(self):
        return self.real.commit()

    def rollback(self):
        return self.real.rollback()

    def close(self):
        return self.real.close()


def test_busy_timeout_pragma_is_set(store):
    """Design §1.2 (fix round 1, F-2: 2000ms, not 5000 — the true worst
    stall is attempts x timeout, so the smaller honest budget ships; see
    the connect-site comment in storage.py for the math)."""
    from argus.backend import storage
    assert storage._BUSY_TIMEOUT_MS == 2000
    assert store._con.execute("PRAGMA busy_timeout").fetchone()[0] == 2000


def test_busy_error_gets_bounded_retry_then_raises(store, monkeypatch):
    """Still-busy after _BUSY_RETRIES re-raises UNCHANGED — the app's error
    boundary owns the 500; the store never swallows into 200/empty."""
    from argus.backend import storage
    sleeps = []
    monkeypatch.setattr(storage.time, "sleep", sleeps.append)
    real = store._con
    store._con = _FlakyConn(real, fail_first=10**6)
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.run_ids()
    finally:
        store._con = real
    assert store._con is real and real is not None  # connection restored
    assert storage._BUSY_RETRIES == 3
    assert len(sleeps) == 3 and set(sleeps) == {storage._BUSY_BACKOFF_S}


def test_busy_error_recovers_within_retry_budget(store, monkeypatch):
    """A transient lock held only 2 attempts deep yields a correct read."""
    from argus.backend import storage
    monkeypatch.setattr(storage.time, "sleep", lambda s: None)
    store.write_raw(raw_record(event_id=(
        "01916000-0000-7000-8000-0000000000aa")))
    real = store._con
    store._con = _FlakyConn(real, fail_first=2)
    try:
        got = store.get_raw("01916000-0000-7000-8000-0000000000aa")
    finally:
        store._con = real
    assert got is not None and got["raw_id"] == (
        "raw://live/01916000-0000-7000-8000-0000000000aa")


def test_non_busy_operational_error_is_never_retried(store, monkeypatch):
    """Only 'locked/busy' messages retry — real SQL errors surface on the
    first attempt, no silent latency, no error swallowing."""
    from argus.backend import storage
    sleeps = []
    monkeypatch.setattr(storage.time, "sleep", sleeps.append)
    real = store._con
    store._con = _FlakyConn(real, fail_first=10**6,
                            message="no such table: nope")
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.run_ids()
    finally:
        store._con = real
    assert sleeps == []


def test_write_ops_share_the_busy_retry(store, monkeypatch):
    """Write bodies re-check state under the lock, so a locked failure
    retries the whole (re-runnable) operation, then raises honestly."""
    from argus.backend import storage
    monkeypatch.setattr(storage.time, "sleep", lambda s: None)
    real = store._con
    conn = _FlakyConn(real, fail_first=10**6)
    store._con = conn
    try:
        with pytest.raises(sqlite3.OperationalError):
            store.write_raw(raw_record(event_id=(
                "01916000-0000-7000-8000-0000000000bb")))
    finally:
        store._con = real
    assert conn.calls == 1 + storage._BUSY_RETRIES
