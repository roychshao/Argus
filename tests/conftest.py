"""Shared synthetic Hermes-home builder for Argus tests.

`make_home` + line helpers were extracted from Task 2's tests/test_probe.py
builder (per plan Task 3: "shared `fake_home` builder extracted from Task 2
test"), then generalized so later tasks can seed N sessions with transcripts.

Synthetic schema NOTE: no real host data was available in the sandbox
(controller ruling, .superpowers/sdd/task-3-brief.md), so this fixture home —
NOT a real Hermes home — defines the shape that argus/sources.py::_mapping
encodes. Every fact here is tagged UNVERIFIED in sources.py and must be
reconciled at the deferred real-data checkpoint (fixtures/README.md).

Layout produced (mirrors probe.py expectations and fixtures/README.md):
  <home>/state.db                 sqlite table sessions(id, parent_id, created_at)
  <home>/sessions/<YYYYMMDD>_<id>.jsonl   one JSON object per line

Transcript line grammar (synthetic, consumed by sources.py):
  {"role": "user", "content": str}                      first user turn -> title/goal
  {"role": "gpt", "content": str?, "ts": str?,          a model turn
   "model": str?, "completed": true?, "tool_calls": [...]}
  tool_call entry: str name (bare marker, Task-2 probe style), or dict
   {"name": str, "args": dict?, "ok": bool?,
    "result": {"session_id":?, "status"?, "summary"?} | str?}
  result missing on a call == still pending when it is the file's last gpt
  turn -> session status "running" (no fabricated done).
"""

import json
import sqlite3
from pathlib import Path

import pytest

# --- line builders -------------------------------------------------------


def user_turn(text):
    return {"role": "user", "content": text}


def gpt_turn(content=None, calls=None, ts=None, model=None, completed=None):
    obj = {"role": "gpt"}
    if content is not None:
        obj["content"] = content
    if ts is not None:
        obj["ts"] = ts
    if model is not None:
        obj["model"] = model
    if completed is not None:
        obj["completed"] = completed
    if calls is not None:
        obj["tool_calls"] = list(calls)
    return obj


def tool_call(name, args=None, ok=None, result=None):
    obj = {"name": name}
    if args is not None:
        obj["args"] = args
    if ok is not None:
        obj["ok"] = ok
    if result is not None:
        obj["result"] = result
    return obj


def delegate(result=None, args=None):
    """A delegate_task call; `result` may be a dict payload or free text."""
    return tool_call("delegate_task", args=args, result=result)


# --- home builder --------------------------------------------------------

_SESSIONS_DDL = (
    "CREATE TABLE sessions (id TEXT PRIMARY KEY, parent_id TEXT, created_at TEXT)"
)


def make_home(tmp_path, sessions=None, *, state_db=True):
    """Build a synthetic Hermes home under tmp_path and return its Path.

    sessions: list of dicts {id, created_at (ISO str), parent_id=None,
              lines=list[dict] (transcript jsonl lines)}.
    sessions=None reproduces Task 2's minimal probe home EXACTLY (empty
    sessions table + one 1-line 20260101_x.jsonl with a delegate marker) —
    test_probe.py uses this for regression parity.
    """
    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)

    if sessions is None:
        # Task 2 canonical minimal home (regression-tested by test_probe.py).
        if state_db:
            con = sqlite3.connect(tmp_path / "state.db")
            con.execute(_SESSIONS_DDL)
            con.commit()
            con.close()
        sess = tmp_path / "sessions"
        sess.mkdir()
        line = {"role": "gpt", "content": "hi", "tool_calls": ["delegate_task"]}
        (sess / "20260101_x.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
        return tmp_path

    sess_dir = tmp_path / "sessions"
    sess_dir.mkdir(exist_ok=True)
    if state_db:
        con = sqlite3.connect(tmp_path / "state.db")
        con.execute(_SESSIONS_DDL)
        for s in sessions:
            con.execute(
                "INSERT INTO sessions (id, parent_id, created_at) VALUES (?, ?, ?)",
                (s["id"], s.get("parent_id"), s["created_at"]),
            )
        con.commit()
        con.close()
    for s in sessions:
        date = s["created_at"][:10].replace("-", "")
        body = "".join(json.dumps(line) + "\n" for line in s.get("lines", []))
        (sess_dir / f"{date}_{s['id']}.jsonl").write_text(body, encoding="utf-8")
    return tmp_path


# --- canonical fixtures --------------------------------------------------


def family_sessions():
    """2 top-level runs (x newest? no: y is newer) + 1 child of x.

    Task 5 expects 'the 2 synthetic runs' from list_runs: x (has a completed
    delegate child) and y (plain run). child_x1 is NOT top-level.
    """
    return [
        {
            "id": "x",
            "created_at": "2026-01-01T10:00:00",
            "lines": [
                user_turn("Rebuild the dashboard widget"),
                gpt_turn(
                    calls=[
                        tool_call("read_file", args={"path": "a.py"}, result={"ok": True}),
                        delegate(
                            args={"task": "probe notes"},
                            result={"session_id": "child_x1", "status": "completed",
                                    "summary": "notes collected"},
                        ),
                    ],
                    ts="2026-01-01T10:00:30",
                ),
                gpt_turn(content="widget rebuilt", ts="2026-01-01T10:02:00"),
            ],
        },
        {
            "id": "child_x1",
            "parent_id": "x",
            "created_at": "2026-01-01T10:00:31",
            "lines": [
                user_turn("collect probe notes"),
                gpt_turn(content="done, notes written", ts="2026-01-01T10:01:00"),
            ],
        },
        {
            "id": "y",
            "created_at": "2026-01-02T09:00:00",
            "lines": [
                user_turn("Fix the flaky test"),
                gpt_turn(content="patched sleep", ts="2026-01-02T09:01:00"),
            ],
        },
    ]


def make_family_home(tmp_path):
    return make_home(tmp_path, family_sessions())


@pytest.fixture
def fake_home(tmp_path):
    """Task 2's minimal synthetic home, byte-identical to the probe builder."""
    return make_home(tmp_path)


@pytest.fixture
def family_home(tmp_path):
    """2 top-level runs + 1 child; shape Task 5's 'two synthetic runs' expects."""
    return make_family_home(tmp_path)


@pytest.fixture
def home_builder(tmp_path):
    """Factory fixture: tests call home_builder.make(sessions=[...]) themselves."""

    class _Builder:
        make = staticmethod(make_home)
        make_family = staticmethod(make_family_home)
        user_turn = staticmethod(user_turn)
        gpt_turn = staticmethod(gpt_turn)
        tool_call = staticmethod(tool_call)
        delegate = staticmethod(delegate)

    return _Builder
