"""Shared REAL-FORMAT synthetic Hermes-home builder for Argus tests.

v0.0.1.1: the old synthetic-schema builders (make_home/family_home) are
RETIRED — every test home now matches the VERIFIED real persistence format
measured against hermes-agent main @ git.14c58b5 (2026-11-30; see
fixtures/real/probe-report.json and .superpowers/sdd/v0011-task-1-brief.md
"Verified format facts").  Real transcripts live ONLY in state.db tables —
no per-session jsonl files are read by sources anymore.

Layout produced:
  <home>/state.db   sqlite tables (verified column names/types, subset):
      sessions(id TEXT PRIMARY KEY, source TEXT, parent_session_id TEXT,
               started_at REAL, ended_at REAL, end_reason TEXT, model TEXT,
               title TEXT, message_count INTEGER, tool_call_count INTEGER,
               archived INTEGER DEFAULT 0, hidden INTEGER DEFAULT 0,
               pinned INTEGER DEFAULT 0, cwd TEXT, git_branch TEXT)
      messages(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT,
               role TEXT, content TEXT, tool_name TEXT, tool_call_id TEXT,
               tool_calls TEXT, timestamp REAL, active INTEGER DEFAULT 1,
               compacted INTEGER DEFAULT 0)
  <home>/sessions/  always-created dir (real homes keep the gateway routing
               mirror + request dumps here; sources reads NOTHING from it —
               it exists only so plugin_api's cache stamp has a path).

Session dict (builder input):
  {id, started_at: float epoch | ISO str, ended_at?: same, end_reason?:
   'cli_close'|'agent_close'|..., parent?: <session id> (sets source=
   'subagent'), source?, model?, title?, archived=0, hidden=0,
   messages=[message entries]}
Message entry shapes:
  {"user": text, "ts"?: epoch/ISO}
  {"assistant": text|None, "ts"?: ..., "calls"?: [call...],
   "tool_calls_raw"?: str}     raw string written to messages.tool_calls
                               (injects malformed JSON for negative tests)
  {"role": <raw role>, "content"?: ...}   passthrough (system rows etc.)
Call dict (becomes one element of an assistant row's tool_calls JSON array
plus, when result is not None, a linked role='tool' result row):
  {"name": str, "arguments"?: dict|json str, "result"?: dict|str,
   "id"?: str (auto call_testNNNNNN)}

The multi-tool_calls-per-row and JSON-string `arguments` encodings are the
verified real shapes (plan Review Focus lines 1-2).
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest

_SESSIONS_DDL = """
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    source TEXT,
    parent_session_id TEXT,
    started_at REAL,
    ended_at REAL,
    end_reason TEXT,
    model TEXT,
    title TEXT,
    message_count INTEGER,
    tool_call_count INTEGER,
    archived INTEGER DEFAULT 0,
    hidden INTEGER DEFAULT 0,
    pinned INTEGER DEFAULT 0,
    cwd TEXT,
    git_branch TEXT
)
"""

_MESSAGES_DDL = """
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    role TEXT,
    content TEXT,
    tool_name TEXT,
    tool_call_id TEXT,
    tool_calls TEXT,
    timestamp REAL,
    active INTEGER DEFAULT 1,
    compacted INTEGER DEFAULT 0
)
"""


def _epoch(value):
    """REAL epoch seconds; ISO strings are convenience for readable tests."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc).timestamp()


# --- entry builders -------------------------------------------------------


def user(text, ts=None):
    return {"user": text, "ts": ts}


def assistant(content=None, calls=None, ts=None, tool_calls_raw=None):
    obj = {"assistant": content}
    if ts is not None:
        obj["ts"] = ts
    if calls is not None:
        obj["calls"] = list(calls)
    if tool_calls_raw is not None:
        obj["tool_calls_raw"] = tool_calls_raw
    return obj


def call(name, arguments=None, result=None, id=None):
    obj = {"name": name}
    if arguments is not None:
        obj["arguments"] = arguments
    if result is not None:
        obj["result"] = result
    if id is not None:
        obj["id"] = id
    return obj


def delegate_call(tasks, results=None, id=None):
    """A delegate_task call in the verified real shape:
    arguments={'tasks': [{'goal': g}, ...]}; `results` is a task_index-aligned
    list of result entries (None entries are omitted -> missing-result tests).
    results=None means the call has no result row at all (pending)."""
    args = {"tasks": [t if isinstance(t, dict) else {"goal": t} for t in tasks]}
    result = None
    if results is not None:
        result = {
            "results": [
                dict({"task_index": i, "status": "completed"}, **e)
                for i, e in enumerate(results)
                if e is not None
            ]
        }
    return call("delegate_task", arguments=args, result=result, id=id)


# --- home builder ----------------------------------------------------------

_CALL_SEQ = [0]


def _next_call_id():
    _CALL_SEQ[0] += 1
    return f"call_test{_CALL_SEQ[0]:06d}"


