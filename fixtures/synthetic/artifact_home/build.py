#!/usr/bin/env python3
"""Argus v0.0.7 T4 — fixture family: `artifact_home` (plan Task 4 Step 1).

A REAL-FORMAT synthetic Hermes home (state.db) that exercises EVERY clause
of the artifact grammar from the importer arm, one deterministic file:

  * write_file  SUCCESS            -> artifact, ok=True   (root)
  * write_file  FAILURE            -> artifact, ok=False  (root, result
                                     carries the `"success": false` marker
                                     — argus/runtimes/hermes._result_says_failure)
  * write_file  NO RESULT ROW      -> artifact, ok=null   (root, not observed —
                                     Review Focus 4: never a success default)
  * patch       REWORK same path   -> TWO artifacts on notes/alpha.md
                                     (rework pair — same-run occurrence series)
  * execute_code REDIRECT          -> ZERO artifacts (documented grammar
                                     negative: guessing files from
                                     "echo ... > f" is FORBIDDEN)
  * read_file                      -> ZERO artifacts (table miss — a read
                                     is not a production fact)
  * ONE assistant row with TWO write_file calls whose FULL args JSON each
    EXCEED 200 chars with the path in the TAIL (F-T2-R1: the lane-2
    same-row ordinal binding — a truncated excerpt can carry NO evidence,
    both calls pair by row-ordinal, so the ok values must NOT swap)
  * one DELEGATED worker (child session, FK-linked like the verified real
     rows) spawning exactly ONE file — the worker dimension of the
     acceptance question
  * skill_view MARKER rows (superpowers:writing-plans /
    superpowers:executing-plans in root + child) so the run RECOGNIZES as
    superpowers and the read-side STAGE attribution is exercised
    (occurrence.stage comes from the steps_view spans — query.py
    _artifact_stage).

`live_twin.json` in this directory is the collector-arm twin of the SAME
session: one entry per observer hook call (hook + kwargs). Driving
CollectorMapper over it must produce an artifact MULTISET
(path x artifact_kind x worker_id) equal to this home's importer output —
that equality is pinned by tests/test_v007_artifact_fixture.py (Review
Focus 5, the data-side proof).

Determinism: fixed epoch timestamps, fixed call ids, zero RNG — two runs
of this generator are byte-equal (sqlite pages may differ in rowid order
only; the row SET is identical).

Authoring notes (ledger F-T1-R4): the `file_path` argument alias exists in
the grammar table ONLY for the generic `write`/`edit` tools
(argus/artifacts_grammar.ARTIFACT_TOOLS). For `write_file`/`patch` rows the
key MUST be `path` — a `file_path`-keyed write_file declares NOTHING. This
fixture uses `path` everywhere on purpose.

Usage:  python3 build.py [OUT_DIR]     (default: a fresh tempfile.mkdtemp
        dir — F-T4-R1: never writes under the repo checkout; tests and
        scripts pass an explicit dir. The generator OWNS its home — a
        pre-existing state.db is unlinked first, mirroring argus/demo.py's
        discipline)
"""
import json
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# VERIFIED@hermes main git.14c58b5 (2026-11-30 probe) — same table shapes
# as tests/conftest.py / argus/demo.py cite-duplicate (fixtures may not
# import tests/, and importing argus.demo would couple a fixture to a
# release generator).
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

#: the fixture's run identity (run_id == root session id — ruling R2)
ROOT_ID = "art-home-1"
CHILD_ID = "art-home-1-c1"

#: fixed epoch anchors (2026-06-01T09:00Z start) — zero RNG
def _t(hh, mm, ss=0):
    return datetime(2026, 6, 1, hh, mm, ss, tzinfo=timezone.utc).timestamp()

# ---------------------------------------------------------------- paths
PATH_ALPHA = "notes/alpha.md"                       # write ok + patch rework x2
PATH_BETA = "notes/beta.md"                        # write FAILED (ok=false)
PATH_GAMMA = "notes/gamma.md"                      # write, NO result row
PATH_REDIRECT_BAIT = "/tmp/artifact_home_redirect_bait.txt"  # never an artifact
PATH_FIRST_LONG = ("/workspace/artifact-home/deep/a/b/c/d/e/f/g/"
                   "first_long_path_target.py")    # row-tail pair #1 (ok True)
