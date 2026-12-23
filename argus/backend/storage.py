"""SQLite persistence for the v0.0.3 standalone backend (blade 2).

Append-friendly event stores in one WAL database (design spec §Architecture):

    raw            RawEvent Store — permanent, append-only (storage-policy §1, §4)
    canonical      Canonical Store — derived, rebuildable from raw (§3)

Task 9 (storage hygiene) DROPPED the three DEAD faces activity_index /
interpretation / import_manifest — their R-J write hooks + the historical
importer were CUT, no live caller wrote them, and they sat at 0 rows. New
DBs no longer create them; the fact-stream tables (raw/canonical) stay
untouched (append-only / no-DELETE iron law). The two first-wins binding
stores (run_profile_bind / worker_profile_bind, T2) are append-shaped
INSERT OR IGNORE writes and are unaffected.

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
same id, same content — content = payload). received_at is an ingestion-side stamp,
not event content, so it is excluded from the duplicate/id-conflict
comparison (Task 3 review fix, controller ruling): a re-submit of an
identical payload under a different received_at is a duplicate, and the
stored row keeps its FIRST-arrival received_at verbatim (first-arrival-is-fact).
dataset_id is already carried in the raw_id key itself; runtime/native_id
ride along as honest first-arrival metadata, never rewritten.

This store never issues a mutate or a row-removal statement (append-only
by construction — grep-verified by tests: the no-UPDATE/no-DELETE pin).

Reads are replay-friendly: iter_raw is fully deterministic (raw_id order)
and v0.0.4 T2-paged — a keyset walk of raw_id pages, each page one short
lock hold, so no read can strand another store user behind a whole-corpus
snapshot; canonical_by_run orders by seq, run_ids orders by
MIN(occurred_at) with a run_id tiebreak.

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
    """
    CREATE TABLE IF NOT EXISTS artifact_decl (
        event_id TEXT NOT NULL,
        run_id   TEXT NOT NULL,
        path     TEXT NOT NULL,
        PRIMARY KEY (event_id, path)
    )
    """,
    "CREATE INDEX IF NOT EXISTS artifact_decl_run "
    "ON artifact_decl (run_id)",
    # v0.0.19 Task 4 side tables (the capture-observation facts). The
    # `exists` column name is a SQLite keyword, so the DDL and every
    # statement quote it as "exists" — the column NAME stays `exists`
    # per the brief schema; only the identifier quoting is forced.
    """
    CREATE TABLE IF NOT EXISTS artifact_obs (
        event_id    TEXT NOT NULL,
        run_id      TEXT NOT NULL,
        path        TEXT NOT NULL,
        pre_existed INTEGER NOT NULL,
        "exists"    INTEGER NOT NULL,
        is_text     INTEGER NOT NULL,
        truncated   INTEGER NOT NULL,
        PRIMARY KEY (event_id, path)
    )
    """,
    "CREATE INDEX IF NOT EXISTS artifact_obs_run "
    "ON artifact_obs (run_id)",
    """
    CREATE TABLE IF NOT EXISTS artifact_content (
        event_id TEXT NOT NULL,
        path     TEXT NOT NULL,
        side     TEXT NOT NULL,
        content  TEXT NOT NULL,
        PRIMARY KEY (event_id, path, side)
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

    # ------------------------------------------- artifact decl (obs face)

    def add_artifact_decl(self, event_id: str, run_id: str,
                          path: str) -> None:
        """Observation layer (Task 2): record ONE artifact declaration —
        the source's CLAIM, extracted from full hook args (Task 6) or from
        a transcript backfill (Task 7).

        INSERT OR IGNORE is the whole mechanism: PRIMARY KEY
        (event_id, path) makes a re-run land ZERO duplicate rows
        (Review Focus 5 — idempotent backfill). Re-runnable by
        construction, so the busy-retry premise holds. Append-shaped
        write; the store's no-UPDATE/no-DELETE red line holds."""
        def op():
            with self._lock:
                self._con.execute(
                    "INSERT OR IGNORE INTO artifact_decl "
                    "(event_id, run_id, path) VALUES (?, ?, ?)",
                    (event_id, run_id, path),
                )
                self._con.commit()
        self._retry_on_busy(op)

    def artifact_decls_for_run(self, run_id: str) -> list[dict]:
        """One run's artifact declarations as rows {event_id, run_id,
        path} — scoped exactly to run_id (rows of other runs never
        leak). Absence law: a run that declared nothing reads [] — the
        honest absence, never a fabricated row, never an error."""
        rows = self._read(
            "SELECT event_id, run_id, path FROM artifact_decl "
            "WHERE run_id = ?", (run_id,))
        return [{"event_id": r[0], "run_id": r[1], "path": r[2]}
                for r in rows]

    # --------------------------- artifact obs + content (v0.0.19 T4)

    def add_artifact_obs(self, obs: dict) -> None:
        """Record ONE capture observation (v0.0.19 Task 4): the disk-read
        fact row the Task 1/2 capture model emitted, in the wire-door
        (Task 3) shape {event_id, run_id, path, pre_existed, exists,
        is_text, truncated}.

        INSERT OR IGNORE is the whole mechanism: PRIMARY KEY
        (event_id, path) makes a re-run land ZERO duplicate rows and the
        FIRST arrival stays even when the re-add carries different
        values (append-only law — no rewrite path exists). Re-runnable
        by construction, so the busy-retry premise holds. Same shape as
        add_artifact_decl; the store's no-UPDATE/no-DELETE red line
        holds."""
        def op():
            with self._lock:
                self._con.execute(
                    "INSERT OR IGNORE INTO artifact_obs "
                    "(event_id, run_id, path, pre_existed, \"exists\", "
                    "is_text, truncated) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (obs["event_id"], obs["run_id"], obs["path"],
                     obs["pre_existed"], obs["exists"], obs["is_text"],
                     obs["truncated"]),
                )
                self._con.commit()
        self._retry_on_busy(op)

    def artifact_obs_for_run(self, run_id: str) -> list[dict]:
        """One run's capture observations as rows {event_id, run_id,
        path, pre_existed, exists, is_text, truncated} — scoped exactly
        to run_id (rows of other runs never leak). The four flag columns
        are INTEGER NOT NULL and read back as 0/1 ints — the honest
        stored form. Absence law: a run that observed nothing reads [] —
        the honest absence, never a fabricated row, never an error."""
        rows = self._read(
            "SELECT event_id, run_id, path, pre_existed, \"exists\", "
            "is_text, truncated FROM artifact_obs WHERE run_id = ?",
            (run_id,))
        return [{"event_id": r[0], "run_id": r[1], "path": r[2],
                 "pre_existed": r[3], "exists": r[4], "is_text": r[5],
                 "truncated": r[6]} for r in rows]

    def add_artifact_content(self, event_id: str, path: str, side: str,
                             content: str) -> None:
        """Record ONE captured text side (v0.0.19 Task 4): ``side`` is
        ``original`` (pre-state) or ``final`` (post-state) — the content
        the capture model stored (never a placeholder; absent content
        simply gets no row).

        INSERT OR IGNORE, PRIMARY KEY (event_id, path, side): a re-add
        lands ZERO duplicate rows and the FIRST content stays. Same
        shape as add_artifact_decl; the append-only red line holds."""
        def op():
            with self._lock:
                self._con.execute(
                    "INSERT OR IGNORE INTO artifact_content "
                    "(event_id, path, side, content) "
                    "VALUES (?, ?, ?, ?)",
                    (event_id, path, side, content),
                )
                self._con.commit()
        self._retry_on_busy(op)

    def artifact_content_for(self, event_id: str, path: str) -> dict[str, str]:
        """The captured sides of ONE (event_id, path) as {side: content}
        (side in original|final) — scoped exactly to the pair (content
        of other events or paths never leaks). Absence law: a pair with
        no captured content reads {} — the honest absence, never a
        fabricated side, never an error."""
        rows = self._read(
            "SELECT side, content FROM artifact_content "
            "WHERE event_id = ? AND path = ?", (event_id, path))
        return {r[0]: r[1] for r in rows}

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
