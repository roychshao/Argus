"""Tests for scripts/backfill_artifact_decls.py — one-time transcript backfill.

Task 7 of the observation-face blade: retroactive lighting. The hermes-home
transcript (``<home>/state.db`` ``messages.tool_calls`` — FULL args) is the
repair source; each item is matched to a canonical tool_call event
(``metadata.tool_call_id == item["id"]``; fallback (run, tool name, order)
when the mirror key is absent), extraction rides the Task 3 vocabulary
(``artifact_candidates`` — write-family ONLY, never extract, never guess), and rows land via
Task 2's ``add_artifact_decl`` (INSERT OR IGNORE — direct storage write,
the internal repair arm, NOT the /ingest door; demo-seed precedent).

Step-1 pins (signed in the task brief):
1. transcript write_file item (content-first FULL args with path) +
   canonical event with matching metadata.tool_call_id -> decl row created;
2. non-write item -> none (read-class/terminal/execute_code declare
   NOTHING);
3. re-run -> no duplicates (idempotent);
4. missing state.db -> zero rows, clean exit (Review Focus 5).
Plus the fallback pin the brief names (canonical event lacks the mirror key
-> (run, tool name, order) pairing) and the honesty wiring pins (unmatched
id, truncated args, hermes home never mutated, transcript-present-but-empty).

SYNTHETIC only — the REAL demo-home smoke run (the 4 demo runs' faces
lighting) is Task 9's verification, not here.
"""
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest

from argus.backend.storage import Store

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "backfill_artifact_decls.py"


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "backfill_artifact_decls_t7", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ fixtures

@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def _put(store, ev):
    """Land one synthetic canonical event via the public helper (no schema
    validation — the fixture shapes are the pin)."""
    disposition, reason = store.put_canonical(ev)
    assert disposition == "accepted", (disposition, reason)


def _tc_event(event_id, run_id, seq, name, tool_call_id=..., session="sess-1"):
    """A synthetic canonical tool_call event in the mapper's shape.
    ``tool_call_id=...`` (sentinel) MIRRORS the key; None leaves the
    metadata WITHOUT it (the fallback world)."""
    meta = {"origin": "live", "hook": "pre_tool_call"}
    if tool_call_id is not ...:
        meta["tool_call_id"] = tool_call_id
    return {
        "event_id": event_id,
        "occurred_at": "2026-12-15T00:00:00.000+00:00",
        "source": {"runtime": "hermes", "native_id": session,
                   "native_type": "pre_tool_call",
                   "raw_ref": f"raw://live/{event_id}"},
        "trace": {"run_id": run_id},
        "seq": seq,
        "kind": "tool_call",
        "payload": {"name": name, "args_excerpt": None},
        "metadata": meta,
    }


def _item(call_id, name, args, raw_args=None):
    """One transcript tool-call item in the state.db messages.tool_calls
    shape: id + function{name, arguments(FULL)}."""
    return {"id": call_id, "call_id": call_id, "type": "function",
            "function": {"name": name,
                         "arguments": raw_args if raw_args is not None
                         else json.dumps(args)}}


def _home(tmp_path, rows):
    """A synthetic hermes home: state.db with the messages rows the script
    reads. rows = [(session_id, timestamp, tool_calls_json_or_None), ...]."""
    home = tmp_path / "home"
    home.mkdir()
    con = sqlite3.connect(str(home / "state.db"))
    con.execute(
        "CREATE TABLE messages ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " session_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT,"
        " tool_call_id TEXT, tool_calls TEXT, tool_name TEXT,"
        " timestamp REAL NOT NULL)")
    for sid, ts, tc in rows:
        con.execute(
            "INSERT INTO messages (session_id, role, tool_calls, timestamp)"
            " VALUES (?, 'assistant', ?, ?)", (sid, tc, ts))
    con.commit()
    con.close()
    return home


def _content_first_writefile(call_id, path, content="# Plan\n"):
    """write_file FULL args in the MEASURED content-first shape (Review
    Focus 1): content rides FIRST, the path only ever appears further in
    the FULL args — an excerpt would never carry it."""
    return _item(call_id, "write_file", {"content": content, "path": path})


# ------------------------------------------------- Step-1 pin 1: the light

