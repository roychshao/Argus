"""Tests for the v0.0.19 Task 4 storage side tables (artifact_obs +
artifact_content) — the persistence face of the Task 1/2 capture model.

The two side tables mirror the artifact_decl pattern (brief Task 4):

- ``artifact_obs``     — one row per (event_id, path) observation:
  pre_existed / exists / is_text / truncated (INTEGER 0/1), PK
  (event_id, path) + index artifact_obs_run (run_id);
- ``artifact_content`` — captured text per (event_id, path, side),
  side in {original, final}, PK (event_id, path, side).

Store interface (the signed faces Task 3's wire-door writes through and
Task 5's face derivation reads):

- ``Store.add_artifact_obs(obs: dict)`` — INSERT OR IGNORE, same shape
  as add_artifact_decl (lock + commit inside op(), _retry_on_busy);
- ``Store.add_artifact_content(event_id, path, side, content)``;
- ``Store.artifact_obs_for_run(run_id)`` — list[dict], honest []
  absence;
- ``Store.artifact_content_for(event_id, path)`` — {side: content},
  honest {} absence.

Covered here (brief Step 1 pins):
- tables auto-create on a FRESH db AND on an EXISTING db built at the
  93a78b4 baseline schema (no migration framework by ruling — DDL runs
  at connect; old rows stay verbatim);
- add+read roundtrips on both tables;
- re-add same PK -> zero duplicate rows, first arrival stays (obs AND
  content — INSERT OR IGNORE, append-only law);
- run scoping / (event_id, path) scoping: rows of other runs (events)
  never leak;
- the no-UPDATE/no-DELETE grep pin rides here too (the repo-wide pin
  lives in tests/test_backend_storage.py).
"""
import sqlite3

import pytest

from argus.backend.storage import Store


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def _table_names(s):
    return {r[0] for r in s._read(
        "SELECT name FROM sqlite_master WHERE type = 'table'")}


def _index_names(s):
    return {r[0] for r in s._read(
        "SELECT name FROM sqlite_master WHERE type = 'index'")}


#: The baseline _DDL tuple VERBATIM from 93a78b4 (obtained with
#: ``git show 93a78b4:argus/backend/storage.py``) — the schema an
#: EXISTING db file carries before this blade. Used to build a legacy
#: file that the new Store must extend in place on reopen (the DDL-at-
#: connect design; no migration framework).
_OLD_DDL_93A78B4 = (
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
)


def _build_legacy_db(path):
    """A db file at the 93a78b4 baseline schema, one row per old table."""
    con = sqlite3.connect(str(path))
    try:
        for stmt in _OLD_DDL_93A78B4:
            con.execute(stmt)
        con.execute(
            "INSERT INTO raw (raw_id, event_id, received_at, dataset_id, "
            "runtime, native_id, payload) VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("raw://live/ev-legacy", "ev-legacy", "2026-12-01T00:00:00Z",
             "live", "hermes", "n1", "{}"))
        con.execute(
            "INSERT INTO canonical (event_id, run_id, seq, occurred_at, "
            "kind, event) VALUES (?, ?, ?, ?, ?, ?)",
            ("ev-legacy", "run-legacy", 1, "2026-12-01T00:00:00Z",
             "message", "{}"))
        con.execute(
            "INSERT INTO run_profile_bind (run_id, profile_id) "
            "VALUES (?, ?)", ("run-legacy", "profile-legacy"))
        con.execute(
            "INSERT INTO worker_profile_bind (worker_id, profile_id) "
            "VALUES (?, ?)", ("w-legacy", "profile-legacy"))
        con.execute(
            "INSERT INTO artifact_decl (event_id, run_id, path) "
            "VALUES (?, ?, ?)",
            ("ev-legacy", "run-legacy", "docs/a.md"))
        con.commit()
    finally:
        con.close()


def _obs(event_id="ev-1", run_id="run-a", path="docs/a.md",
         pre_existed=False, exists=True, is_text=True, truncated=False):
    """One observation dict in the capture-model shape (Task 1/2),
    extended with run_id (the wire-door Task 3 supplies at write time)."""
    return {
        "event_id": event_id,
        "run_id": run_id,
        "path": path,
        "pre_existed": pre_existed,
        "exists": exists,
        "is_text": is_text,
        "truncated": truncated,
    }


# ------------------------------------------------- tables exist at connect

def test_new_tables_created_on_fresh_db(tmp_path):
    s = Store(tmp_path / "argus.db")
    try:
        names = _table_names(s)
        assert "artifact_obs" in names
        assert "artifact_content" in names
        assert "artifact_obs_run" in _index_names(s)
    finally:
        s.close()


def test_new_tables_created_on_existing_db(tmp_path):
    # ruling: no migration framework — an existing DB built at the
    # 93a78b4 baseline schema (old _DDL only, via raw sqlite3) picks up
    # BOTH new tables on reopen, because the DDL runs at connect with
    # IF NOT EXISTS; the old rows stay verbatim (first arrival is the
    # fact — a reopen never rewrites or removes anything).
    path = tmp_path / "argus.db"
    _build_legacy_db(path)

    s = Store(path)
    try:
        names = _table_names(s)
        assert "artifact_obs" in names
        assert "artifact_content" in names
        assert "artifact_obs_run" in _index_names(s)
        # old rows intact, through the real read faces
        assert s._read("SELECT raw_id, event_id FROM raw") == [
            ("raw://live/ev-legacy", "ev-legacy")]
        assert s._read(
            "SELECT event_id, run_id, seq FROM canonical") == [
            ("ev-legacy", "run-legacy", 1)]
        assert s.profile_bound_for("run-legacy") == "profile-legacy"
        assert s.inner_profile_for("w-legacy") == "profile-legacy"
        assert s.artifact_decls_for_run("run-legacy") == [
            {"event_id": "ev-legacy", "run_id": "run-legacy",
             "path": "docs/a.md"}]
    finally:
        s.close()


