"""SQLite persistence for the v0.0.3 standalone backend (blade 2).

Five append-friendly stores in one WAL database (design spec §架構):

    raw            RawEvent Store — permanent, append-only (storage-policy §1, §4)
    canonical      Canonical Store — derived, rebuildable from raw (§3)
    interpretation Interpretation Store — revision chain, one row per judgment
                   version; the column table is contracts/semantic-pipeline.md
                   §Record, field-for-field (8 columns) — v0.0.6 T2 adds ONE
                   additive nullable column, recognition (§5.4; old DBs pick
                   it up via the idempotent PRAGMA-then-ALTER in __init__)
    activity_index activity taxonomy index — derived; the row shape is
                   contracts/activity-taxonomy.md §Index, field-for-field
    import_manifest (dataset_id, native_key) -> event_id, append-only — the
                   importer's id-determinism ledger (Task 3 ruling R1): the
                   first import of a dataset mints UUIDv7s and records them;
                   re-import reuses the recorded ids so every event lands
                   `duplicate` (Review Focus 3). native_key is
                   '<native_type>:<native_id>' of the raw row. manifest_put
                   is the ONLY insert path; it never updates or deletes.

Idempotency is honest and identical on both event stores (storage-policy §3):
same id + same content -> ("duplicate", None); same id + different content
-> ("rejected", "id-conflict") and the stored row is NEVER touched — first
arrival is the fact. Duplicate comparison canonicalizes JSON with
sort_keys before comparing, so wire key order can never fabricate an
id-conflict; payloads/records are stored as TEXT via
json.dumps(..., sort_keys=True, separators=(",", ":")).  bytes values
(real state.db BLOB columns) cross that boundary losslessly as
{"__bytes_b64__": base64} markers — see BYTES_KEY below; never str()-coerced,
never dropped.

On the raw plane, "content" is the payload JSON ONLY (contract phrase:
同 id、同內容 — 內容 = payload). received_at is an ingestion-side stamp,
not event content, so it is excluded from the duplicate/id-conflict
comparison (Task 3 review fix, controller ruling): a re-submit of an
identical payload under a different received_at is a duplicate, and the
stored row keeps its FIRST-arrival received_at verbatim (先到為事實).
dataset_id is already carried in the raw_id key itself; runtime/native_id
ride along as honest first-arrival metadata, never rewritten.

The interpretation and activity tables expose no mutate path at all:
re-appending an identical row is a no-op; re-appending different content
under an existing id raises ValueError("id-conflict"). This store never
issues a mutate or a row-removal statement (append-only by construction —
grep-verified by tests).

Reads are replay-friendly: iter_raw is fully deterministic (raw_id order)
and v0.0.4 T2-paged — a keyset walk of raw_id pages, each page one short
lock hold, so no read can strand another store user behind a whole-corpus
snapshot; canonical_by_run orders by seq, run_ids orders by
MIN(occurred_at) with a run_id tiebreak, interpretation history by
created_at ascending.

Concurrency (v0.0.3.2 T1, design §1): ONE connection serves every thread
(check_same_thread=False), so EVERY statement on it — reads included, not
just writes — runs under ``self._lock``; WAL alone does not make concurrent
use of a single connection safe. A second defense covers OTHER processes:
PRAGMA busy_timeout=2000 at connect, plus a bounded retry (3 x 50ms, with
a transaction ROLLBACK between busy attempts — fix round 1, F-1; worst-case
write stall is 4 x 2.0s + 0.15s = 8.15s, see the connect-site math) on the
transient OperationalError "locked/busy" — a still-failing operation raises
unchanged and the app's error boundary keeps sanitizing it to 500
internal-error; nothing is ever swallowed into a 200 or an empty list.

Store is a DUMB, HONEST persistence layer: stdlib sqlite3 only, no FastAPI,
no validation of event dicts — CanonicalEvent law enforcement is the
caller's job (argus.events, Tasks 3/5).
"""
import base64
import json
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Iterator

