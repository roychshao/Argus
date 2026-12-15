"""Tests for the artifact_decl internal storage table (observation layer).

Task 2 of the observation-face blade — DDL runs at connect with
IF NOT EXISTS (no migration framework by ruling; existing DBs pick the
table up on restart), and the two Store helpers are the signed
interface:

- ``Store.add_artifact_decl(event_id, run_id, path)`` — INSERT OR IGNORE,
  idempotent (Review Focus 5: backfill re-run lands zero duplicates);
- ``Store.artifact_decls_for_run(run_id)`` — rows ``{event_id, run_id,
  path}``, scoped to exactly one run (rows of other runs never leak).

Covered here (Step 1 pins):
- table exists on connect: fresh DB AND pre-existing DB (created without
  the table, then reopened — restart picks it up);
- add+read roundtrip;
- double-add same (event_id, path) -> one row (idempotency);
- run scoping: rows written for other runs never leak.
"""
import sqlite3

import pytest

from argus.backend.storage import Store


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


# ----------------------------------------------------- table exists at connect

def test_artifact_decl_table_exists_on_fresh_connect(tmp_path):
    s = Store(tmp_path / "argus.db")
    try:
        rows = s._read(
            "SELECT name FROM sqlite_master"
            " WHERE type = 'table' AND name = 'artifact_decl'")
        assert rows == [("artifact_decl",)]
    finally:
        s.close()


def test_artifact_decl_table_exists_on_pre_existing_db(tmp_path):
    # ruling: no migration framework — an existing DB (created by an older
    # binary without this table) picks the table up on restart, because the
    # DDL runs at connect with IF NOT EXISTS.
    path = tmp_path / "argus.db"
    legacy = sqlite3.connect(str(path))
    legacy.execute(
        "CREATE TABLE raw (raw_id TEXT PRIMARY KEY)")  # older-shape stub
    legacy.commit()
    legacy.close()

    s = Store(path)
    try:
        rows = s._read(
            "SELECT name FROM sqlite_master"
            " WHERE type = 'table' AND name = 'artifact_decl'")
        assert rows == [("artifact_decl",)]
    finally:
        s.close()


# --------------------------------------------------------- add+read roundtrip

def test_add_artifact_decl_roundtrip(store):
    store.add_artifact_decl(
        "0190a1b2-c3d4-7000-8000-000000000001", "run-a", "docs/plan.md")
    assert store.artifact_decls_for_run("run-a") == [
        {"event_id": "0190a1b2-c3d4-7000-8000-000000000001",
         "run_id": "run-a", "path": "docs/plan.md"},
    ]
    # absence law: a run that declared nothing reads [] — never a fabricated
    # row, never an error
    assert store.artifact_decls_for_run("run-never-declared") == []


# ------------------------------------------------------------ idempotency pin

def test_add_artifact_decl_same_event_id_path_is_one_row(store):
    # Review Focus 5: the backfill re-run is idempotent — the same
    # (event_id, path) declared twice lands ONE row (INSERT OR IGNORE).
    store.add_artifact_decl("ev-1", "run-a", "docs/plan.md")
    store.add_artifact_decl("ev-1", "run-a", "docs/plan.md")
    assert store.artifact_decls_for_run("run-a") == [
        {"event_id": "ev-1", "run_id": "run-a", "path": "docs/plan.md"},
    ]
    count = store._read(
        "SELECT COUNT(*) FROM artifact_decl"
        " WHERE event_id = 'ev-1' AND path = 'docs/plan.md'")
    assert count == [(1,)]


def test_add_artifact_decl_same_event_id_different_path_keeps_both(store):
    # the PRIMARY KEY is (event_id, path) — one event may declare DIFFERENT
    # paths, each a row; only the (event_id, path) pair dedups.
    store.add_artifact_decl("ev-1", "run-a", "docs/plan.md")
    store.add_artifact_decl("ev-1", "run-a", "docs/other.md")
    assert sorted(
        row["path"] for row in store.artifact_decls_for_run("run-a")
    ) == ["docs/other.md", "docs/plan.md"]


# ---------------------------------------------------------------- run scoping

def test_artifact_decls_for_run_never_leaks_other_runs(store):
    store.add_artifact_decl("ev-a1", "run-a", "docs/a.md")
    store.add_artifact_decl("ev-b1", "run-b", "docs/b.md")
    store.add_artifact_decl("ev-b2", "run-b", "docs/c.md")
    assert store.artifact_decls_for_run("run-a") == [
        {"event_id": "ev-a1", "run_id": "run-a", "path": "docs/a.md"},
    ]
    assert sorted(
        row["event_id"] for row in store.artifact_decls_for_run("run-b")
    ) == ["ev-b1", "ev-b2"]