# ------------------------------------------------------ obs write/read face

def test_add_artifact_obs_roundtrip(store):
    store.add_artifact_obs(_obs(pre_existed=True, exists=True,
                                truncated=False))
    # INTEGER NOT NULL columns read back as 0/1 ints (the honest stored
    # form; Python bools adapt to INTEGER on write)
    assert store.artifact_obs_for_run("run-a") == [
        {"event_id": "ev-1", "run_id": "run-a", "path": "docs/a.md",
         "pre_existed": 1, "exists": 1, "is_text": 1, "truncated": 0},
    ]


def test_artifact_obs_for_run_honest_absence(store):
    # absence law: a run that observed nothing reads [] — never a
    # fabricated row, never an error
    assert store.artifact_obs_for_run("run-never-observed") == []


def test_artifact_obs_for_run_never_leaks_other_runs(store):
    store.add_artifact_obs(_obs(event_id="ev-a1", run_id="run-a",
                                path="docs/a.md"))
    store.add_artifact_obs(_obs(event_id="ev-b1", run_id="run-b",
                                path="docs/b.md"))
    store.add_artifact_obs(_obs(event_id="ev-b2", run_id="run-b",
                                path="docs/c.md"))
    assert store.artifact_obs_for_run("run-a") == [
        {"event_id": "ev-a1", "run_id": "run-a", "path": "docs/a.md",
         "pre_existed": 0, "exists": 1, "is_text": 1, "truncated": 0},
    ]
    assert sorted(
        row["event_id"] for row in store.artifact_obs_for_run("run-b")
    ) == ["ev-b1", "ev-b2"]


def test_obs_idempotent(store):
    # PK (event_id, path): a re-add lands ZERO duplicate rows, and the
    # FIRST arrival stays even when the re-add carries different values
    # (INSERT OR IGNORE — append-only law; no rewrite path exists).
    store.add_artifact_obs(_obs(event_id="ev-1", path="docs/a.md",
                                exists=True, truncated=False))
    store.add_artifact_obs(_obs(event_id="ev-1", path="docs/a.md",
                                exists=False, truncated=True))
    rows = store.artifact_obs_for_run("run-a")
    assert len(rows) == 1
    assert rows[0]["exists"] == 1
    assert rows[0]["truncated"] == 0
    count = store._read(
        "SELECT COUNT(*) FROM artifact_obs "
        "WHERE event_id = 'ev-1' AND path = 'docs/a.md'")
    assert count == [(1,)]


# --------------------------------------------------- content write/read face

def test_content_roundtrip(store):
    store.add_artifact_content("ev-1", "docs/a.md", "original",
                               "before text")
    store.add_artifact_content("ev-1", "docs/a.md", "final",
                               "after text")
    assert store.artifact_content_for("ev-1", "docs/a.md") == {
        "original": "before text",
        "final": "after text",
    }
    # absence law: an (event_id, path) with no captured content reads {}
    # — never a fabricated side, never an error
    assert store.artifact_content_for("ev-never-captured", "docs/a.md") == {}
    assert store.artifact_content_for("ev-1", "docs/never.md") == {}


def test_content_scoped_per_event_and_path(store):
    # content is keyed (event_id, path, side) — another event's (or
    # another path's) content never leaks into this face
    store.add_artifact_content("ev-1", "docs/a.md", "final", "mine")
    store.add_artifact_content("ev-2", "docs/a.md", "final", "theirs")
    store.add_artifact_content("ev-1", "docs/b.md", "final", "elsewhere")
    assert store.artifact_content_for("ev-1", "docs/a.md") == {
        "final": "mine"}


def test_content_idempotent_first_arrival_stays(store):
    # PK (event_id, path, side): a re-add lands ZERO duplicate rows and
    # the FIRST content stays (INSERT OR IGNORE; append-only law).
    store.add_artifact_content("ev-1", "docs/a.md", "final", "first")
    store.add_artifact_content("ev-1", "docs/a.md", "final", "second")
    assert store.artifact_content_for("ev-1", "docs/a.md") == {
        "final": "first"}
    count = store._read(
        "SELECT COUNT(*) FROM artifact_content "
        "WHERE event_id = 'ev-1' AND path = 'docs/a.md' "
        "AND side = 'final'")
    assert count == [(1,)]


# ------------------------------------------------------------------- pin

def test_no_update_no_delete_pin(store):
    # the store's red line, re-pinned at the new faces: the module
    # source must still contain no "UPDATE " / "DELETE FROM" — every
    # write is INSERT-shaped (INSERT OR IGNORE); the repo-wide pin lives
    # in tests/test_backend_storage.py::test_store_module_has_no_
    # update_or_delete.
    import inspect
    from argus.backend import storage
    text = inspect.getsource(storage).upper()
    assert "UPDATE " not in text
    assert "DELETE FROM" not in text