# Canonical JSON encoding used for BOTH storage and duplicate comparison:
# key order and whitespace on the wire must never change identity.
_DUMP = dict(sort_keys=True, separators=(",", ":"))

#: Self-describing, lossless encoding for bytes/bytearray values that meet
#: json.dumps — real state.db rows carry BLOB columns (e.g. messages
#: .display_identity) and sqlite hands them to us as `bytes` (fix round 1,
#: blade-6 smoke: importing a real home crashed with
#: "TypeError: Object of type bytes is not JSON serializable"). A BLOB is
#: mapped to {"__bytes_b64__": <base64 text>} — never str()-coerced (the
#: repr "b'\\x00..'" would rewrite bytes into lies) and never dropped
#: (storage-policy §1: the raw plane is verbatim). base64 is injective and
#: the marker key names the type, so the value is decodable back to the
#: exact original bytes (pinned per-row in
#: tests/test_backend_import.py::test_real_state_db_imports_verbatim).
#: The encoding lives at the SERIALIZER boundary (json_bytes_default is
#: wired as default= into every backend json.dumps site): in-memory dicts
#: keep real bytes; only stored TEXT and wire serializations carry the
#: marker form. Honesty tradeoff, stated: downstream full-text scans
#: (interpretation fingerprint sweep) see the base64 marker, not raw bytes
#: — binary payloads were never greppable text, and the lossless
#: round-trip through source.raw_ref remains the cure
#: (contracts/semantic-pipeline.md §Full-Text). Values no json.dumps can
#: take (sets, custom objects...) still raise TypeError — honest, loud.
BYTES_KEY = "__bytes_b64__"


def json_bytes_default(obj):
    """json.dumps(default=) hook: encode bytes losslessly, pass nothing else.

    Anything that is not a bytes-like raises TypeError from json itself
    (this hook re-raises for unknown types) — coercion of the uncoercible
    stays forbidden."""
    if isinstance(obj, (bytes, bytearray, memoryview)):
        return {BYTES_KEY: base64.b64encode(bytes(obj)).decode("ascii")}
    raise TypeError(f"Object of type {type(obj).__name__} "
                    "is not JSON serializable")


def decode_bytes_marker(value):
    """Inverse of BYTES_KEY encoding: marker dict -> original bytes.
    Non-markers pass through unchanged (single values; iterate dicts to
    undo a whole payload)."""
    if (isinstance(value, dict) and set(value) == {BYTES_KEY}
            and isinstance(value[BYTES_KEY], str)):
        return base64.b64decode(value[BYTES_KEY], validate=True)
    return value