def test_write_file_full_args_with_path_lights_the_decl(tmp_path, store):
    home = _home(tmp_path, [(
        "sess-1", 1.0,
        json.dumps([_content_first_writefile("call-1", "docs/plan.md")]))])
    _put(store, _tc_event("ev-1", "run-1", 0, "write_file",
                          tool_call_id="call-1"))

    out = _load_script().backfill(home, store.path)

    assert store.artifact_decls_for_run("run-1") == [
        {"event_id": "ev-1", "run_id": "run-1", "path": "docs/plan.md"}]
    assert out == {"transcript_items": 1, "matched_items": 1,
                   "declarations": 1, "transcript_missing": False}


# --------------------------------------- Step-1 pin 2: never extract, never guess (no guessing)

def test_non_write_items_declare_nothing(tmp_path, store):
    items = [
        # read-class: a read is not a production fact (NOT in the table)
        _item("call-r", "read_file", {"path": "docs/plan.md"}),
        # documented negatives: empty key tuples in the table
        _item("call-t", "terminal", {"command": "echo hi > out.txt"}),
        _item("call-e", "execute_code", {"code": "print(1)"}),
        # outside the table entirely: unknown tools declare nothing
        _item("call-s", "skill_view", {"name": "x"}),
    ]
    home = _home(tmp_path, [("sess-1", 1.0, json.dumps(items))])
    for i, (ev_id, name) in enumerate([
            ("ev-r", "read_file"), ("ev-t", "terminal"),
            ("ev-e", "execute_code"), ("ev-s", "skill_view")]):
        _put(store, _tc_event(ev_id, "run-1", i, name,
                              tool_call_id=items[i]["id"]))

    out = _load_script().backfill(home, store.path)

    rows = store._read("SELECT COUNT(*) FROM artifact_decl")
    assert rows == [(0,)]
    assert out["declarations"] == 0
    # all four matched (the events exist) — matching is not declaration
    assert out["matched_items"] == 4


# ------------------------------------- Step-1 pin 3: idempotent re-run (RF5)

def test_rerun_lands_zero_duplicate_rows(tmp_path, store):
    home = _home(tmp_path, [(
        "sess-1", 1.0,
        json.dumps([_content_first_writefile("call-1", "docs/plan.md")]))])
    _put(store, _tc_event("ev-1", "run-1", 0, "write_file",
                          tool_call_id="call-1"))
    script = _load_script()

    first = script.backfill(home, store.path)
    second = script.backfill(home, store.path)

    # INSERT OR IGNORE: the re-run ISSUES the same count but lands ZERO
    # new rows (Review Focus 5 — the whole idempotency mechanism).
    assert second["declarations"] == first["declarations"] == 1
    assert store._read(
        "SELECT COUNT(*) FROM artifact_decl") == [(1,)]


# ------------------------- Step-1 pin 4: missing state.db -> clean zero (RF5)

def test_missing_state_db_zero_rows_clean_exit(tmp_path, store):
    home = tmp_path / "home"
    home.mkdir()                      # the home exists, the transcript does not
    _put(store, _tc_event("ev-1", "run-1", 0, "write_file",
                          tool_call_id="call-1"))

    out = _load_script().backfill(home, store.path)

    assert out["transcript_missing"] is True
    assert out["declarations"] == 0
    assert store._read("SELECT COUNT(*) FROM artifact_decl") == [(0,)]


def test_missing_state_db_main_exits_clean(tmp_path, store, capsys):
    home = tmp_path / "home"
    home.mkdir()
    out = _load_script().main(
        ["--home", str(home), "--db", str(store.path)])
    assert out["transcript_missing"] is True
    assert out["declarations"] == 0   # no SystemExit, no traceback: clean


def test_state_db_without_messages_table_is_never_an_error(tmp_path, store):
    home = tmp_path / "home"
    home.mkdir()
    con = sqlite3.connect(str(home / "state.db"))
    con.execute("CREATE TABLE sessions (id TEXT PRIMARY KEY)")
    con.commit()
    con.close()

    out = _load_script().backfill(home, store.path)

    assert out["declarations"] == 0
    assert out["transcript_items"] == 0


# ------------------ the brief's fallback pin: (run, tool name, order) pairing