PATH_SECOND_LONG = ("/workspace/artifact-home/deep/a/b/c/d/e/f/g/"
                    "second_long_path_target.py")  # row-tail pair #2 (ok False)
PATH_CHILD = "reports/delegated_summary.md"        # the delegated worker's file


def _pad_call(name, arguments, result, cid):
    """one (entry, result-row-or-None) pair in the verified real encoding."""
    entry = {"id": cid, "call_id": cid, "type": "function",
             "function": {"name": name,
                          "arguments": json.dumps(arguments, ensure_ascii=False)}}
    return entry, result


def _truncated_args(path, ok_marker):
    """args JSON > 200 chars with `path` AFTER the padding, so the canonical
    args_excerpt (first 200 chars, `_excerpt`) CANNOT contain it — the exact
    F-T2-R1 shape (pairing falls to the row-grammar-hit ordinal)."""
    return {"content": "x" * 220, "path": path}


def sessions():
    """The fixture's session rows (importer arm), as plain dicts."""
    root_msgs = [
        {"kind": "user", "text": "Run the v0.0.7 artifact fixture: one write, one rework, one delegation each",
         "ts": _t(9, 0, 10)},
        # skill_view marker row #1 (root, plan phase) — recognition + stage
        {"kind": "assistant", "text": None, "ts": _t(9, 0, 40),
         "calls": [_call("skill_view", {"name": "superpowers:writing-plans"},
                         {"ok": True, "skill": "superpowers:writing-plans"},
                         "call_ah000001")]},
        # write_file SUCCESS
        {"kind": "assistant", "text": None, "ts": _t(9, 2, 0),
         "calls": [_call("write_file", {"path": PATH_ALPHA, "content": "v1"},
                         {"ok": True, "written": 2}, "call_ah000002")]},
        # write_file FAILURE (success:false marker)
        {"kind": "assistant", "text": None, "ts": _t(9, 5, 0),
         "calls": [_call("write_file", {"path": PATH_BETA, "content": "v1"},
                         {"success": False, "error": "disk quota exceeded"},
                         "call_ah000003")]},
        # patch REWORK #1 of the SAME path (ok True)
        {"kind": "assistant", "text": None, "ts": _t(9, 8, 0),
         "calls": [_call("patch", {"path": PATH_ALPHA, "old_string": "v1",
                                   "new_string": "v2"},
                         {"ok": True}, "call_ah000004")]},
        # patch REWORK #2 of the SAME path (failure)
        {"kind": "assistant", "text": None, "ts": _t(9, 12, 0),
         "calls": [_call("patch", {"path": PATH_ALPHA, "old_string": "v2",
                                   "new_string": "v3"},
                         {"success": False, "error": "old_string not found"},
                         "call_ah000005")]},
        # skill_view marker row #1b (root, plan phase AGAIN — two plan
        # markers open the plan span so the 09:02-09:12 root files fall
        # INSIDE it: stage attribution needs the min..max marker window)
        {"kind": "assistant", "text": None, "ts": _t(9, 15, 30),
         "calls": [_call("skill_view", {"name": "superpowers:writing-plans"},
                         {"ok": True, "skill": "superpowers:writing-plans"},
                         "call_ah000014")]},
        # execute_code REDIRECT — documented negative, declares NOTHING;
        # plus a read_file of a real artifact path — table miss, no fan-out
        {"kind": "assistant", "text": None, "ts": _t(9, 18, 0),
         "calls": [
             _call("execute_code",
                   {"code": f"echo generated > {PATH_REDIRECT_BAIT}"},
                   {"ok": True, "output": ""}, "call_ah000007"),
             _call("read_file", {"path": PATH_ALPHA},
                   {"ok": True, "text": "v2"}, "call_ah000008")]},
        # skill_view marker row #2 (root, implement phase)
        {"kind": "assistant", "text": None, "ts": _t(9, 18, 30),
         "calls": [_call("skill_view", {"name": "superpowers:executing-plans"},
                         {"ok": True, "skill": "superpowers:executing-plans"},
                         "call_ah000009")]},
        # F-T2-R1 pair: ONE row, TWO write_file calls, each FULL args
        # >200 chars with the path in the tail; results carry DIFFERENT
        # verdicts so a swapped ordinal pairing turns red.
        {"kind": "assistant", "text": None, "ts": _t(9, 19, 0),
         "calls": [
             _call("write_file", _truncated_args(PATH_FIRST_LONG, True),
                   {"ok": True, "written": 220}, "call_ah000010"),
             _call("write_file", _truncated_args(PATH_SECOND_LONG, False),
                   {"success": False, "error": "read-only file system"},
                   "call_ah000011")]},
        # write_file NO RESULT ROW (pending — no post_tool_call twin exists).
        # Placed AFTER every write_file result of the run on purpose: the
        # canonical plane has no call-id pairing (name-FIFO, v0.0.6
        # discipline) — a pending call BEFORE other results would steal a
        # later verdict. not-observed must stay not-observed.
        {"kind": "assistant", "text": None, "ts": _t(9, 19, 20),
         "calls": [_call("write_file", {"path": PATH_GAMMA, "content": "v1"},
                         None, "call_ah000012")]},
        # delegate the worker (child session spawns ONE file)
        {"kind": "assistant", "text": None, "ts": _t(9, 19, 30),
         "calls": [_call("delegate_task",
                         {"tasks": [{"goal":
                             "Use superpowers:executing-plans — produce "
                             "reports/delegated_summary.md"}]},
                         {"results": [{"task_index": 0, "status": "completed",
                                       "summary": "file produced",
                                       "model": "fixture-model"}]},
                         "call_ah000013")]},
        # skill_view marker row #2b (root, implement phase — widens the
        # implement window to cover the delegated worker's 09:25 write)
        {"kind": "assistant", "text": None, "ts": _t(9, 35, 0),
         "calls": [_call("skill_view", {"name": "superpowers:test-driven-development"},
                         {"ok": True, "skill": "superpowers:test-driven-development"},
                         "call_ah000015")]},
        {"kind": "assistant", "text": "fixture run complete: six file declarations, two negatives, one delegation.",
         "ts": _t(9, 40, 0)},
    ]
    child_msgs = [
        {"kind": "user", "text":
            "Use superpowers:executing-plans — produce reports/delegated_summary.md",
         "ts": _t(9, 19, 35)},
        # skill_view marker row #3 (the delegated worker's own load)
        {"kind": "assistant", "text": None, "ts": _t(9, 20, 0),
         "calls": [_call("skill_view", {"name": "superpowers:executing-plans"},
                         {"ok": True, "skill": "superpowers:executing-plans"},
                         "call_ah000100")]},
        {"kind": "assistant", "text": None, "ts": _t(9, 25, 0),
         "calls": [_call("write_file", {"path": PATH_CHILD, "content": "worker"},
                         {"ok": True, "written": 6}, "call_ah000101")]},
        {"kind": "assistant", "text": "worker file done.", "ts": _t(9, 33, 0)},
    ]
    return [
        {"id": CHILD_ID, "parent": ROOT_ID, "model": "fixture-model",
         "started_at": _t(9, 19, 32), "ended_at": _t(9, 33, 0),
         "end_reason": "agent_close", "messages": child_msgs},
        {"id": ROOT_ID, "title": "Artifact fixture: dual-truncated row + rework + delegation",
         "model": "fixture-model", "started_at": _t(9, 0, 0),
         "ended_at": _t(9, 40, 0), "end_reason": "cli_close",
         "messages": root_msgs},
    ]