def make_real_format_home(tmp_path, sessions=()):
    """Build a REAL-FORMAT synthetic Hermes home under tmp_path; return Path.

    sessions: list of session dicts (see module docstring). A child session
    is `{..., "parent": <id>}` -> source='subagent' + parent_session_id FK,
    exactly like the verified production rows.
    """
    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "sessions").mkdir(exist_ok=True)

    con = sqlite3.connect(tmp_path / "state.db")
    con.execute(_SESSIONS_DDL)
    con.execute(_MESSAGES_DDL)
    for s in sessions:
        parent = s.get("parent")
        source = s.get("source") or ("subagent" if parent else "oneshot")
        n_calls = 0
        rows = []  # (role, content, tool_name, tool_call_id, tool_calls, ts)
        for m in s.get("messages", []):
            ts = _epoch(m.get("ts"))
            if "user" in m:
                rows.append(("user", m["user"], None, None, None, ts))
            elif "assistant" in m:
                tc_json = None
                n_calls += len(m.get("calls") or [])
                if m.get("tool_calls_raw") is not None:
                    tc_json = m["tool_calls_raw"]
                elif m.get("calls"):
                    entries = []
                    for c in m["calls"]:
                        cid = c.get("id") or _next_call_id()
                        args = c.get("arguments")
                        entries.append({
                            "id": cid,
                            "call_id": cid,
                            "type": "function",
                            "function": {
                                "name": c["name"],
                                "arguments": json.dumps(args) if isinstance(args, (dict, list)) else (args if args is not None else ""),
                            },
                        })
                        if c.get("result") is not None:
                            res = c["result"]
                            rows.append(("tool", json.dumps(res) if not isinstance(res, str) else res,
                                         c["name"], cid, None, None))
                    tc_json = json.dumps(entries)
                rows.append(("assistant", m["assistant"], None, None, tc_json, ts))
            else:  # raw passthrough row (e.g. system)
                rows.append((m["role"], m.get("content"), m.get("tool_name"),
                             m.get("tool_call_id"), m.get("tool_calls"), ts))
        con.execute(
            "INSERT INTO sessions (id, source, parent_session_id, started_at,"
            " ended_at, end_reason, model, title, message_count,"
            " tool_call_count, archived, hidden) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (s["id"], source, parent, _epoch(s["started_at"]),
             _epoch(s.get("ended_at")), s.get("end_reason"), s.get("model"),
             s.get("title"), len(rows), n_calls,
             s.get("archived", 0), s.get("hidden", 0)),
        )
        for role, content, tool_name, call_id, tc, ts in rows:
            con.execute(
                "INSERT INTO messages (session_id, role, content, tool_name,"
                " tool_call_id, tool_calls, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (s["id"], role, content, tool_name, call_id, tc, ts),
            )
    con.commit()
    con.close()
    return tmp_path


# --- canonical fixtures ----------------------------------------------------


def family_sessions():
    """2 top-level runs (y newer than x) + 1 delegate child of x, real format.

    Task 5 expects 'the 2 runs' from list_runs: x (completed delegate with a
    FK-linked child) and y (plain run). child_x1 is NOT top-level.
    """
    return [
        {
            "id": "x",
            "started_at": "2026-01-01T10:00:00",
            "ended_at": "2026-01-01T10:02:00",
            "end_reason": "cli_close",
            "model": "gpt-test",
            "messages": [
                user("Rebuild the dashboard widget"),
                assistant(calls=[
                    call("read_file", arguments={"path": "a.py"},
                         result={"ok": True}),
                    delegate_call(["collect probe notes"],
                                  [{"status": "completed",
                                    "summary": "notes collected",
                                    "model": "gpt-test"}]),
                ], ts="2026-01-01T10:00:30"),
                assistant("widget rebuilt", ts="2026-01-01T10:02:00"),
            ],
        },
        {
            "id": "child_x1",
            "parent": "x",
            "started_at": "2026-01-01T10:00:31",
            "ended_at": "2026-01-01T10:01:00",
            "end_reason": "agent_close",
            "model": "gpt-test",
            "messages": [
                user("collect probe notes"),
                assistant("done, notes written", ts="2026-01-01T10:01:00"),
            ],
        },
        {
            "id": "y",
            "started_at": "2026-01-02T09:00:00",
            "ended_at": "2026-01-02T09:01:00",
            "end_reason": "cli_close",
            "messages": [
                user("Fix the flaky test"),
                assistant("patched sleep", ts="2026-01-02T09:01:00"),
            ],
        },
    ]


@pytest.fixture
def fake_home(tmp_path):
    """A valid, EMPTY real-format home (state.db with the real tables)."""
    return make_real_format_home(tmp_path / "h", sessions=[])


@pytest.fixture
def family_home(tmp_path):
    """2 top-level runs + 1 child; shape Task 5's 'two runs' fixture expects."""
    return make_real_format_home(tmp_path / "fam", sessions=family_sessions())


@pytest.fixture
def home_builder(tmp_path):
    """Factory fixture: tests call home_builder.make(sessions=[...]) themselves."""

    class _Builder:
        make = staticmethod(make_real_format_home)
        user = staticmethod(user)
        assistant = staticmethod(assistant)
        call = staticmethod(call)
        delegate_call = staticmethod(delegate_call)

    return _Builder