def test_fallback_when_mirror_key_absent_pairs_by_run_name_order(tmp_path,
                                                                 store):
    # The fallback world: canonical events WITHOUT metadata.tool_call_id
    # (an older collector). Position is the only signal — the k-th
    # write_file event of a run (by seq) pairs with the k-th write_file
    # transcript item of that run's session (by timestamp, id).
    _put(store, _tc_event("ev-a1", "run-1", 0, "write_file",
                          tool_call_id=None, session="sess-1"))
    _put(store, _tc_event("ev-a2", "run-1", 1, "write_file",
                          tool_call_id=None, session="sess-1"))
    _put(store, _tc_event("ev-b1", "run-2", 0, "write_file",
                          tool_call_id=None, session="sess-2"))
    home = _home(tmp_path, [
        ("sess-1", 1.0, json.dumps([_content_first_writefile("ia", "a.md")])),
        ("sess-1", 2.0, json.dumps([_content_first_writefile("ib", "b.md")])),
        ("sess-2", 3.0, json.dumps([_content_first_writefile("ic", "c.md")])),
    ])

    out = _load_script().backfill(home, store.path)

    r1 = sorted(store.artifact_decls_for_run("run-1"),
                key=lambda r: r["path"])
    r2 = store.artifact_decls_for_run("run-2")
    assert [(r["event_id"], r["path"]) for r in r1] == [
        ("ev-a1", "a.md"), ("ev-a2", "b.md")]   # order, NOT id, pairs
    assert [(r["event_id"], r["path"]) for r in r2] == [("ev-b1", "c.md")]
    assert out["matched_items"] == 3


def test_fallback_does_not_cross_runs(tmp_path, store):
    # run-1 has a mirror-less write_file event; the item lives in a session
    # that maps to NO run at all -> nothing pairs, nothing declared.
    _put(store, _tc_event("ev-1", "run-1", 0, "write_file",
                          tool_call_id=None, session="sess-1"))
    home = _home(tmp_path, [(
        "sess-X", 1.0,
        json.dumps([_content_first_writefile("ix", "orphan.md")]))])

    out = _load_script().backfill(home, store.path)

    assert out["matched_items"] == 0
    assert out["declarations"] == 0
    assert store._read("SELECT COUNT(*) FROM artifact_decl") == [(0,)]


# ---------------------------------- honesty wiring pins (Review Focus 2)

def test_unmatched_item_id_declares_nothing(tmp_path, store):
    # The demo-home reality in miniature: an item whose event was DROPPED
    # (no declared run) — the id matches nothing; no declaration, no guess.
    home = _home(tmp_path, [(
        "sess-1", 1.0,
        json.dumps([_content_first_writefile("call-X", "docs/plan.md")]))])
    _put(store, _tc_event("ev-1", "run-1", 0, "write_file",
                          tool_call_id="call-Y"))   # a DIFFERENT call

    out = _load_script().backfill(home, store.path)

    assert out["matched_items"] == 0
    assert store._read("SELECT COUNT(*) FROM artifact_decl") == [(0,)]


def test_truncated_args_json_declares_nothing(tmp_path, store):
    # A declaration is the source's CLAIM; unparseable -> declares nothing,
    # never guessed (the vocabulary's negative law, wired through the arm).
    raw = '{"content": "x", "pat'          # truncated mid-key: no claim
    home = _home(tmp_path, [(
        "sess-1", 1.0,
        json.dumps([_item("call-1", "write_file", None, raw_args=raw)]))])
    _put(store, _tc_event("ev-1", "run-1", 0, "write_file",
                          tool_call_id="call-1"))

    out = _load_script().backfill(home, store.path)

    assert out["matched_items"] == 1      # the event matched ...
    assert out["declarations"] == 0       # ... but the args claim nothing
    assert store._read("SELECT COUNT(*) FROM artifact_decl") == [(0,)]


def test_backfill_never_mutates_the_hermes_home(tmp_path, store):
    home = _home(tmp_path, [(
        "sess-1", 1.0,
        json.dumps([_content_first_writefile("call-1", "docs/plan.md")]))])
    _put(store, _tc_event("ev-1", "run-1", 0, "write_file",
                          tool_call_id="call-1"))
    state_db = home / "state.db"
    before = hashlib.sha256(state_db.read_bytes()).hexdigest()

    _load_script().backfill(home, store.path)

    # read-only connection: the transcript is READ, never written.
    assert hashlib.sha256(state_db.read_bytes()).hexdigest() == before