_DDL = (
    """
    CREATE TABLE IF NOT EXISTS raw (
        raw_id      TEXT PRIMARY KEY,
        event_id    TEXT NOT NULL UNIQUE,
        received_at TEXT NOT NULL,
        dataset_id  TEXT NOT NULL,
        runtime     TEXT NOT NULL,
        native_id   TEXT NOT NULL,
        payload     TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS canonical (
        event_id    TEXT PRIMARY KEY,
        run_id      TEXT NOT NULL,
        seq         INTEGER NOT NULL,
        occurred_at TEXT NOT NULL,
        kind        TEXT NOT NULL,
        event       TEXT NOT NULL
    )
    """,
    "CREATE UNIQUE INDEX IF NOT EXISTS canonical_run_seq "
    "ON canonical (run_id, seq)",
    """
    CREATE TABLE IF NOT EXISTS interpretation (
        interpretation_id TEXT PRIMARY KEY,
        run_id            TEXT NOT NULL,
        methodology       TEXT,
        dev_activity      INTEGER,
        evidence          TEXT NOT NULL,
        supersedes        TEXT,
        produced_by       TEXT NOT NULL,
        created_at        TEXT NOT NULL,
        recognition       TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS interpretation_run "
    "ON interpretation (run_id, created_at)",
    """
    CREATE TABLE IF NOT EXISTS activity_index (
        event_id        TEXT PRIMARY KEY,
        category        TEXT NOT NULL,
        activity        TEXT NOT NULL,
        mapping_version TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS import_manifest (
        dataset_id TEXT NOT NULL,
        native_key TEXT NOT NULL,
        event_id   TEXT NOT NULL UNIQUE
    )
    """,
    "CREATE INDEX IF NOT EXISTS manifest_lookup ON import_manifest"
    " (dataset_id, native_key)",
    """
    CREATE TABLE IF NOT EXISTS run_profile_bind (
        run_id     TEXT PRIMARY KEY,
        profile_id TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS worker_profile_bind (
        worker_id  TEXT PRIMARY KEY,
        profile_id TEXT NOT NULL
    )
    """,
)


_BUSY_RE = re.compile(r"locked|busy", re.IGNORECASE)
_BUSY_TIMEOUT_MS = 2000  # PRAGMA busy_timeout at connect — see math below
_BUSY_RETRIES = 3        # bounded: the 4th transient failure re-raises
_BUSY_BACKOFF_S = 0.05   # linear 50ms steps, slept OUTSIDE the store lock

#: v0.0.4 T2 (design §2): iter_raw keyset page size — the store lock is
#: taken and released once per page, so an import-scale raw scan can never
#: hold it longer than one page fetch (the bound test in
#: tests/test_backend_storage.py measures both sides of that promise).
#: Callers may override per call via iter_raw(chunk=...); 0/negative is a
#: programming error and raises.
RAW_ITER_CHUNK = 2000


def _canonical_json(value: object) -> str:
    return json.dumps(value, default=json_bytes_default, **_DUMP)


class Store:
    """One sqlite file, four stores, honest idempotency (see module docstring)."""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._con = sqlite3.connect(str(self.path), check_same_thread=False)
        self._con.execute("PRAGMA journal_mode=WAL")
        self._con.execute("PRAGMA foreign_keys=ON")
        # v0.0.3.2 T1 (design §1.2, fix round 1 / review F-2): explicit
        # busy_timeout against OTHER processes touching the file;
        # same-process safety is the lock's job. 2000ms, NOT the old 5000:
        # every retry attempt can burn the FULL internal timeout waiting,
        # so the true worst-case write stall is
        #     (_BUSY_RETRIES + 1) x _BUSY_TIMEOUT_MS
        #       + _BUSY_RETRIES x _BUSY_BACKOFF_S
        #     = 4 x 2.0s + 3 x 0.05s = 8.15s   (at 5000ms it was 20.15s).
        # Recovery from a contention that ends inside that window lands
        # within ~busy_timeout + one backoff after the holder releases —
        # proven cross-process (no mocks) by
        # tests/test_backend_concurrency.py::
        # test_contention_longer_than_busy_timeout_recovers_via_retry.
        self._con.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")
        with self._lock:
            for stmt in _DDL:
                self._con.execute(stmt)
            # v0.0.6 T2 (design §5.4/§6): the interpretation plane gains
            # ONE additive nullable column. Fresh DBs get it from the
            # CREATE above; pre-v0.0.6 DBs skip the IF NOT EXISTS and are
            # migrated here — PRAGMA-then-ALTER, executed ONLY when the
            # column is missing, so repeated opens are idempotent and the
            # null-then-value history of old records is honest (§NULL
            # backfill). Fact-stream tables (raw/canonical/activity_index/
            # import_manifest): ZERO statements touched — red line.
            _icols = [r[1] for r in self._con.execute(
                "PRAGMA table_info(interpretation)")]
            if "recognition" not in _icols:
                self._con.execute("ALTER TABLE interpretation"
                                  " ADD COLUMN recognition TEXT")
            self._con.commit()

    # ------------------------------------------- locking primitives (T1)

    def _retry_on_busy(self, operation):
        """Run ``operation`` with a bounded retry on transient lock pain.

        Only sqlite3.OperationalError whose message says locked/busy
        retries — _BUSY_RETRIES times, linear _BUSY_BACKOFF_S sleeps
        (outside the lock, which operation has already released). Anything
        else, and a still-busy 4th attempt, re-raises unchanged: the app's
        error boundary sanitizes to 500 internal-error (existing semantics,
        zero error swallowing). Every operation passed here must be
        re-runnable: it re-checks state under the lock on each attempt.

        Fix round 1 (review F-1): a busy failure under CROSS-PROCESS
        contention can leave this connection inside a half-aborted
        transaction — its WAL read snapshot pinned, so retries fail
        INSTANTLY (SQLite never runs the busy handler for a read->write
        upgrade) and, far worse, later reads answer from the stale snapshot
        forever (an honest-looking 200 with "no new runs"). The
        re-runnability premise therefore needs an actuator: on every busy
        OperationalError — before the retry sleep AND before the final
        raise — roll the connection back under the lock, so each attempt
        starts from a fresh snapshot and no poison survives the raise.
        """
        for attempt in range(_BUSY_RETRIES + 1):
            try:
                return operation()
            except sqlite3.OperationalError as exc:
                if not _BUSY_RE.search(str(exc)):
                    raise
                with self._lock:
                    self._con.rollback()
                if attempt == _BUSY_RETRIES:
                    raise
                time.sleep(_BUSY_BACKOFF_S)

    def _read(self, sql, params=()):
        """The one read face (v0.0.3.2 T1): SELECT under the store lock,
        rows materialized before the lock is released, bounded busy retry.

        Materializing (fetchall) instead of returning a live cursor is what
        makes reads safe to interleave with writes on the shared connection
        — a cursor stepped outside the lock IS the old race.
        """
        def op():
            with self._lock:
                return self._con.execute(sql, params).fetchall()
        return self._retry_on_busy(op)

    # ------------------------------------------------------------ raw store

    def write_raw(self, raw: dict) -> tuple[str, str | None]:
        """Idempotent append of a RawEvent (openapi components RawEvent).

        The indexed event_id column is the last segment of raw_id
        ('raw://<dataset_id>/<event_id>' — storage-policy §1: raw and
        canonical share one UUID, that pairing is the audit trail).

        Duplicate comparison is the payload JSON ONLY (canonicalized via
        _canonical_json). received_at is an ingestion-side stamp, not
        event content — it is excluded so that Task 5's live /ingest can
        never turn an identical-payload re-submit into an id-conflict
        (Task 3 review fix, controller ruling). The stored row is never
        rewritten: first arrival's received_at is the fact.
        """
        key = raw["raw_id"]
        event_id = key.rsplit("/", 1)[-1]
        params = (
            key,
            event_id,
            raw["received_at"],
            raw["dataset_id"],
            raw["runtime"],
            raw["native_id"],
            _canonical_json(raw["payload"]),
        )
        def op():
            with self._lock:
                row = self._con.execute(
                    "SELECT payload FROM raw WHERE raw_id = ?", (key,)
                ).fetchone()
                if row is None:
                    self._con.execute(
                        "INSERT INTO raw (raw_id, event_id, received_at, "
                        "dataset_id, runtime, native_id, payload) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        params,
                    )
                    self._con.commit()
                    return ("accepted", None)
                if row[0] == params[-1]:
                    return ("duplicate", None)
                return ("rejected", "id-conflict")
        return self._retry_on_busy(op)

    def get_raw(self, event_id: str) -> dict | None:
        """Fetch a raw row by its paired canonical event_id."""
        rows = self._read(
            "SELECT raw_id, received_at, dataset_id, runtime, native_id, payload "
            "FROM raw WHERE event_id = ?", (event_id,))
        return self._raw_row(rows[0]) if rows else None

    def iter_raw(self, dataset_id: str | None = None, *,
                 chunk: int | None = None) -> Iterator[dict]:
        """Replay order: raw_id (dataset first, then UUIDv7 event_id) —
        deterministic, never insertion order; callers may safely call back
        into the store while iterating.

        v0.0.4 T2 (design §2): the scan is KEYSET-PAGED — every page is one
        short ``_read`` hold (SELECT ... WHERE raw_id > cursor ORDER BY
        raw_id LIMIT chunk), then the lock is released and the page is
        processed out of the critical section. The page key is the replay
        order key itself (raw_id, the TEXT PRIMARY KEY — its auto-index
        serves the range+order walk), not the rowid: rowid order is
        insertion order, which this store promises never to expose
        (module docstring; tests/test_backend_import.py blood-lineage).
        Bounded lock hold is therefore the same guarantee at a strictly
        better tail than the old one-breath whole-corpus snapshot, with
        zero change to row content, ordering, dedup or manifest semantics.
        Visibility honesty: rows COMMITTED while the walk is in flight may
        appear (append-only keys march forward) where the old single
        snapshot would have frozen them out — for an append-only store with
        idempotent imports, the paged walk is the more current read, never
        a stale or torn one; every row committed before the walk STARTED is
        always present (raw_ids are UUIDv7-ordered, monotone in time).
        Memory is also bounded now: one page is materialized at a time."""
        if chunk is None:
            chunk = RAW_ITER_CHUNK
        if chunk < 1:
            raise ValueError(f"chunk must be >= 1, got {chunk}")
        if dataset_id is None:
            sql = ("SELECT raw_id, received_at, dataset_id, runtime, "
                   "native_id, payload FROM raw "
                   "WHERE raw_id > ? ORDER BY raw_id LIMIT ?")
            prefix: tuple = ()
        else:
            sql = ("SELECT raw_id, received_at, dataset_id, runtime, "
                   "native_id, payload FROM raw "
                   "WHERE dataset_id = ? AND raw_id > ? ORDER BY raw_id LIMIT ?")
            prefix = (dataset_id,)

        def paged():
            after = ""  # every raw_id sorts above the empty-string floor
            while True:
                rows = self._read(sql, (*prefix, after, chunk))
                if not rows:
                    return
                after = rows[-1][0]
                yield from (self._raw_row(row) for row in rows)
        return paged()

    @staticmethod
    def _raw_row(row) -> dict:
        return {
            "raw_id": row[0],
            "received_at": row[1],
            "dataset_id": row[2],
            "runtime": row[3],
            "native_id": row[4],
            "payload": json.loads(row[5]),
        }

    # ------------------------------------------------------- canonical store

    def put_canonical(self, ev: dict) -> tuple[str, str | None]:
        """Idempotent append of a CanonicalEvent dict (same semantics as
        write_raw; run_id/seq/occurred_at/kind are derived query columns
        that mirror the stored event JSON — the JSON is the fact).

        Collision path, documented per the Task 2 review: the UNIQUE index
        canonical_run_seq (run_id, seq) can refuse an insert even when the
        event_id is fresh — a NEW event claiming a slot another event
        already occupies (e.g. the same home imported under a second
        dataset_id, whose events replay to identical (run_id, seq) keys).
        The raw sqlite3.IntegrityError is caught here, rolled back, and
        reported honestly as ("rejected", "seq-conflict"); the already
        stored row is never touched. The event_id idempotency branch
        (duplicate / id-conflict) is evaluated FIRST, so a re-put of an
        existing event still answers duplicate regardless of its slot."""
        key = ev["event_id"]
        params = (
            key,
            ev["trace"]["run_id"],
            ev["seq"],
            ev["occurred_at"],
            ev["kind"],
            _canonical_json(ev),
        )
        def op():
            with self._lock:
                row = self._con.execute(
                    "SELECT event FROM canonical WHERE event_id = ?", (key,)
                ).fetchone()
                if row is None:
                    try:
                        self._con.execute(
                            "INSERT INTO canonical (event_id, run_id, seq, "
                            "occurred_at, kind, event) VALUES (?, ?, ?, ?, ?, ?)",
                            params,
                        )
                    except sqlite3.IntegrityError:
                        # UNIQUE(run_id, seq) slot taken — honest refusal,
                        # zero mutation of the stored row (see docstring).
                        self._con.rollback()
                        return ("rejected", "seq-conflict")
                    self._con.commit()
                    return ("accepted", None)
                if row[0] == _canonical_json(ev):
                    return ("duplicate", None)
                return ("rejected", "id-conflict")
        return self._retry_on_busy(op)

    def get_canonical(self, event_id: str) -> dict | None:
        rows = self._read(
            "SELECT event FROM canonical WHERE event_id = ?", (event_id,))
        return json.loads(rows[0][0]) if rows else None

    def canonical_by_run(self, run_id: str, after_seq: int | None = None,
                         limit: int = 500) -> list[dict]:
        """Events of one run, ascending by seq; after_seq is a resume cursor
        (seq > after_seq), matching the SSE replay contract."""
        if after_seq is None:
            rows = self._read(
                "SELECT event FROM canonical WHERE run_id = ?"
                " ORDER BY seq ASC LIMIT ?", (run_id, limit)
            )
        else:
            rows = self._read(
                "SELECT event FROM canonical WHERE run_id = ? AND seq > ?"
                " ORDER BY seq ASC LIMIT ?", (run_id, after_seq, limit)
            )
        return [json.loads(r[0]) for r in rows]

    def run_ids(self) -> list[str]:
        """Distinct runs, ordered by when each run's earliest canonical event
        happened (MIN(occurred_at)), run_id as tiebreak — deterministic."""
        rows = self._read(
            "SELECT run_id FROM canonical GROUP BY run_id"
            " ORDER BY MIN(occurred_at) ASC, run_id ASC")
        return [r[0] for r in rows]

    def run_first_ts(self) -> dict[str, str]:
        """run_id -> MIN(occurred_at) over that run's canonical events.
        Read-only SQL face of the run_ids() ordering key: the stable ordering
        key (first_occurred_at, run_id) is the keyset cursor basis (query.py
        list_runs_page, v0.0.3.1 audit A)."""
        rows = self._read(
            "SELECT run_id, MIN(occurred_at) FROM canonical GROUP BY run_id")
        return {row[0]: row[1] for row in rows}

    # --------------------------------------------- profile binding (T2)

    def record_profile_binding(self, run_id: str, profile_id: str) -> None:
        """First-wins: a run binds at most one Profile (binding law).

        INSERT OR IGNORE is the whole mechanism: a second, DIFFERENT
        binding for the same run is accepted silently and never applied —
        the first arrival stays. Re-runnable by construction, so the
        busy-retry premise holds. The store keeps its red line: this is
        an append-shaped write; no in-place rewrite path exists."""
        def op():
            with self._lock:
                self._con.execute(
                    "INSERT OR IGNORE INTO run_profile_bind (run_id,"
                    " profile_id) VALUES (?, ?)",
                    (run_id, profile_id),
                )
                self._con.commit()
        self._retry_on_busy(op)

    def bound_run_ids(self) -> list[str]:
        """Runs that carry a binding, in the SAME order as run_ids():
        MIN(occurred_at) of the run's canonical events, run_id tiebreak.
        The join with canonical supplies that ordering key — a binding
        row carries no timestamp of its own."""
        rows = self._read(
            "SELECT c.run_id FROM canonical c"
            " JOIN run_profile_bind b ON b.run_id = c.run_id"
            " GROUP BY c.run_id"
            " ORDER BY MIN(c.occurred_at) ASC, c.run_id ASC")
        return [r[0] for r in rows]

    def profile_bound_for(self, run_id: str) -> str | None:
        """The Profile id this run bound, or None — absence means the
        source never said (iron law); no value is ever fabricated."""
        rows = self._read(
            "SELECT profile_id FROM run_profile_bind WHERE run_id = ?",
            (run_id,))
        return rows[0][0] if rows else None

    def record_worker_binding(self, worker_id: str, profile_id: str) -> None:
        """First-wins at the worker face: a worker binds at most one inner
        Profile. INSERT OR IGNORE — a second, DIFFERENT binding is accepted
        silently and never applied; the first arrival stays. Append-shaped
        write; the store's no-UPDATE/no-DELETE red line holds."""
        def op():
            with self._lock:
                self._con.execute(
                    "INSERT OR IGNORE INTO worker_profile_bind (worker_id,"
                    " profile_id) VALUES (?, ?)",
                    (worker_id, profile_id),
                )
                self._con.commit()
        self._retry_on_busy(op)

    def inner_profile_for(self, worker_id: str) -> str | None:
        """The inner Profile id this worker bound, or None — absence means
        the source never said (iron law); no value is ever fabricated."""
        rows = self._read(
            "SELECT profile_id FROM worker_profile_bind WHERE worker_id = ?",
            (worker_id,))
        return rows[0][0] if rows else None

    # --------------------------------------------------- interpretation store

    def put_interpretation(self, rec: dict) -> None:
        """Append one §Record row. supersedes comes from the caller; this
        store never links or rewrites — the chain is data, not mechanism.

        Identical re-append is a no-op (recalculation replay); a different
        record under an existing interpretation_id raises ValueError —
        revision is a NEW record, never a mutation.
        """
        params = (
            rec["interpretation_id"],
            rec["run_id"],
            rec["methodology"],
            None if rec["dev_activity"] is None else int(rec["dev_activity"]),
            _canonical_json(rec["evidence"]),
            rec["supersedes"],
            rec["produced_by"],
            rec["created_at"],
            # v0.0.6 T2: additive column; a caller that predates recognition
            # (any storage-level writer) stores NULL, reads back None.
            rec.get("recognition"),
        )
        cols = ("interpretation_id", "run_id", "methodology", "dev_activity",
                "evidence", "supersedes", "produced_by", "created_at",
                "recognition")
        def op():
            with self._lock:
                row = self._con.execute(
                    "SELECT %s FROM interpretation WHERE interpretation_id = ?"
                    % ", ".join(cols), (params[0],)
                ).fetchone()
                if row is None:
                    self._con.execute(
                        "INSERT INTO interpretation (%s) VALUES (%s)"
                        % (", ".join(cols), ", ".join("?" * len(cols))),
                        params,
                    )
                    self._con.commit()
                    return
                if tuple(row) == params:
                    return  # identical replay: duplicate, zero rewrite
                raise ValueError("id-conflict")
        self._retry_on_busy(op)

    def _interp_row(self, row) -> dict:
        dev = row[3]
        return {
            "interpretation_id": row[0],
            "run_id": row[1],
            "methodology": row[2],
            "dev_activity": None if dev is None else bool(dev),
            "evidence": json.loads(row[4]),
            "supersedes": row[5],
            "produced_by": row[6],
            "created_at": row[7],
            "recognition": row[8],   # NULL == pre-v0.0.6 row (§5.4 backfill)
        }

    _INTERP_COLS = ("interpretation_id, run_id, methodology, dev_activity,"
                    " evidence, supersedes, produced_by, created_at,"
                    " recognition")

    def latest_interpretation(self, run_id: str) -> dict | None:
        """The chain's end for this run — exactly one row: max created_at,
        interpretation_id (UUIDv7, monotonic) as deterministic tiebreak."""
        rows = self._read(
            "SELECT %s FROM interpretation WHERE run_id = ?"
            " ORDER BY created_at DESC, interpretation_id DESC LIMIT 1"
            % self._INTERP_COLS, (run_id,))
        return self._interp_row(rows[0]) if rows else None

    def interpretation_history(self, run_id: str) -> list[dict]:
        """Every version, ascending by created_at (openapi
        InterpretationResponse.history)."""
        rows = self._read(
            "SELECT %s FROM interpretation WHERE run_id = ?"
            " ORDER BY created_at ASC, interpretation_id ASC"
            % self._INTERP_COLS, (run_id,))
        return [self._interp_row(r) for r in rows]

    # ------------------------------------------------------- activity index

    def put_activity(self, event_id: str, category: str, activity: str,
                     mapping_version: str) -> None:
        """One activity_index row per canonical event (taxonomy §Index).
        Same-id same-content is a no-op; different content is refused —
        a re-mapping rebuilds via a fresh replay, never in place."""
        params = (event_id, category, activity, mapping_version)

        def op():
            with self._lock:
                row = self._con.execute(
                    "SELECT category, activity, mapping_version FROM"
                    " activity_index WHERE event_id = ?", (event_id,)
                ).fetchone()
                if row is None:
                    self._con.execute(
                        "INSERT INTO activity_index (event_id, category,"
                        " activity, mapping_version) VALUES (?, ?, ?, ?)",
                        params,
                    )
                    self._con.commit()
                    return
                if tuple(row) == params[1:]:
                    return
                raise ValueError("id-conflict")
        self._retry_on_busy(op)

    def activities_for_run(self, run_id: str) -> list[dict]:
        """Index rows of one run's events, in canonical seq order."""
        rows = self._read(
            "SELECT a.event_id, a.category, a.activity, a.mapping_version"
            " FROM activity_index a JOIN canonical c ON c.event_id = a.event_id"
            " WHERE c.run_id = ? ORDER BY c.seq ASC", (run_id,)
        )
        return [
            {"event_id": r[0], "category": r[1], "activity": r[2],
             "mapping_version": r[3]}
            for r in rows
        ]

    # ------------------------------------------------------- import manifest

    def manifest_put(self, dataset_id: str, native_key: str,
                     event_id: str) -> None:
        """Append one (dataset_id, native_key) -> event_id entry (ruling R1).
        Append-only: an identical re-put is a no-op; a fresh id for an
        existing key extends the ordered list (fan-out rows own several ids).
        Append-only by construction — the manifest never mutates or drops a
        row; it is the id ledger and nothing else."""
        def op():
            with self._lock:
                row = self._con.execute(
                    "SELECT 1 FROM import_manifest WHERE dataset_id = ?"
                    " AND native_key = ? AND event_id = ?",
                    (dataset_id, native_key, event_id),
                ).fetchone()
                if row is None:
                    self._con.execute(
                        "INSERT INTO import_manifest (dataset_id, native_key,"
                        " event_id) VALUES (?, ?, ?)",
                        (dataset_id, native_key, event_id),
                    )
                    self._con.commit()
        self._retry_on_busy(op)

    def manifest_get(self, dataset_id: str, native_key: str) -> list[str]:
        """Recorded ids in insertion (rowid) order — the order the importer
        assigned them to the row's canonicalize() outputs, which is itself
        deterministic given the same source rows (R1/R4 replay contract)."""
        rows = self._read(
            "SELECT event_id FROM import_manifest WHERE dataset_id = ?"
            " AND native_key = ? ORDER BY rowid ASC",
            (dataset_id, native_key),
        )
        return [r[0] for r in rows]

    # -------------------------------------------------------------- plumbing

    def close(self) -> None:
        with self._lock:
            self._con.close()


# --------------------------------------------------- read-only module helpers


def stored_event_seqs(store: Store, run_id: str) -> dict[str, int]:
    """v0.0.7 T1 (replay tail-append, design §Goal-2): {event_id: seq} for
    one run's STORED canonical rows — a READ-ONLY query, zero DDL, zero
    mutation. importer._assign_seq consults it so a re-import under a grown
    normalizer never renumbers what is already stored (first arrival is
    the fact; new facts land after max(stored)). The seq column is the
    stored event JSON's mirror (storage-policy §3 — the JSON is the fact).
    """
    return {row[0]: row[1] for row in store._read(
        "SELECT event_id, seq FROM canonical WHERE run_id = ?", (run_id,))}