def _call(name, arguments, result, cid):
    return {"name": name, "arguments": arguments, "result": result, "id": cid}


#: the artifact expectations, IN ONE PLACE for both arms and the tests
#: (path, worker, ok-verdict-role). ok is NOT here — verdicts are the
#: pairing question, not the declaration fact.
EXPECTED_ARTIFACTS = [
    (PATH_ALPHA, ROOT_ID), (PATH_BETA, ROOT_ID), (PATH_GAMMA, ROOT_ID),
    (PATH_ALPHA, ROOT_ID), (PATH_ALPHA, ROOT_ID),
    (PATH_FIRST_LONG, ROOT_ID), (PATH_SECOND_LONG, ROOT_ID),
    (PATH_CHILD, CHILD_ID),
]


def write_home(out_dir: Path) -> Path:
    """Materialize <out_dir>/state.db (+ the sessions/ mirror dir real homes
    carry — nothing is read from it). Deterministic; owns the target."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "sessions").mkdir(exist_ok=True)
    (out_dir / "state.db").unlink(missing_ok=True)
    con = sqlite3.connect(out_dir / "state.db")
    con.execute(_SESSIONS_DDL)
    con.execute(_MESSAGES_DDL)
    for s in sessions():
        rows = []  # (role, content, tool_name, tool_call_id, tool_calls, ts)
        n_calls = 0
        for m in s["messages"]:
            if m["kind"] == "user":
                rows.append(("user", m["text"], None, None, None, m["ts"]))
            else:
                calls = m.get("calls") or []
                entries = []
                for c in calls:
                    entries.append({
                        "id": c["id"], "call_id": c["id"], "type": "function",
                        "function": {"name": c["name"],
                                     "arguments": json.dumps(
                                         c["arguments"], ensure_ascii=False)}})
                    if c["result"] is not None:
                        rows.append(("tool",
                                     json.dumps(c["result"], ensure_ascii=False),
                                     c["name"], c["id"], None, m["ts"] + 0.5))
                n_calls += len(calls)
                rows.append(("assistant", m["text"], None, None,
                             json.dumps(entries, ensure_ascii=False) if calls
                             else None, m["ts"]))
        con.execute(
            "INSERT INTO sessions (id, source, parent_session_id, started_at,"
            " ended_at, end_reason, model, title, message_count,"
            " tool_call_count, archived, hidden)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)",
            (s["id"], "subagent" if s.get("parent") else "oneshot",
             s.get("parent"), s["started_at"], s["ended_at"],
             s.get("end_reason"), s.get("model"), s.get("title"),
             len(rows), n_calls))
        for role, content, tool_name, tcid, tc, ts in rows:
            con.execute(
                "INSERT INTO messages (session_id, role, content, tool_name,"
                " tool_call_id, tool_calls, timestamp) VALUES (?,?,?,?,?,?,?)",
                (s["id"], role, content, tool_name, tcid, tc, ts))
    con.commit()
    con.close()
    return out_dir


def live_twin():
    """The collector-arm twin HOOK STREAM of `sessions()` (also shipped as
    live_twin.json — this function is the code-side single source).
    Order == causal hook order of the same transcript; worker identity
    == the SAME session ids, so the artifact multisets can meet."""
    hooks = []
    h = lambda hook, **kw: hooks.append({"hook": hook, "kwargs": kw})
    h("on_session_start", session_id=ROOT_ID, model="fixture-model",
      title="Artifact fixture: dual-truncated row + rework + delegation")
    h("post_llm_call", session_id=ROOT_ID, user_message=sessions()[1]["messages"][0]["text"])
    h("pre_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      args={"name": "superpowers:writing-plans"}, tool_call_id="call_ah000001")
    h("post_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      result={"ok": True}, status="ok", tool_call_id="call_ah000001")
    for path, cid, status, result in (
            (PATH_ALPHA, "call_ah000002", "ok", {"ok": True}),
            (PATH_BETA, "call_ah000003", "error",
             {"success": False, "error": "disk quota exceeded"})):
        h("pre_tool_call", session_id=ROOT_ID, tool_name="write_file",
          args={"path": path, "content": "v1"}, tool_call_id=cid)
        if status is not None:
            h("post_tool_call", session_id=ROOT_ID, tool_name="write_file",
              result=result, status=status, tool_call_id=cid)
    h("pre_tool_call", session_id=ROOT_ID, tool_name="patch",
      args={"path": PATH_ALPHA, "old_string": "v1", "new_string": "v2"},
      tool_call_id="call_ah000004")
    h("post_tool_call", session_id=ROOT_ID, tool_name="patch",
      result={"ok": True}, status="ok", tool_call_id="call_ah000004")
    h("pre_tool_call", session_id=ROOT_ID, tool_name="patch",
      args={"path": PATH_ALPHA, "old_string": "v2", "new_string": "v3"},
      tool_call_id="call_ah000005")
    h("post_tool_call", session_id=ROOT_ID, tool_name="patch",
      result={"success": False, "error": "old_string not found"},
      status="error", tool_call_id="call_ah000005")
    h("pre_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      args={"name": "superpowers:writing-plans"}, tool_call_id="call_ah000014")
    h("post_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      result={"ok": True}, status="ok", tool_call_id="call_ah000014")
    h("pre_tool_call", session_id=ROOT_ID, tool_name="execute_code",
      args={"code": f"echo generated > {PATH_REDIRECT_BAIT}"},
      tool_call_id="call_ah000007")
    h("post_tool_call", session_id=ROOT_ID, tool_name="execute_code",
      result={"ok": True, "output": ""}, status="ok",
      tool_call_id="call_ah000007")
    h("pre_tool_call", session_id=ROOT_ID, tool_name="read_file",
      args={"path": PATH_ALPHA}, tool_call_id="call_ah000008")
    h("post_tool_call", session_id=ROOT_ID, tool_name="read_file",
      result={"ok": True, "text": "v2"}, status="ok", tool_call_id="call_ah000008")
    h("pre_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      args={"name": "superpowers:executing-plans"}, tool_call_id="call_ah000009")
    h("post_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      result={"ok": True}, status="ok", tool_call_id="call_ah000009")
    for path, cid in ((PATH_FIRST_LONG, "call_ah000010"),
                      (PATH_SECOND_LONG, "call_ah000011")):
        h("pre_tool_call", session_id=ROOT_ID, tool_name="write_file",
          args=_truncated_args(path, True), tool_call_id=cid)
    h("post_tool_call", session_id=ROOT_ID, tool_name="write_file",
      result={"ok": True}, status="ok", tool_call_id="call_ah000010")
    h("post_tool_call", session_id=ROOT_ID, tool_name="write_file",
      result={"success": False, "error": "read-only file system"},
      status="error", tool_call_id="call_ah000011")
    # the PENDING write_file — pre only, NO post twin (not-observed arm)
    h("pre_tool_call", session_id=ROOT_ID, tool_name="write_file",
      args={"path": PATH_GAMMA, "content": "v1"}, tool_call_id="call_ah000012")
    h("post_llm_call", session_id=ROOT_ID,
      assistant_response="write, rework, and the dual-truncated row are done.")
    h("pre_tool_call", session_id=ROOT_ID, tool_name="delegate_task",
      args={"tasks": [{"goal": "Use superpowers:executing-plans — produce "
                                "reports/delegated_summary.md"}]},
      tool_call_id="call_ah000013")
    h("subagent_start", parent_session_id=ROOT_ID,
      child_session_id=CHILD_ID,
      child_goal="Use superpowers:executing-plans — produce "
                 "reports/delegated_summary.md", model="fixture-model")
    h("on_session_start", session_id=CHILD_ID, model="fixture-model")
    h("post_llm_call", session_id=CHILD_ID,
      user_message="Use superpowers:executing-plans — produce "
                   "reports/delegated_summary.md")
    h("pre_tool_call", session_id=CHILD_ID, tool_name="skill_view",
      args={"name": "superpowers:executing-plans"}, tool_call_id="call_ah000100")
    h("post_tool_call", session_id=CHILD_ID, tool_name="skill_view",
      result={"ok": True}, status="ok", tool_call_id="call_ah000100")
    h("pre_tool_call", session_id=CHILD_ID, tool_name="write_file",
      args={"path": PATH_CHILD, "content": "worker"}, tool_call_id="call_ah000101")
    h("post_tool_call", session_id=CHILD_ID, tool_name="write_file",
      result={"ok": True}, status="ok", tool_call_id="call_ah000101")
    h("subagent_stop", parent_session_id=ROOT_ID, child_session_id=CHILD_ID,
      child_status="completed")
    h("post_tool_call", session_id=ROOT_ID, tool_name="delegate_task",
      result={"results": [{"task_index": 0, "status": "completed"}]},
      status="ok", tool_call_id="call_ah000013")
    h("pre_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      args={"name": "superpowers:test-driven-development"},
      tool_call_id="call_ah000015")
    h("post_tool_call", session_id=ROOT_ID, tool_name="skill_view",
      result={"ok": True}, status="ok", tool_call_id="call_ah000015")
    h("post_llm_call", session_id=ROOT_ID,
      assistant_response="fixture run complete: six file declarations, two negatives, one delegation.")
    h("on_session_end", session_id=ROOT_ID, completed=True, reason="cli_close")
    return hooks


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="argus-artifact-home-"))
    print(write_home(out))
